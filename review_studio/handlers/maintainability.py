"""Live maintainability handlers for code and dependency evidence."""

import ast
import re
import tomllib
from pathlib import Path
from typing import Final, cast

from pydantic import TypeAdapter, ValidationError

from review_studio.handlers.common import complete_action, make_finding
from review_studio.handlers.context import FileEvidence, evidence_for
from review_studio.handlers.models import (
    ActionRequest,
    AnalysisDetails,
    FindingDetails,
    HandlerOutcome,
)
from review_studio.schemas import JsonValue
from review_studio.ts_analysis import analyze_typescript


def _package_dependencies(files: tuple[FileEvidence, ...]) -> tuple[tuple[str, str], ...]:
    package = next((item for item in files if item.path == "package.json"), None)
    if package is None:
        return ()
    try:
        payload = TypeAdapter(dict[str, JsonValue]).validate_json(package.content)
    except ValidationError:
        return ()
    dependencies: list[tuple[str, str]] = []
    for section_name in ("dependencies", "devDependencies", "optionalDependencies"):
        section = payload.get(section_name)
        if not isinstance(section, dict):
            continue
        dependencies.extend(
            (name, version) for name, version in section.items() if isinstance(version, str)
        )
    return tuple(sorted(dependencies))


def _python_dependencies(files: tuple[FileEvidence, ...]) -> tuple[tuple[str, str], ...]:
    """Inventory declared Python coordinates without resolving or contacting an index."""
    pyproject = next((item for item in files if item.path == "pyproject.toml"), None)
    if pyproject is None:
        return ()
    try:
        payload = cast("dict[str, object]", tomllib.loads(pyproject.content))
    except tomllib.TOMLDecodeError:
        return ()
    project = payload.get("project")
    declarations: list[str] = []
    if isinstance(project, dict):
        project_values = cast("dict[str, object]", project)
        direct = project_values.get("dependencies")
        if isinstance(direct, list):
            direct_values = cast("list[object]", direct)
            declarations.extend(item for item in direct_values if isinstance(item, str))
    groups = payload.get("dependency-groups")
    if isinstance(groups, dict):
        group_values = cast("dict[str, object]", groups)
        for values in group_values.values():
            if isinstance(values, list):
                dependency_values = cast("list[object]", values)
                declarations.extend(item for item in dependency_values if isinstance(item, str))
    normalized: list[tuple[str, str]] = []
    for declaration in declarations:
        name = re.split(r"[<>=!~\s\[]", declaration, maxsplit=1)[0]
        normalized.append((name, declaration))
    return tuple(sorted(normalized))


def _all_dependencies(files: tuple[FileEvidence, ...]) -> tuple[tuple[str, str], ...]:
    """Combine JavaScript and Python manifest coordinates."""
    return tuple(dict.fromkeys((*_package_dependencies(files), *_python_dependencies(files))))


def scan_dead_code(request: ActionRequest) -> HandlerOutcome:
    """Find conservative single-reference compiler-parsed export candidates."""
    evidence = evidence_for(request)
    typescript = analyze_typescript(evidence)
    candidates = [
        (symbol.path, symbol.name, symbol.line)
        for symbol in typescript.symbols
        if symbol.exported and symbol.references == 1
    ]
    findings = tuple(
        make_finding(
            request.action_id,
            FindingDetails(
                path=path,
                title=f"Possibly unused export: {name}",
                explanation=(
                    "The exported identifier appears only at its declaration in the "
                    "bounded source corpus."
                ),
                category="dead-code",
                severity="low",
                confidence="inferred",
                recommendation="Confirm dynamic and external consumers before removing it.",
                line=line,
                symbol=name,
            ),
        )
        for path, name, line in candidates[:100]
    )
    outputs = (
        (f"TypeScript AST unavailable: {typescript.reason}",)
        if not typescript.available and typescript.reason is not None
        else ()
    )
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview=(
                f"Scanned {len(typescript.symbols)} compiler-parsed symbols for unused exports."
            ),
            metrics={
                "sourceFiles": len(evidence.source_files),
                "symbols": len(typescript.symbols),
                "candidates": len(findings),
                "typescriptAstAvailable": typescript.available,
            },
            findings=findings,
            outputs=outputs,
            sources=("TypeScript compiler AST reference index",),
            completeness="partial",
        ),
    )


def audit_vulnerabilities(request: ActionRequest) -> HandlerOutcome:
    """Inventory dependency coordinates without making unsupported safety claims."""
    evidence = evidence_for(request)
    dependencies = _all_dependencies(evidence.files)
    lockfiles = tuple(
        item.path
        for item in evidence.files
        if Path(item.path).name in {"bun.lock", "package-lock.json", "pnpm-lock.yaml", "uv.lock"}
    )
    finding = make_finding(
        request.action_id,
        FindingDetails(
            path=lockfiles[0] if lockfiles else "package.json",
            title="Advisory freshness is unknown",
            explanation=(
                "Dependency coordinates were inventoried locally, but no trusted advisory "
                "database was queried."
            ),
            category="dependency-security",
            severity="info",
            confidence="unknown",
            recommendation=(
                "Run a configured lockfile-aware advisory adapter before claiming safety."
            ),
            validation_hint=(
                "Run the configured lockfile-aware advisory command and retain its database "
                "and timestamp with the review."
            ),
        ),
    )
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview=(
                f"Inventoried {len(dependencies)} dependencies; "
                "vulnerability status remains unknown."
            ),
            metrics={
                "dependencies": len(dependencies),
                "lockfiles": len(lockfiles),
                "knownVulnerabilities": None,
            },
            findings=(finding,),
            outputs=tuple(f"{name}: {version}" for name, version in dependencies[:100]),
            sources=lockfiles or ("package.json", "pyproject.toml"),
            completeness="unknown",
        ),
    )


def plan_dependency_upgrade(request: ActionRequest) -> HandlerOutcome:
    """Create a staged non-mutating dependency upgrade plan."""
    evidence = evidence_for(request)
    dependencies = _all_dependencies(evidence.files)
    outputs = tuple(
        " ".join(
            (
                f"Upgrade `{name}` from `{version}` in isolation; inspect upstream changelog,",
                "run approved checks, and retain a manifest rollback.",
            )
        )
        for name, version in dependencies[:20]
    )
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview=f"Prepared a bounded staged plan for {len(outputs)} dependencies.",
            metrics={"dependencies": len(dependencies), "plannedUpgrades": len(outputs)},
            outputs=outputs or ("No package.json dependencies were discovered.",),
            sources=("package.json", "pyproject.toml"),
            completeness="unknown" if not dependencies else "partial",
        ),
    )


def _annotation_contains_any(annotation: ast.expr | None) -> bool:
    return annotation is not None and any(
        isinstance(node, ast.Name) and node.id == "Any" for node in ast.walk(annotation)
    )


def _python_type_escapes(item: FileEvidence) -> tuple[tuple[int, str], ...]:
    """Find Python type escapes only in parsed annotation and type-ignore nodes."""
    try:
        tree = ast.parse(item.content, type_comments=True)
    except SyntaxError:
        return ()
    escapes: list[tuple[int, str]] = [
        (ignore.lineno, "Type suppression") for ignore in tree.type_ignores
    ]
    for node in ast.walk(tree):
        annotations: tuple[ast.expr | None, ...] = ()
        if isinstance(node, (ast.arg, ast.AnnAssign)):
            annotations = (node.annotation,)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            annotations = (node.returns,)
        for annotation in annotations:
            if not _annotation_contains_any(annotation):
                continue
            line = getattr(annotation, "lineno", None)
            if isinstance(line, int):
                escapes.append((line, "Explicit Any"))
    return tuple(dict.fromkeys(escapes))


def scan_type_safety(request: ActionRequest) -> HandlerOutcome:
    """Find compiler/AST-confirmed type escapes with repository-relative evidence."""
    evidence = evidence_for(request)
    typescript = analyze_typescript(evidence)
    matches = [
        (path, line, label) for path, line, label in typescript.type_escapes
    ]
    matches.extend(
        (item.path, line, label)
        for item in evidence.source_files
        if item.suffix == ".py"
        for line, label in _python_type_escapes(item)
    )
    findings = tuple(
        make_finding(
            request.action_id,
            FindingDetails(
                path=path,
                title=label,
                explanation="A selected type-safety escape appears in source code.",
                category="type-safety",
                severity="low",
                confidence="verified",
                recommendation="Replace the escape with a parsed or narrowed type.",
                line=line_number,
            ),
        )
        for path, line_number, label in matches[:100]
    )
    score = max(0, 100 - len(findings) * 2)
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview=(
                f"Parsed {len(evidence.source_files)} source files for selected type escapes."
            ),
            metrics={
                "sourceFiles": len(evidence.source_files),
                "findings": len(findings),
                "score": score,
                "typescriptAstAvailable": typescript.available,
            },
            findings=findings,
            outputs=(
                (f"TypeScript AST unavailable: {typescript.reason}",)
                if not typescript.available and typescript.reason is not None
                else ()
            ),
            sources=("TypeScript compiler AST", "Python AST"),
            completeness="partial",
        ),
    )


def _python_missing_docs(item: FileEvidence) -> tuple[tuple[int, str], ...]:
    try:
        tree = ast.parse(item.content)
    except SyntaxError:
        return ()
    return tuple(
        (node.lineno, node.name)
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
        and not node.name.startswith("_")
        and ast.get_docstring(node) is None
    )


def scan_missing_docs(request: ActionRequest) -> HandlerOutcome:
    """Find undocumented public Python and exported TypeScript symbols."""
    evidence = evidence_for(request)
    missing: list[tuple[str, int, str]] = []
    typescript = analyze_typescript(evidence)
    for item in evidence.source_files:
        if item.suffix == ".py":
            missing.extend((item.path, line, name) for line, name in _python_missing_docs(item))
    missing.extend(
        (symbol.path, symbol.line, symbol.name)
        for symbol in typescript.symbols
        if symbol.exported and not symbol.documented
    )
    findings = tuple(
        make_finding(
            request.action_id,
            FindingDetails(
                path=path,
                title=f"Missing public documentation: {name}",
                explanation="A public symbol has no adjacent ecosystem-appropriate documentation.",
                category="documentation",
                severity="info",
                confidence="inferred",
                recommendation=(
                    "Document behavior, inputs, outputs, and important failure conditions."
                ),
                line=line,
            ),
        )
        for path, line, name in missing[:100]
    )
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview=f"Found {len(findings)} public symbols with missing documentation.",
            metrics={
                "sourceFiles": len(evidence.source_files),
                "findings": len(findings),
                "typescriptAstAvailable": typescript.available,
            },
            findings=findings,
            sources=("Python AST", "TypeScript export scan"),
            outputs=(
                (f"TypeScript AST unavailable: {typescript.reason}",)
                if not typescript.available and typescript.reason is not None
                else ()
            ),
            completeness="partial" if not typescript.available else "complete",
        ),
    )


MAINTAINABILITY_HANDLERS: Final = {
    "deadcode.scan": scan_dead_code,
    "dependency.audit_vulnerabilities": audit_vulnerabilities,
    "dependency.plan_upgrade": plan_dependency_upgrade,
    "type.scan": scan_type_safety,
    "docs.scan_missing": scan_missing_docs,
}
