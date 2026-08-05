"""Build and verify deterministic previews for repository-owned commands."""

import json
from collections.abc import Mapping
from hashlib import sha256
from pathlib import Path

from review_studio.ai_context import collect_action_evidence
from review_studio.handlers.context import CheckDefinition
from review_studio.handlers.runner import COMMAND_TIMEOUT_SECONDS
from review_studio.schemas import ActionPreviewResponse, JsonValue

COMMAND_ACTIONS = frozenset(
    {"lint.run", "lint.evaluate_gate", "verification.discover_checks", "verification.run_checks"}
)


def _checks_for_action(
    checks: tuple[CheckDefinition, ...], action_id: str
) -> tuple[CheckDefinition, ...]:
    if action_id in {"lint.run", "lint.evaluate_gate"}:
        return tuple(
            check for check in checks
            if check.id in {"package.lint", "python.ruff"}
        )
    if action_id == "verification.run_checks":
        aggregate = next((check for check in checks if check.id == "package.check"), None)
        return (aggregate,) if aggregate is not None else checks
    return checks


def build_action_preview(
    root: Path, action_id: str, input_data: Mapping[str, JsonValue]
) -> ActionPreviewResponse:
    """Return the fixed commands for one command-backed action."""
    if action_id not in COMMAND_ACTIONS:
        message = f"Action {action_id} does not require a command preview."
        raise ValueError(message)
    evidence = collect_action_evidence(root, input_data, action_id)
    checks = _checks_for_action(evidence.checks, action_id)
    if not checks:
        message = "No approved repository command was discovered for this action."
        raise ValueError(message)
    commands = [list(check.argv) for check in checks]
    canonical_input = {
        key: value
        for key, value in input_data.items()
        if key not in {"confirmed", "confirmationDigest"}
    }
    digest_payload = {
        "actionId": action_id,
        "input": canonical_input,
        "commands": commands,
        "worktreeDigest": evidence.worktree_digest,
    }
    confirmation_digest = sha256(
        json.dumps(digest_payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return ActionPreviewResponse(
        action_id=action_id,
        commands=commands,
        sources=sorted({check.source for check in checks}),
        side_effects=["Normal tool caches may be created in the workspace."],
        timeout_seconds=COMMAND_TIMEOUT_SECONDS,
        worktree_digest=evidence.worktree_digest,
        confirmation_digest=confirmation_digest,
    )
