"""Live complexity analysis and planning handlers."""

import ast
import re
from collections.abc import Mapping
from typing import Final

from open_pr.handlers.common import complete_action, make_finding
from open_pr.handlers.context import FileEvidence, evidence_for
from open_pr.handlers.models import (
    ActionHandler,
    ActionRequest,
    AnalysisDetails,
    FindingDetails,
    HandlerOutcome,
)

BRANCH_PATTERN: Final[re.Pattern[str]] = re.compile(r"\b(if|for|while|case|catch|except|match)\b")
HOTSPOT_THRESHOLD: Final[int] = 5
HIGH_COMPLEXITY_THRESHOLD: Final[int] = 15


def _complexity_score(item: FileEvidence) -> int:
    """Count branch nodes for Python and syntax tokens for JS/TS."""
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


def scan_complexity(request: ActionRequest) -> HandlerOutcome:
    """Calculate transparent structural complexity metrics for supported source files."""
    evidence = evidence_for(request)
    hotspots: list[tuple[int, FileEvidence]] = []
    for item in evidence.source_files:
        score = _complexity_score(item)
        hotspots.append((score, item))
    hotspots.sort(key=lambda item: item[0], reverse=True)
    findings = tuple(
        make_finding(
            request.action_id,
            FindingDetails(
                path=item.path,
                title="Complexity hotspot",
                explanation=f"Transparent structural complexity score: {score}.",
                category="complexity",
                severity="medium" if score >= HIGH_COMPLEXITY_THRESHOLD else "low",
                recommendation="Split responsibilities and add guardrail tests before refactoring.",
            ),
        )
        for score, item in hotspots[:20]
        if score >= HOTSPOT_THRESHOLD
    )
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview=(
                f"Scanned {len(hotspots)} files using Python AST and bounded TypeScript "
                "structure metrics."
            ),
            metrics={
                "sourceFiles": len(hotspots),
                "hotspots": len(findings),
                "highestScore": hotspots[0][0] if hotspots else 0,
            },
            findings=findings,
            outputs=tuple(f"{item.path}: {score}" for score, item in hotspots[:20]),
            sources=("Python AST", "bounded TypeScript structure scan"),
            completeness="partial" if evidence.truncated else "complete",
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
