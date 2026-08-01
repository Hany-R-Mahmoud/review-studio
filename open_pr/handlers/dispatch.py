"""Stable action-to-handler dispatch table."""

from collections.abc import Mapping
from typing import Final

from open_pr.handlers.change import CHANGE_HANDLERS
from open_pr.handlers.common import complete_action
from open_pr.handlers.complexity import COMPLEXITY_HANDLERS
from open_pr.handlers.context import collect_repository_evidence
from open_pr.handlers.maintainability import MAINTAINABILITY_HANDLERS
from open_pr.handlers.models import (
    ActionHandler,
    ActionRequest,
    AnalysisDetails,
    FindingEvidence,
    HandlerBlocked,
    HandlerFailed,
    HandlerOutcome,
    HandlerSucceeded,
)
from open_pr.handlers.protection import PROTECTION_HANDLERS
from open_pr.handlers.quality import QUALITY_HANDLERS
from open_pr.handlers.readiness import READINESS_HANDLERS
from open_pr.providers import review_patch
from open_pr.repository import run_git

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


def _execute_full_review(request: ActionRequest) -> HandlerOutcome:
    """Run passive pack analysis against one revision-bound evidence snapshot."""
    base = request.input_data.get("baseBranch", "main")
    diff_base = "HEAD"
    if isinstance(base, str) and base.strip():
        merge_base = run_git(request.workspace_root, ["merge-base", base.strip(), "HEAD"])
        if merge_base is not None and merge_base.returncode == 0 and merge_base.stdout.strip():
            diff_base = merge_base.stdout.strip()
    evidence = collect_repository_evidence(request.workspace_root, diff_base=diff_base)
    findings: list[FindingEvidence] = []
    outputs: list[str] = []
    completed = 0
    blocked = 0
    failed = 0
    for action_id in FULL_REVIEW_ACTIONS:
        handler = ACTION_HANDLERS[action_id]
        outcome = handler(
            ActionRequest(
                action_id=action_id,
                workspace_root=request.workspace_root,
                input_data=request.input_data,
                artifact_root=request.artifact_root,
                provider=None,
                job_id=request.job_id,
                evidence=evidence,
            )
        )
        match outcome:
            case HandlerSucceeded() as succeeded:
                completed += 1
                findings.extend(succeeded.summary.findings)
                outputs.append(f"{action_id}: completed")
            case HandlerBlocked() as unavailable:
                blocked += 1
                outputs.append(f"{action_id}: unknown ({unavailable.message})")
            case HandlerFailed() as failure:
                failed += 1
                outputs.append(f"{action_id}: failed ({failure.message})")
    ai_failed = False
    ai_findings: tuple[FindingEvidence, ...] = ()
    if request.provider is not None and evidence.diff.patch:
        try:
            ai_findings = review_patch(
                request.provider,
                evidence.diff.patch,
                evidence.diff.changed_files,
                dict(evidence.diff.changed_lines),
                focus="cross-pack review enhancement",
            )
            findings.extend(ai_findings)
            outputs.append(f"shared AI enhancement: {len(ai_findings)} findings")
        except Exception:  # noqa: BLE001 - deterministic full review must survive AI failure.
            ai_failed = True
            outputs.append("shared AI enhancement: unavailable; deterministic results retained")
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
                "aiFindings": len(ai_findings),
                "aiEnhancementFailed": ai_failed,
            },
            findings=tuple(unique.values()),
            outputs=tuple(outputs),
            sources=("shared bounded repository evidence",),
            completeness=(
                "complete" if blocked == 0 and failed == 0 and not ai_failed else "partial"
            ),
            network_used=bool(ai_findings),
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
