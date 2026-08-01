"""Live maintainability handlers for code and dependency evidence."""

import ast
import re
from pathlib import Path
from typing import Final

from pydantic import TypeAdapter, ValidationError

from open_pr.handlers.common import complete_action, make_finding
from open_pr.handlers.context import FileEvidence, evidence_for
from open_pr.handlers.models import ActionRequest, AnalysisDetails, FindingDetails, HandlerOutcome
from open_pr.schemas import JsonValue

EXPORT_PATTERN: Final[re.Pattern[str]] = re.compile(
    r"\bexport\s+(?:async\s+)?(?:function|class|const|let)\s+([A-Za-z_$][\w$]*)"
)
TYPE_ESCAPE_PATTERNS: Final[tuple[tuple[str, re.Pattern[str]], ...]] = (
    ("Explicit any", re.compile(r"\bany\b")),
    ("Type assertion", re.compile(r"\bas\s+(?:unknown|[A-Z][\w.$<>]*)")),
    ("Type suppression", re.compile(r"@ts-(?:ignore|expect-error)|#\s*type:\s*ignore")),
)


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


def scan_dead_code(request: ActionRequest) -> HandlerOutcome:
    """Find conservative single-reference TypeScript export candidates."""
    evidence = evidence_for(request)
    corpus = "\n".join(item.content for item in evidence.source_files)
    candidates: list[tuple[str, str]] = []
    for item in evidence.source_files:
        for match in EXPORT_PATTERN.finditer(item.content):
            name = match.group(1)
            if len(re.findall(rf"\b{re.escape(name)}\b", corpus)) == 1:
                candidates.append((item.path, name))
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
            ),
        )
        for path, name in candidates[:100]
    )
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview=f"Scanned {len(evidence.source_files)} files for conservative unused exports.",
            metrics={"sourceFiles": len(evidence.source_files), "candidates": len(findings)},
            findings=findings,
            sources=("bounded source reference index",),
            completeness="partial",
        ),
    )


def audit_vulnerabilities(request: ActionRequest) -> HandlerOutcome:
    """Inventory dependency coordinates without making unsupported safety claims."""
    evidence = evidence_for(request)
    dependencies = _package_dependencies(evidence.files)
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
            sources=lockfiles or ("package.json",),
            completeness="unknown",
        ),
    )


def plan_dependency_upgrade(request: ActionRequest) -> HandlerOutcome:
    """Create a staged non-mutating dependency upgrade plan."""
    evidence = evidence_for(request)
    dependencies = _package_dependencies(evidence.files)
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
            sources=("package.json",),
            completeness="unknown" if not dependencies else "partial",
        ),
    )


def scan_type_safety(request: ActionRequest) -> HandlerOutcome:
    """Find selected type escapes with repository-relative evidence."""
    evidence = evidence_for(request)
    matches: list[tuple[FileEvidence, int, str]] = []
    for item in evidence.source_files:
        for line_number, line in enumerate(item.content.splitlines(), start=1):
            for label, pattern in TYPE_ESCAPE_PATTERNS:
                if pattern.search(line):
                    matches.append((item, line_number, label))
    findings = tuple(
        make_finding(
            request.action_id,
            FindingDetails(
                path=item.path,
                title=label,
                explanation="A selected type-safety escape appears in source code.",
                category="type-safety",
                severity="low",
                confidence="verified",
                recommendation="Replace the escape with a parsed or narrowed type.",
                line=line_number,
            ),
        )
        for item, line_number, label in matches[:100]
    )
    score = max(0, 100 - len(findings) * 2)
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview=(
                f"Scanned {len(evidence.source_files)} source files for selected type escapes."
            ),
            metrics={
                "sourceFiles": len(evidence.source_files),
                "findings": len(findings),
                "score": score,
            },
            findings=findings,
            sources=("bounded source scan", "tsconfig.json", "pyproject.toml"),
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
    for item in evidence.source_files:
        if item.suffix == ".py":
            missing.extend((item.path, line, name) for line, name in _python_missing_docs(item))
        if item.suffix in {".ts", ".tsx", ".js", ".jsx"}:
            lines = item.content.splitlines()
            for line_number, line in enumerate(lines, start=1):
                match = EXPORT_PATTERN.search(line)
                previous = lines[line_number - 2].strip() if line_number > 1 else ""
                if match is not None and not previous.endswith("*/"):
                    missing.append((item.path, line_number, match.group(1)))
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
            metrics={"sourceFiles": len(evidence.source_files), "findings": len(findings)},
            findings=findings,
            sources=("Python AST", "TypeScript export scan"),
            completeness="partial",
        ),
    )


MAINTAINABILITY_HANDLERS: Final = {
    "deadcode.scan": scan_dead_code,
    "dependency.audit_vulnerabilities": audit_vulnerabilities,
    "dependency.plan_upgrade": plan_dependency_upgrade,
    "type.scan": scan_type_safety,
    "docs.scan_missing": scan_missing_docs,
}
