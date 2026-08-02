"""Live verification and release-readiness handlers."""

from collections.abc import Mapping
from typing import Final

from review_studio.handlers.common import complete_action
from review_studio.handlers.context import CheckDefinition, evidence_for
from review_studio.handlers.models import (
    ActionHandler,
    ActionRequest,
    AnalysisDetails,
    HandlerBlocked,
    HandlerFailed,
    HandlerOutcome,
)
from review_studio.handlers.runner import (
    CommandResult,
    CommandTimedOut,
    CommandUnavailable,
    run_check,
)


def _checks_to_run(checks: tuple[CheckDefinition, ...]) -> tuple[CheckDefinition, ...]:
    aggregate = next((check for check in checks if check.id == "package.check"), None)
    return (aggregate,) if aggregate is not None else checks


def discover_checks(request: ActionRequest) -> HandlerOutcome:
    """List repository-owned checks with their fixed argument arrays."""
    evidence = evidence_for(request)
    checks = evidence.checks
    if not checks:
        return HandlerBlocked(
            code="CHECKS_NOT_FOUND",
            message="No approved repository checks were discovered.",
            messages=("Repository manifests inspected",),
        )
    if request.input_data.get("confirmed") is not True:
        preview = "; ".join(" ".join(check.argv) for check in checks)
        return HandlerBlocked(
            code="EXECUTION_CONFIRMATION_REQUIRED",
            message=(
                f"Confirm the fixed command preview before execution: {preview}. "
                "Repository checks may create normal tool caches."
            ),
            messages=("Approved verification preview generated",),
        )
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview=f"Discovered {len(checks)} repository-owned checks.",
            metrics={"checks": len(checks)},
            outputs=tuple(f"{check.id}: {' '.join(check.argv)}" for check in checks),
            sources=tuple(sorted({check.source for check in checks})),
        ),
    )


def run_checks(request: ActionRequest) -> HandlerOutcome:
    """Run the minimal approved verification set without a shell."""
    evidence = evidence_for(request)
    checks = _checks_to_run(evidence.checks)
    if not checks:
        return HandlerBlocked(
            code="CHECKS_NOT_FOUND",
            message="No approved repository check can be run.",
            messages=("Repository manifests inspected",),
        )
    if request.input_data.get("confirmed") is not True:
        preview = "; ".join(" ".join(check.argv) for check in checks)
        return HandlerBlocked(
            code="EXECUTION_CONFIRMATION_REQUIRED",
            message=(
                f"Confirm the fixed command preview before execution: {preview}. "
                "Repository checks may create normal tool caches."
            ),
            messages=("Approved verification preview generated",),
        )

    results: list[CommandResult] = []
    for check in checks:
        match run_check(evidence.root, check):
            case CommandUnavailable(executable=executable):
                return HandlerBlocked(
                    code="EXECUTABLE_NOT_FOUND",
                    message=f"Required executable {executable} is unavailable.",
                    messages=("Approved verification resolved", "Executable capability failed"),
                )
            case CommandTimedOut(timeout_seconds=timeout_seconds):
                return HandlerBlocked(
                    code="COMMAND_TIMED_OUT",
                    message=f"Approved verification exceeded {timeout_seconds} seconds.",
                    messages=("Approved verification started", "Command timeout reached"),
                )
            case CommandResult() as result:
                results.append(result)

    failures = tuple(result for result in results if result.exit_code != 0)
    outputs = tuple(
        "\n".join(
            (
                f"{result.check_id}: exit {result.exit_code}",
                (result.stdout or result.stderr or "No output.").strip(),
            )
        )
        for result in results
    )
    completed = complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview=(
                f"All {len(results)} approved verification checks passed."
                if not failures
                else f"{len(failures)} of {len(results)} approved checks failed."
            ),
            metrics={
                "checksRun": len(results),
                "checksPassed": len(results) - len(failures),
                "checksFailed": len(failures),
            },
            outputs=outputs,
            sources=tuple(result.output_digest for result in results),
            completeness="partial" if any(result.truncated for result in results) else "complete",
        ),
    )
    if not failures:
        return completed
    return HandlerFailed(
        code="VERIFICATION_FAILED",
        message="One or more approved repository checks failed.",
        messages=("Approved checks executed", "Verification gate failed"),
        exit_code=failures[0].exit_code,
        summary=completed.summary,
    )


def evaluate_release_readiness(request: ActionRequest) -> HandlerOutcome:
    """Evaluate local release prerequisites without claiming unrun checks passed."""
    evidence = evidence_for(request)
    has_checks = bool(evidence.checks)
    ready = evidence.git.is_git and not evidence.git.dirty and has_checks
    blockers = tuple(
        message
        for condition, message in (
            (not evidence.git.is_git, "Workspace is not a Git repository."),
            (evidence.git.dirty, "Workspace has uncommitted changes."),
            (not has_checks, "No approved verification checks were discovered."),
        )
        if condition
    )
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview=(
                "Local release prerequisites are present; run checks for final evidence."
                if ready
                else f"Release readiness is blocked by {len(blockers)} local prerequisites."
            ),
            metrics={
                "readyForVerification": ready,
                "gitRepository": evidence.git.is_git,
                "cleanWorktree": not evidence.git.dirty,
                "approvedChecks": len(evidence.checks),
            },
            outputs=blockers
            or ("Run verification.run_checks and retain its result before release.",),
            sources=("Git worktree state", "repository-owned check discovery"),
            completeness="partial",
        ),
    )


READINESS_HANDLERS: Final[Mapping[str, ActionHandler]] = {
    "verification.discover_checks": discover_checks,
    "verification.run_checks": run_checks,
    "release.evaluate_readiness": evaluate_release_readiness,
}
