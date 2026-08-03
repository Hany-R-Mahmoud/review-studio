"""User-facing prerequisites and outcomes for stable actions."""

from dataclasses import dataclass
from typing import Final


@dataclass(frozen=True, slots=True)
class ActionContract:
    """Concise execution contract displayed beside an action."""

    prerequisites: tuple[str, ...]
    outputs: tuple[str, ...]


MODULE_CONTRACTS: Final[dict[str, ActionContract]] = {
    "pr": ActionContract(
        ("A selected Git workspace with a readable diff",),
        ("Revision-bound change metrics and risk findings", "Evidence-linked review material"),
    ),
    "complexity": ActionContract(
        ("Supported source files in the selected workspace",),
        ("Transparent complexity proxy metrics", "Hotspots or a non-mutating refactor plan"),
    ),
    "test": ActionContract(
        ("Changed source, tests, coverage, or failure logs as required",),
        ("Affected-test or coverage evidence", "Focused proposals or failure hypotheses"),
    ),
    "lint": ActionContract(
        ("A repository-owned lint script",),
        (
            "Exit code, redacted diagnostics, and output digest",
            "A pass or failed gate bound to the current revision",
        ),
    ),
    "deadcode": ActionContract(
        ("Supported source files in the selected workspace",),
        ("Conservative unused-export candidates", "Confidence and removal guidance"),
    ),
    "dependency": ActionContract(
        ("A readable package manifest and any existing lockfile",),
        ("Dependency inventory and advisory completeness", "A staged, non-mutating upgrade plan"),
    ),
    "type": ActionContract(
        ("Supported typed source files",),
        ("Type-escape findings with source locations", "A transparent type-safety score"),
    ),
    "docs": ActionContract(
        ("Supported public source symbols",),
        ("Missing-documentation findings", "Evidence-linked documentation guidance"),
    ),
    "security": ActionContract(
        ("Bounded readable repository content",),
        ("Redacted secret or static-security findings", "Prioritized remediation guidance"),
    ),
    "runtime": ActionContract(
        ("A bounded local .log or .txt failure source",),
        ("Redacted normalized failure clusters", "Ranked deterministic cluster evidence"),
    ),
    "verification": ActionContract(
        ("Repository-owned package.json check scripts",),
        ("Approved fixed-argv command results", "Redacted output digests and pass/fail evidence"),
    ),
    "release": ActionContract(
        ("Git state and discoverable approved checks",),
        ("Ready, blocked, or unknown local decision", "Explicit blockers and next evidence step"),
    ),
    "workspace": ActionContract(
        ("A readable selected workspace",),
        ("Current Git and manifest facts", "Dirty state and changed-file evidence"),
    ),
}

GITHUB_READ_CONTRACT: Final[ActionContract] = ActionContract(
    ("REVIEW_STUDIO_ENABLE_NETWORK=1", "GitHub CLI authentication", "An integer PR number"),
    ("Normalized GitHub PR metadata", "Network-aware provenance and redacted diagnostics"),
)
LOCAL_DIFF_CONTRACT: Final[ActionContract] = ActionContract(
    ("A local Git repository", "A resolvable base branch when one is selected"),
    (
        "Committed branch changes plus staged and unstaged local changes",
        "Revision-bound risk findings and changed-file evidence",
    ),
)
VISUAL_CONTRACT: Final[ActionContract] = ActionContract(
    ("A selected Git workspace with a readable diff",),
    (
        "Rendered changed-file topology graph",
        "Per-file change weights and explicit directory-membership links",
    ),
)
REVIEW_FILE_CONTRACT: Final[ActionContract] = ActionContract(
    ("A selected local Git workspace",),
    (
        "Contained editable Markdown review",
        "Optional explicit .review-studio/reviews workspace copy",
    ),
)
REPORT_EXPORT_CONTRACT: Final[ActionContract] = ActionContract(
    ("A selected Git workspace with a readable diff",),
    ("Revision-bound normalized report evidence", "JSON, Markdown, and HTML downloads"),
)
SUMMARY_CONTRACT: Final[ActionContract] = ActionContract(
    ("A selected Git workspace with a readable diff",),
    (
        "Deterministic Markdown summary bound to the current revision",
        "Downloadable Markdown artifact",
        "Optional AI-enriched Markdown artifact when explicitly enabled",
    ),
)


ACTION_CONTRACTS: Final[dict[str, ActionContract]] = {
    "pr.analyze_local": LOCAL_DIFF_CONTRACT,
    "pr.build_visuals": VISUAL_CONTRACT,
    "pr.analyze_github": GITHUB_READ_CONTRACT,
    "pr.create_review_file": REVIEW_FILE_CONTRACT,
    "pr.generate_summary": SUMMARY_CONTRACT,
    "pr.export_report": REPORT_EXPORT_CONTRACT,
}


def action_contract(action_id: str, module_id: str) -> ActionContract:
    """Resolve one visible action contract without changing execution policy."""
    return ACTION_CONTRACTS.get(action_id, MODULE_CONTRACTS[module_id])
