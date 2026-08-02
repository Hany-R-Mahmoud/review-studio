"""Live complexity analysis and planning handlers."""

import ast
import re
from collections.abc import Mapping
from typing import Final

from review_studio.handlers.common import complete_action, make_finding
from review_studio.handlers.context import FileEvidence, evidence_for
from review_studio.handlers.models import (
    ActionHandler,
    ActionRequest,
    AnalysisDetails,
    FindingDetails,
    HandlerOutcome,
)
from review_studio.ts_analysis import analyze_typescript

BRANCH_PATTERN: Final[re.Pattern[str]] = re.compile(r"\b(if|for|while|case|catch|except|match)\b")
HOTSPOT_THRESHOLD: Final[int] = 5
HIGH_COMPLEXITY_THRESHOLD: Final[int] = 15


def _complexity_score(item: FileEvidence) -> int:
    """Count branch nodes for Python and use a fallback token score elsewhere."""
    if item.suffix == ".py":
        try:
            tree = ast.parse(item.content)
        except SyntaxError:
            return 0
        return 1 + sum(
            isinstance(node, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.Match))
            for node in ast.walk(tree)
        )
    return 1 + len(BRANCH_PATTERN.findall(item.content))


def _python_symbol_scores(item: FileEvidence) -> tuple[tuple[int, str, int], ...]:
    """Return per-symbol Python AST complexity, name, and source line."""
    try:
        tree = ast.parse(item.content)
    except SyntaxError:
        return ()
    symbols: list[tuple[int, str, int]] = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        score = 1 + sum(
            isinstance(child, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.Match))
            for child in ast.walk(node)
        )
        symbols.append((score, node.name, node.lineno))
    return tuple(symbols)


def scan_complexity(request: ActionRequest) -> HandlerOutcome:
    """Calculate transparent structural complexity metrics for supported source files."""
    evidence = evidence_for(request)
    hotspots: list[tuple[int, str, str, int | None]] = []
    python_files = tuple(item for item in evidence.source_files if item.suffix == ".py")
    other_files = tuple(
        item
        for item in evidence.source_files
        if item.suffix not in {".py", ".js", ".jsx", ".mjs", ".ts", ".tsx"}
    )
    for item in python_files:
        scores = _python_symbol_scores(item)
        hotspots.extend((score, item.path, symbol, line) for score, symbol, line in scores)
        if not scores:
            hotspots.append((_complexity_score(item), item.path, "module", None))
    typescript = analyze_typescript(evidence)
    hotspots.extend(
        (symbol.complexity, symbol.path, symbol.name, symbol.line)
        for symbol in typescript.symbols
    )
    hotspots.extend(
        (_complexity_score(item), item.path, "file", None) for item in other_files
    )
    hotspots.sort(key=lambda item: item[0], reverse=True)
    findings = tuple(
        make_finding(
            request.action_id,
            FindingDetails(
                path=path,
                title=f"Complexity hotspot: {symbol}",
                explanation=f"Compiler/AST structural complexity score: {score}.",
                category="complexity",
                severity="medium" if score >= HIGH_COMPLEXITY_THRESHOLD else "low",
                recommendation="Split responsibilities and add guardrail tests before refactoring.",
                line=line,
                symbol=symbol,
            ),
        )
        for score, path, symbol, line in hotspots[:20]
        if score >= HOTSPOT_THRESHOLD
    )
    completeness = "partial" if evidence.truncated or not typescript.available else "complete"
    outputs = tuple(
        f"{path}:{line or 1} {symbol}: {score}" for score, path, symbol, line in hotspots[:20]
    )
    if not typescript.available and typescript.reason is not None:
        outputs = (*outputs, f"TypeScript AST unavailable: {typescript.reason}")
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview=(
                f"Scanned {len(hotspots)} symbols using Python and TypeScript compiler ASTs."
            ),
            metrics={
                "sourceFiles": len(evidence.source_files),
                "symbols": len(hotspots),
                "hotspots": len(findings),
                "highestScore": hotspots[0][0] if hotspots else 0,
                "typescriptAstAvailable": typescript.available,
            },
            findings=findings,
            outputs=outputs,
            sources=("Python AST", "TypeScript compiler AST"),
            completeness=completeness,
        ),
    )


def create_refactor_plan(request: ActionRequest) -> HandlerOutcome:
    """Create a non-mutating behavior-preserving refactor plan."""
    evidence = evidence_for(request)
    largest = sorted(
        evidence.source_files, key=lambda item: len(item.content.splitlines()), reverse=True
    )
    steps = tuple(
        " ".join(
            (
                f"Inspect `{item.path}`, pin public behavior with focused tests,",
                "split one responsibility, then rerun approved checks.",
            )
        )
        for item in largest[:5]
    )
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview=f"Prepared {len(steps)} bounded, non-mutating refactor steps.",
            metrics={"steps": len(steps), "sourceFilesReviewed": len(evidence.source_files)},
            outputs=steps or ("No supported source files were found.",),
            sources=("source file size and structure",),
            completeness="unknown" if not evidence.source_files else "complete",
        ),
    )


COMPLEXITY_HANDLERS: Final[Mapping[str, ActionHandler]] = {
    "complexity.scan": scan_complexity,
    "complexity.create_refactor_plan": create_refactor_plan,
}
