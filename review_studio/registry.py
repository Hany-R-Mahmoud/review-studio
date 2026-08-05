"""Truthful action capability registry."""

import json
import os
import shutil
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Final, cast

from review_studio.action_contracts import action_contract
from review_studio.schemas import (
    ActionConfirmation,
    ActionInputField,
    ActionResponse,
    HandlerAvailability,
    Lane,
)


@dataclass(frozen=True, slots=True)
class ActionSeed:
    """Compact source entry for a stable action ID."""

    id: str
    module: str
    pack: str
    lane: Lane
    title: str


ACTION_SEEDS: Final[tuple[ActionSeed, ...]] = (
    ActionSeed(
        "pr.analyze_local",
        "pr",
        "PR Review & Visuals",
        "change_intelligence",
        "Analyze Current Diff",
    ),
    ActionSeed(
        "pr.analyze_github", "pr", "PR Review & Visuals", "change_intelligence", "Analyze GitHub PR"
    ),
    ActionSeed(
        "pr.build_visuals",
        "pr",
        "PR Review & Visuals",
        "change_intelligence",
        "Visualize PR Changes",
    ),
    ActionSeed(
        "pr.generate_summary",
        "pr",
        "PR Review & Visuals",
        "change_intelligence",
        "Generate PR Summary",
    ),
    ActionSeed(
        "pr.create_review_file",
        "pr",
        "PR Review & Visuals",
        "change_intelligence",
        "Create Review File",
    ),
    ActionSeed(
        "pr.export_report",
        "pr",
        "PR Review & Visuals",
        "change_intelligence",
        "Export Review Report",
    ),
    ActionSeed(
        "review.run_full",
        "pr",
        "PR Review & Visuals",
        "change_intelligence",
        "Run Full Review",
    ),
    ActionSeed(
        "complexity.scan",
        "complexity",
        "Complexity & Refactoring",
        "change_intelligence",
        "Scan Code Complexity",
    ),
    ActionSeed(
        "complexity.create_refactor_plan",
        "complexity",
        "Complexity & Refactoring",
        "change_intelligence",
        "Create Refactor Plan",
    ),
    ActionSeed(
        "test.select_affected",
        "test",
        "Test Impact & Repair",
        "quality_evidence",
        "Select Affected Tests",
    ),
    ActionSeed(
        "test.analyze_coverage",
        "test",
        "Test Impact & Repair",
        "quality_evidence",
        "Analyze Coverage Impact",
    ),
    ActionSeed(
        "test.generate_focused",
        "test",
        "Test Impact & Repair",
        "quality_evidence",
        "Generate Focused Tests",
    ),
    ActionSeed(
        "test.diagnose_failure",
        "test",
        "Test Impact & Repair",
        "quality_evidence",
        "Diagnose Failing Test",
    ),
    ActionSeed("lint.run", "lint", "Lint Quality & Gate", "quality_evidence", "Run Lint Analysis"),
    ActionSeed(
        "lint.evaluate_gate",
        "lint",
        "Lint Quality & Gate",
        "quality_evidence",
        "Evaluate Quality Gate",
    ),
    ActionSeed(
        "deadcode.scan", "deadcode", "Dead Code & Dependencies", "maintainability", "Scan Dead Code"
    ),
    ActionSeed(
        "dependency.audit_vulnerabilities",
        "dependency",
        "Dead Code & Dependencies",
        "maintainability",
        "Audit Vulnerabilities",
    ),
    ActionSeed(
        "dependency.plan_upgrade",
        "dependency",
        "Dead Code & Dependencies",
        "maintainability",
        "Plan Dependency Upgrade",
    ),
    ActionSeed("type.scan", "type", "Types & Documentation", "maintainability", "Scan Type Safety"),
    ActionSeed(
        "docs.scan_missing", "docs", "Types & Documentation", "maintainability", "Scan Missing Docs"
    ),
    ActionSeed(
        "security.scan_secrets",
        "security",
        "Security & Secret Review",
        "protection_ops",
        "Scan Secrets & Credentials",
    ),
    ActionSeed(
        "security.review",
        "security",
        "Security & Secret Review",
        "protection_ops",
        "Review Security Vulnerabilities",
    ),
    ActionSeed(
        "security.create_remediation_plan",
        "security",
        "Security & Secret Review",
        "protection_ops",
        "Create Remediation Plan",
    ),
    ActionSeed(
        "runtime.import_logs",
        "runtime",
        "Runtime Failure Intelligence",
        "protection_ops",
        "Import Runtime Logs",
    ),
    ActionSeed(
        "runtime.explain_cluster",
        "runtime",
        "Runtime Failure Intelligence",
        "protection_ops",
        "Explain Failure Cluster",
    ),
    ActionSeed(
        "verification.discover_checks",
        "verification",
        "Verification & Release Readiness",
        "readiness",
        "Discover Approved Checks",
    ),
    ActionSeed(
        "verification.run_checks",
        "verification",
        "Verification & Release Readiness",
        "readiness",
        "Run Verification Checks",
    ),
    ActionSeed(
        "release.evaluate_readiness",
        "release",
        "Verification & Release Readiness",
        "readiness",
        "Evaluate Release Readiness",
    ),
    ActionSeed(
        "workspace.inspect",
        "workspace",
        "Workspace Control",
        "readiness",
        "Inspect Workspace Structure",
    ),
    ActionSeed(
        "workspace.git_status", "workspace", "Workspace Control", "readiness", "Check Git Status"
    ),
)


AI_SUPPORTED_ACTIONS: Final[frozenset[str]] = frozenset(
    {
        "pr.analyze_local",
        "pr.analyze_github",
        "pr.generate_summary",
        "complexity.create_refactor_plan",
        "test.generate_focused",
        "test.diagnose_failure",
        "security.review",
        "security.create_remediation_plan",
        "runtime.explain_cluster",
        "docs.scan_missing",
        "dependency.plan_upgrade",
        "type.scan",
        "review.run_full",
    }
)

COMMAND_ACTIONS: Final[frozenset[str]] = frozenset(
    {"lint.run", "lint.evaluate_gate", "verification.discover_checks", "verification.run_checks"}
)


def action_input_fields(action_id: str) -> list[ActionInputField]:
    """Return the typed inputs required by one stable action."""
    if action_id in {"pr.analyze_local", "review.run_full"}:
        return [
            ActionInputField(
                key="baseBranch",
                type="string",
                label="Base branch",
                required=True,
                placeholder="main or master",
                help="The branch used for the merge-base comparison.",
            )
        ]
    if action_id == "pr.analyze_github":
        return [
            ActionInputField(
                key="prNumber",
                type="integer",
                label="Pull request number",
                required=True,
                minimum=1,
                placeholder="123",
            )
        ]
    return []


def _package_scripts(root: Path) -> dict[str, object]:
    """Read package scripts without executing repository code."""
    package_file = root / "package.json"
    try:
        payload = cast("object", json.loads(package_file.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(payload, Mapping):
        return {}
    payload_map = cast("Mapping[str, object]", payload)
    scripts = payload_map.get("scripts")
    if not isinstance(scripts, Mapping):
        return {}
    scripts_map = cast("Mapping[str, object]", scripts)
    return dict(scripts_map)


def _has_log_source(root: Path) -> bool:
    """Check for bounded runtime log sources without scanning generated trees."""
    for candidate in root.iterdir():
        if candidate.is_file() and candidate.suffix.lower() in {".log", ".txt"}:
            return True
    return False


def action_status(  # noqa: C901, PLR0911
    action_id: str, root: Path | None = None
) -> tuple[HandlerAvailability, str | None]:
    """Return live capability state and an actionable reason."""
    if root is None:
        return "ready", None
    if not root.is_dir():
        return "missing_prereq", "The selected workspace is not readable."
    if action_id == "pr.analyze_github":
        if os.environ.get("REVIEW_STUDIO_ENABLE_NETWORK") != "1":
            return "unconfigured_live", "Network access is disabled for the GitHub adapter."
        if shutil.which("gh") is None:
            return "missing_prereq", "GitHub CLI is not installed."
    if (
        action_id in {"pr.analyze_local", "review.run_full", "workspace.git_status"}
        and not (root / ".git").exists()
    ):
        return "missing_prereq", "A Git repository is required for this action."
    if (
        action_id in {"lint.run", "lint.evaluate_gate"}
        and "lint" not in _package_scripts(root)
    ):
        return "missing_prereq", "No repository-owned lint script was discovered."
    if action_id in {"verification.discover_checks", "verification.run_checks"}:
        scripts = _package_scripts(root)
        if not any(name in scripts for name in ("check", "test", "verify", "lint")):
            return "missing_prereq", "No approved package.json check script was discovered."
    if action_id.startswith("runtime.") and not _has_log_source(root):
        return "missing_prereq", "No bounded .log or .txt runtime source was discovered."
    return "ready", None


def list_actions(root: Path | None = None) -> list[ActionResponse]:
    """Return all stable action IDs with honest availability."""
    actions: list[ActionResponse] = []
    for seed in ACTION_SEEDS:
        status, reason = action_status(seed.id, root)
        contract = action_contract(seed.id, seed.module)
        actions.append(
            ActionResponse(
                id=seed.id,
                module_id=seed.module,
                pack_name=seed.pack,
                lane=seed.lane,
                title=seed.title,
                purpose=f"{seed.title} using bounded evidence from the selected workspace.",
                scope="Current local workspace.",
                read_write_class="local_write"
                if seed.id == "pr.create_review_file"
                else "read_only",
                prerequisites=list(contract.prerequisites),
                expected_outputs=list(contract.outputs),
            handler_available=status == "ready",
            handler_status=status,
            availability_reason=reason,
            input_fields=action_input_fields(seed.id),
            confirmation=(
                ActionConfirmation(
                    required=True,
                    kind="fixed_command",
                    preview_endpoint=f"/api/actions/{seed.id}/preview",
                )
                if seed.id in COMMAND_ACTIONS
                else None
            ),
            ai_supported=seed.id in AI_SUPPORTED_ACTIONS,
        )
        )
    return actions
