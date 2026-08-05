"""Common result and evidence helpers for live handlers."""

import re
from hashlib import sha256
from typing import Final

from review_studio.handlers.context import (
    MAX_PATCH_CHARS,
    RepositoryEvidence,
    build_changed_files,
    build_dependency_graph,
)
from review_studio.handlers.models import (
    ActionRequest,
    AnalysisDetails,
    AnalysisProvenance,
    AnalysisSummary,
    FindingDetails,
    FindingEvidence,
    HandlerSucceeded,
)

MAX_FINDINGS: Final[int] = 100
DIFF_REVIEW_ACTIONS: Final[frozenset[str]] = frozenset(
    {"pr.analyze_local", "pr.analyze_github", "review.run_full"}
)


def _default_rule_id(category: str, title: str) -> str:
    """Give every deterministic finding a stable, readable rule identifier."""
    slug = re.sub(r"[^a-z0-9]+", "-", f"{category}-{title}".lower()).strip("-")
    return slug or "review-studio/unnamed"


def finding_id(action_id: str, path: str, title: str) -> str:
    """Build a stable, non-sensitive finding identifier."""
    digest = sha256(f"{action_id}:{path}:{title}".encode()).hexdigest()
    return f"finding-{digest[:16]}"


def make_finding(
    action_id: str,
    details: FindingDetails,
) -> FindingEvidence:
    """Create one normalized finding from bounded repository evidence."""
    return FindingEvidence.model_validate(
        {
            "id": finding_id(action_id, details.path, details.title),
            "severity": details.severity,
            "category": details.category,
            "title": details.title,
            "explanation": details.explanation,
            "path": details.path or None,
            "line": details.line,
            "endLine": details.end_line,
            "codeSnippet": details.code_snippet,
            "hunk": details.hunk,
            "symbol": details.symbol,
            "confidence": details.confidence,
            "verificationState": details.verification_state,
            "impact": details.impact,
            "recommendation": details.recommendation,
            "validationHint": details.validation_hint,
            "tool": details.tool,
            "ruleId": details.rule_id or _default_rule_id(details.category, details.title),
            "status": "open",
        }
    )


def complete_action(
    request: ActionRequest,
    evidence: RepositoryEvidence,
    details: AnalysisDetails,
) -> HandlerSucceeded:
    """Attach revision-bound provenance to one successful result."""
    summary = AnalysisSummary(
        action_id=request.action_id,
        overview=details.overview,
        completeness=details.completeness,
        metrics=dict(details.metrics),
        findings=list(details.findings[:MAX_FINDINGS]),
        outputs=list(details.outputs),
        artifacts=list(details.artifacts),
        visualizations=list(details.visualizations),
        files=(
            list(build_changed_files(evidence.diff))
            if request.action_id in DIFF_REVIEW_ACTIONS
            else []
        ),
        dependency_graph=(
            build_dependency_graph(evidence)
            if request.action_id in {"pr.analyze_local", "review.run_full"}
            else details.dependency_graph
        ),
        coverage_overlay=details.coverage_overlay,
        diff_truncated=(
            len(evidence.diff.patch) >= MAX_PATCH_CHARS
            if request.action_id in DIFF_REVIEW_ACTIONS
            else False
        ),
        provenance=AnalysisProvenance(
            handler=f"review-studio/{request.action_id}@1",
            workspace=str(evidence.root),
            revision=evidence.git.revision,
            sources=list(details.sources),
            network_used=details.network_used,
            ai_provider=request.provider.kind if request.provider is not None else None,
            ai_model=request.provider.model if request.provider is not None else None,
            worktree_digest=evidence.worktree_digest,
        ),
    )
    return HandlerSucceeded(
        summary=summary,
        messages=("Repository evidence collected", "Structured evidence produced"),
    )
