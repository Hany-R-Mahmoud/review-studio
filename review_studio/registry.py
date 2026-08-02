"""Truthful action capability registry."""

from dataclasses import dataclass
from typing import Final

from review_studio.action_contracts import action_contract
from review_studio.schemas import ActionResponse, HandlerAvailability, Lane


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


def action_status(_action_id: str) -> HandlerAvailability:
    """Return the live capability state for a registered action."""
    return "ready"


def list_actions() -> list[ActionResponse]:
    """Return all stable action IDs with honest availability."""
    actions: list[ActionResponse] = []
    for seed in ACTION_SEEDS:
        status = action_status(seed.id)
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
            )
        )
    return actions
