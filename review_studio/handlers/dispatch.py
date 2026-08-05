"""Stable action-to-handler dispatch table."""

from collections.abc import Mapping
from typing import Final

from review_studio.handlers.change import CHANGE_HANDLERS
from review_studio.handlers.common import complete_action
from review_studio.handlers.complexity import COMPLEXITY_HANDLERS
from review_studio.handlers.context import (
    collect_repository_evidence,
    scope_evidence_to_changed_files,
)
from review_studio.handlers.maintainability import MAINTAINABILITY_HANDLERS
from review_studio.handlers.models import (
    ActionHandler,
    ActionRequest,
    AnalysisDetails,
    FindingEvidence,
    HandlerBlocked,
    HandlerFailed,
    HandlerOutcome,
    HandlerSucceeded,
)
from review_studio.handlers.protection import PROTECTION_HANDLERS
from review_studio.handlers.quality import QUALITY_HANDLERS
from review_studio.handlers.readiness import READINESS_HANDLERS
from review_studio.repository import run_git

ACTION_HANDLERS: Final[Mapping[str, ActionHandler]] = {
    **CHANGE_HANDLERS,
    **COMPLEXITY_HANDLERS,
    **QUALITY_HANDLERS,
    **MAINTAINABILITY_HANDLERS,
    **PROTECTION_HANDLERS,
    **READINESS_HANDLERS,
}

FULL_REVIEW_ACTIONS: Final[tuple[str, ...]] = (
    "pr.analyze_local",
    "pr.build_visuals",
    "test.select_affected",
    "test.analyze_coverage",
    "complexity.scan",
    "deadcode.scan",
    "dependency.audit_vulnerabilities",
    "type.scan",
    "docs.scan_missing",
    "security.scan_secrets",
    "security.review",
    "release.evaluate_readiness",
)
CHANGED_SCOPE_ACTIONS: Final[frozenset[str]] = frozenset(
    {
        "complexity.scan",
        "deadcode.scan",
        "docs.scan_missing",
        "security.review",
        "security.scan_secrets",
        "type.scan",
    }
)


def _execute_full_review(request: ActionRequest) -> HandlerOutcome:
    """Run passive pack analysis against one revision-bound evidence snapshot."""
    base = request.input_data.get("baseBranch", "main")
    requested_mode = request.input_data.get("comparisonMode", "base_branch")
    comparison_mode = (
        requested_mode
        if requested_mode in {"base_branch", "staged", "unstaged", "commit_range"}
        else "base_branch"
    )
    diff_base = "HEAD"
    if comparison_mode not in {"staged", "unstaged"} and isinstance(base, str) and base.strip():
        merge_base = run_git(request.workspace_root, ["merge-base", base.strip(), "HEAD"])
        if merge_base is not None and merge_base.returncode == 0 and merge_base.stdout.strip():
            diff_base = merge_base.stdout.strip()
    evidence = collect_repository_evidence(
        request.workspace_root, diff_base=diff_base, diff_mode=comparison_mode
    )
    findings: list[FindingEvidence] = []
    outputs: list[str] = []
    completed = 0
    blocked = 0
    failed = 0
    coverage_overlay = None
    for action_id in FULL_REVIEW_ACTIONS:
        handler = ACTION_HANDLERS[action_id]
        handler_evidence = (
            scope_evidence_to_changed_files(evidence)
            if action_id in CHANGED_SCOPE_ACTIONS
            else evidence
        )
        outcome = handler(
            ActionRequest(
                action_id=action_id,
                workspace_root=request.workspace_root,
                input_data=request.input_data,
                artifact_root=request.artifact_root,
                provider=None,
                job_id=request.job_id,
                evidence=handler_evidence,
            )
        )
        match outcome:
            case HandlerSucceeded() as succeeded:
                completed += 1
                findings.extend(succeeded.summary.findings)
                if succeeded.summary.coverage_overlay is not None:
                    coverage_overlay = succeeded.summary.coverage_overlay
                outputs.append(f"{action_id}: completed")
            case HandlerBlocked() as unavailable:
                blocked += 1
                outputs.append(f"{action_id}: unknown ({unavailable.message})")
            case HandlerFailed() as failure:
                failed += 1
                outputs.append(f"{action_id}: failed ({failure.message})")
    unique = {finding.id: finding for finding in findings}
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview=(
                f"Completed {completed} review analyses; {blocked} lacked evidence and "
                f"{failed} failed. Missing evidence is never treated as passing."
            ),
            metrics={
                "analysesCompleted": completed,
                "analysesBlocked": blocked,
                "analysesFailed": failed,
                "findings": len(unique),
                "aiFindings": 0,
                "aiEnhancementFailed": False,
                "comparisonMode": comparison_mode,
            },
            findings=tuple(unique.values()),
            coverage_overlay=coverage_overlay,
            outputs=tuple(outputs),
            sources=("shared bounded repository evidence",),
            completeness=(
                "complete" if blocked == 0 and failed == 0 else "partial"
            ),
            network_used=False,
        ),
    )


def execute_action(request: ActionRequest) -> HandlerOutcome:
    """Execute one allowlisted live handler or return a precise capability block."""
    if request.action_id == "review.run_full":
        return _execute_full_review(request)
    handler = ACTION_HANDLERS.get(request.action_id)
    if handler is None:
        return HandlerBlocked(
            code="HANDLER_NOT_FOUND",
            message="No local handler is registered for this action.",
            messages=("Live handler dispatch failed",),
        )
    return handler(request)
