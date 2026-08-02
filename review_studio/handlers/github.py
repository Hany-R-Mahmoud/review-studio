"""Bounded GitHub read integration for pull-request evidence."""

import os
from collections.abc import Mapping

from pydantic import TypeAdapter, ValidationError

from review_studio.handlers.common import complete_action
from review_studio.handlers.context import (
    CheckDefinition,
    RepositoryEvidence,
    collect_repository_evidence,
)
from review_studio.handlers.models import (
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
from review_studio.schemas import JsonScalar, JsonValue


def _json_scalar(payload: Mapping[str, JsonValue], key: str) -> JsonScalar:
    value = payload.get(key)
    return None if isinstance(value, (dict, list)) else value


def analyze_github(request: ActionRequest) -> HandlerOutcome:
    """Read and normalize GitHub PR metadata through a fixed CLI adapter."""
    pr_number = request.input_data.get("prNumber")
    if not isinstance(pr_number, int) or isinstance(pr_number, bool):
        return HandlerBlocked(
            code="INVALID_ACTION_INPUT",
            message="Provide an integer prNumber before GitHub analysis can run.",
            messages=("GitHub read adapter is available", "PR target validation failed"),
        )
    if os.environ.get("REVIEW_STUDIO_ENABLE_NETWORK") != "1":
        return HandlerBlocked(
            code="NETWORK_DISABLED",
            message="Set REVIEW_STUDIO_ENABLE_NETWORK=1 to allow the GitHub read adapter.",
            messages=("PR target validated", "Network policy checked"),
        )
    fields = (
        "number,title,state,baseRefName,headRefName,headRefOid,changedFiles,additions,deletions,url"
    )
    check = CheckDefinition(
        id="github.pr.view",
        label="GitHub PR metadata",
        argv=("gh", "pr", "view", str(pr_number), "--json", fields),
        source="GitHub CLI read adapter",
    )
    evidence = collect_repository_evidence(request.workspace_root)
    match run_check(evidence.root, check):  # noqa: MATCH_OK — closed union checked by basedpyright
        case CommandUnavailable(executable=executable):
            return HandlerBlocked(
                code="EXECUTABLE_NOT_FOUND",
                message=f"Required executable {executable} is unavailable.",
                messages=("GitHub read command resolved", "Executable capability failed"),
            )
        case CommandTimedOut(timeout_seconds=timeout_seconds):
            return HandlerBlocked(
                code="COMMAND_TIMED_OUT",
                message=f"GitHub read exceeded {timeout_seconds} seconds.",
                messages=("GitHub read started", "Command timeout reached"),
            )
        case CommandResult(exit_code=exit_code) as result if exit_code != 0:
            return HandlerFailed(
                code="GITHUB_READ_FAILED",
                message="GitHub CLI could not read the requested pull request.",
                messages=("GitHub read executed", "GitHub returned an error"),
                exit_code=result.exit_code,
            )
        case CommandResult() as result:
            return _complete_github_analysis(request, evidence, result)


def _complete_github_analysis(
    request: ActionRequest,
    evidence: RepositoryEvidence,
    result: CommandResult,
) -> HandlerOutcome:
    """Parse one successful GitHub response into repository-bound evidence."""
    try:
        payload = TypeAdapter(dict[str, JsonValue]).validate_json(result.stdout)
    except ValidationError:
        return HandlerFailed(
            code="PARSER_FAILED",
            message="GitHub CLI returned unsupported JSON output.",
            messages=("GitHub read executed", "GitHub response parsing failed"),
            exit_code=result.exit_code,
        )
    number = payload.get("number")
    changed_files = payload.get("changedFiles")
    if (
        not isinstance(number, int)
        or isinstance(number, bool)
        or not isinstance(changed_files, int)
        or isinstance(changed_files, bool)
    ):
        return HandlerFailed(
            code="PARSER_FAILED",
            message="GitHub response omitted required numeric fields.",
            messages=("GitHub read executed", "Required response fields were absent"),
            exit_code=result.exit_code,
        )
    title = payload.get("title")
    state = payload.get("state")
    url = payload.get("url")
    display_title = title if isinstance(title, str) else "Untitled"
    return complete_action(
        request,
        evidence,
        AnalysisDetails(
            overview=f"Imported GitHub PR #{number}: {display_title}.",
            metrics={
                "prNumber": number,
                "changedFiles": changed_files,
                "additions": _json_scalar(payload, "additions"),
                "deletions": _json_scalar(payload, "deletions"),
                "state": state if isinstance(state, str) else "unknown",
            },
            outputs=(url,) if isinstance(url, str) else (),
            sources=("GitHub CLI read adapter", result.output_digest),
            completeness="partial" if result.truncated else "complete",
            network_used=True,
        ),
    )
