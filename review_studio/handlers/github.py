"""Bounded GitHub read integration for pull-request evidence."""

import os
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from typing import Final

from pydantic import TypeAdapter, ValidationError

from review_studio.handlers.common import complete_action
from review_studio.handlers.context import (
    CheckDefinition,
    DiffEvidence,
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
    CommandOutcome,
    CommandResult,
    CommandTimedOut,
    CommandUnavailable,
    run_check,
)
from review_studio.schemas import JsonScalar, JsonValue

REMOTE_DIFF_LIMIT: Final[int] = 64_000


def _json_scalar(payload: Mapping[str, JsonValue], key: str) -> JsonScalar:
    value = payload.get(key)
    return None if isinstance(value, (dict, list)) else value


def fetch_pull_request_patch(root: Path, pr_number: int) -> CommandOutcome:
    """Fetch one bounded PR patch through the fixed GitHub CLI adapter."""
    return run_check(
        root,
        CheckDefinition(
            id="github.pr.diff",
            label="GitHub PR patch",
            argv=("gh", "pr", "diff", str(pr_number), "--patch"),
            source="GitHub CLI read adapter",
        ),
    )


def parse_pull_request_patch(patch: str, fallback_files: tuple[str, ...] = ()) -> DiffEvidence:
    """Normalize bounded unified diff into review evidence."""
    changed_files: list[str] = []
    changed_lines: dict[str, list[int]] = {}
    file_stats: dict[str, list[int]] = {}
    additions = 0
    deletions = 0
    current_path = ""
    current_line = 0
    for line in patch[:REMOTE_DIFF_LIMIT].splitlines():
        if line.startswith("diff --git "):
            current_path = ""
            continue
        if line.startswith("+++ b/"):
            current_path = line[6:]
            if current_path != "/dev/null":
                changed_files.append(current_path)
                _ = changed_lines.setdefault(current_path, [])
                _ = file_stats.setdefault(current_path, [0, 0])
            continue
        if line.startswith("---"):
            continue
        if line.startswith("@@"):
            marker = line.split("+")[-1].split(" ")[0]
            start = marker.split(",")[0]
            current_line = int(start) if start.isdigit() else 0
            continue
        if not current_path or current_path == "/dev/null":
            continue
        if line.startswith("+"):
            additions += 1
            changed_lines[current_path].append(current_line)
            file_stats[current_path][0] += 1
            current_line += 1
        elif line.startswith("-"):
            deletions += 1
            file_stats[current_path][1] += 1
        else:
            current_line += 1
    normalized_files = tuple(dict.fromkeys((*changed_files, *fallback_files)))
    return DiffEvidence(
        changed_files=normalized_files,
        additions=additions,
        deletions=deletions,
        patch=patch[:REMOTE_DIFF_LIMIT],
        changed_lines=tuple(
            (path, tuple(lines)) for path, lines in sorted(changed_lines.items())
        ),
        file_stats=tuple(
            (path, counts[0], counts[1]) for path, counts in sorted(file_stats.items())
        ),
    )


def analyze_github(request: ActionRequest) -> HandlerOutcome:  # noqa: C901, PLR0911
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
        "number,title,state,baseRefName,headRefName,baseRefOid,headRefOid,changedFiles,additions,deletions,url"
    )
    check = CheckDefinition(
        id="github.pr.view",
        label="GitHub PR metadata",
        argv=("gh", "pr", "view", str(pr_number), "--json", fields),
        source="GitHub CLI read adapter",
    )
    evidence = collect_repository_evidence(request.workspace_root)
    match run_check(evidence.root, check):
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
            patch_result = fetch_pull_request_patch(request.workspace_root, pr_number)
            match patch_result:
                case CommandUnavailable(executable=executable):
                    return HandlerBlocked(
                        code="EXECUTABLE_NOT_FOUND",
                        message=f"Required executable {executable} is unavailable.",
                        messages=(
                            "GitHub metadata read completed",
                            "GitHub patch capability failed",
                        ),
                    )
                case CommandTimedOut(timeout_seconds=timeout_seconds):
                    return HandlerBlocked(
                        code="COMMAND_TIMED_OUT",
                        message=f"GitHub patch read exceeded {timeout_seconds} seconds.",
                        messages=(
                            "GitHub metadata read completed",
                            "Patch command timeout reached",
                        ),
                    )
                case CommandResult(exit_code=exit_code) as patch if exit_code != 0:
                    return HandlerFailed(
                        code="GITHUB_DIFF_READ_FAILED",
                        message="GitHub CLI could not read the requested pull-request patch.",
                        messages=(
                            "GitHub metadata read completed",
                            "GitHub patch returned an error",
                        ),
                        exit_code=patch.exit_code,
                    )
                case CommandResult() as patch:
                    remote_evidence = replace(
                        evidence,
                        diff=parse_pull_request_patch(patch.stdout),
                    )
                    return _complete_github_analysis(
                        request, remote_evidence, result, patch.output_digest
                    )


def _complete_github_analysis(
    request: ActionRequest,
    evidence: RepositoryEvidence,
    result: CommandResult,
    patch_digest: str,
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
                "title": display_title,
                "url": url if isinstance(url, str) else None,
                "baseRef": _json_scalar(payload, "baseRefName"),
                "headRef": _json_scalar(payload, "headRefName"),
                "baseRevision": _json_scalar(payload, "baseRefOid"),
                "headRevision": _json_scalar(payload, "headRefOid"),
                "remotePatchFiles": len(evidence.diff.changed_files),
                "remotePatchAdditions": evidence.diff.additions,
                "remotePatchDeletions": evidence.diff.deletions,
            },
            outputs=(
                *((url,) if isinstance(url, str) else ()),
                f"Fetched bounded PR patch: {len(evidence.diff.changed_files)} files.",
            ),
            sources=(
                "GitHub CLI metadata read",
                result.output_digest,
                "GitHub CLI patch read",
                patch_digest,
            ),
            completeness=(
                "partial"
                if result.truncated or len(evidence.diff.patch) >= REMOTE_DIFF_LIMIT
                else "complete"
            ),
            network_used=True,
        ),
    )
