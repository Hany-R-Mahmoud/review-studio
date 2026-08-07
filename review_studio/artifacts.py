"""Contained, atomic local review artifacts."""

import os
import re
import tempfile
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from typing import Final, Literal
from uuid import uuid4

from review_studio.handlers.models import AnalysisSummary
from review_studio.schemas import ArtifactResponse, ReviewFindingResponse, ReviewSessionResponse

SAFE_NAME: Final[re.Pattern[str]] = re.compile(r"[^a-zA-Z0-9._-]+")
MAX_ARTIFACT_BYTES: Final[int] = 8 * 1024 * 1024
MAX_HANDOFF_FILES: Final[int] = 100


class ArtifactLimitError(ValueError):
    """Raised when a generated local artifact exceeds the safe size limit."""


def write_artifact(  # noqa: PLR0913
    root: Path,
    *,
    job_id: str,
    review_id: str | None,
    name: str,
    media_type: str,
    content: str,
) -> ArtifactResponse:
    """Write one bounded artifact atomically beneath the application data root."""
    encoded = content.encode("utf-8")
    if len(encoded) > MAX_ARTIFACT_BYTES:
        raise ArtifactLimitError
    safe_name = SAFE_NAME.sub("-", Path(name).name).strip(".-") or "artifact.txt"
    artifact_id = f"artifact-{uuid4().hex}"
    directory = (root / job_id).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    target = (directory / f"{artifact_id}-{safe_name}").resolve()
    _ = target.relative_to(root.resolve())
    descriptor, temporary_name = tempfile.mkstemp(prefix=".review-studio-", dir=directory)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            _ = handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        _ = Path(temporary_name).replace(target)
    except BaseException:
        _ = Path(temporary_name).unlink(missing_ok=True)
        raise
    return ArtifactResponse(
        id=artifact_id,
        job_id=job_id,
        review_id=review_id,
        name=safe_name,
        media_type=media_type,
        size_bytes=len(encoded),
        sha256=sha256(encoded).hexdigest(),
        storage_path=str(target),
        created_at=datetime.now(UTC).isoformat(),
    )


SEVERITY_ORDER: Final[dict[str, int]] = {
    "critical": 0,
    "high": 1,
    "medium": 2,
    "low": 3,
    "info": 4,
}


def _active_findings(review: ReviewSessionResponse) -> list[ReviewFindingResponse]:
    return sorted(
        (finding for finding in review.findings if finding.status not in {"dismissed", "resolved"}),
        key=lambda finding: (
            SEVERITY_ORDER.get(str(finding.payload.get("severity", "info")).lower(), 5),
            str(finding.payload.get("path", "")),
            _line_number(finding.payload),
            str(finding.payload.get("title", "")),
        ),
    )


def _location(payload: Mapping[str, object]) -> str:
    location = str(payload.get("path") or "General review")
    line = payload.get("line")
    return f"{location}:{line}" if line else location


def _line_number(payload: Mapping[str, object]) -> int:
    line = payload.get("line")
    return line if isinstance(line, int) else 0


def _code_evidence(payload: Mapping[str, object]) -> str | None:
    evidence = payload.get("codeSnippet") or payload.get("hunk")
    return str(evidence) if evidence else None


def _render_issue_payload(
    payload: Mapping[str, object],
    issue_number: int,
    *,
    include_validation: bool,
    include_technical: bool = False,
) -> list[str]:
    severity = str(payload.get("severity", "info")).upper()
    title = payload.get("title", "Finding")
    code_evidence = _code_evidence(payload)
    reason = payload.get("explanation", "Review the linked evidence.")
    impact = payload.get("impact")
    recommendation = payload.get("recommendation", "Review the linked evidence.")
    lines = [
        f"### Issue {issue_number} — [{severity}] {title}",
        "",
        f"Location: `{_location(payload)}`",
        "",
        "**Code snippet**",
        "",
    ]
    if code_evidence:
        lines.extend(["```text", code_evidence, "```"])
    else:
        lines.append("_No code snippet was captured for this finding._")
    lines.extend(["", "**Reason**", "", str(reason)])
    if impact:
        lines.extend(["", f"**Impact:** {impact}"])
    lines.extend(["", "**Suggested fix**", "", str(recommendation)])
    if include_validation and payload.get("validationHint"):
        lines.extend(["", f"**Validate with:** {payload['validationHint']}"])
    if include_technical:
        lines.extend(
            [
                "",
                (
                    f"Confidence: `{payload.get('confidence', 'unknown')}` · "
                    f"Verification: `{payload.get('verificationState', 'unverified')}` · "
                    f"Rule: `{payload.get('ruleId', 'unspecified')}`"
                ),
            ]
        )
    lines.append("")
    return lines


def _render_issue(
    finding: ReviewFindingResponse,
    issue_number: int,
    *,
    include_validation: bool,
    include_technical: bool = False,
) -> list[str]:
    return _render_issue_payload(
        finding.payload,
        issue_number,
        include_validation=include_validation,
        include_technical=include_technical,
    )


def _render_output(lines: list[str], output: str) -> None:
    if "\n" in output:
        lines.extend(["```text", output.rstrip(), "```", ""])
    else:
        lines.extend([f"- {output}", ""])


@dataclass(frozen=True, slots=True)
class ActionReportTemplate:
    """Explicit section order for one dashboard action report."""

    sections: tuple[str, ...]
    output_mode: Literal["none", "list", "blocks"] = "none"
    output_heading: str = "Details"


# Every registered action has a deliberate human-report shape. Shared section
# renderers keep output consistent without flattening reviews, plans,
# inventories, and command results into one generic document.
ACTION_REPORT_TEMPLATES: Final[dict[str, ActionReportTemplate]] = {
    "pr.analyze_local": ActionReportTemplate(
        ("metrics", "files", "issues", "outputs"), "list", "Reviewer focus"
    ),
    "pr.analyze_github": ActionReportTemplate(
        ("metrics", "files", "issues", "outputs"), "list", "Reviewer focus"
    ),
    "pr.build_visuals": ActionReportTemplate(
        ("metrics", "visual", "outputs"), "list", "Changed files"
    ),
    "pr.generate_summary": ActionReportTemplate(
        ("metrics", "files", "outputs"), "none", "Verification"
    ),
    "pr.create_review_file": ActionReportTemplate(
        ("metrics", "files", "outputs"), "none", "Next step"
    ),
    "pr.export_report": ActionReportTemplate(("metrics",), "none", "Exported formats"),
    "review.run_full": ActionReportTemplate(
        ("metrics", "files", "issues", "coverage", "outputs"), "list", "Analysis results"
    ),
    "complexity.scan": ActionReportTemplate(("metrics", "issues", "outputs"), "list", "Hotspots"),
    "complexity.create_refactor_plan": ActionReportTemplate(
        ("metrics", "outputs"), "list", "Refactor steps"
    ),
    "test.select_affected": ActionReportTemplate(("metrics", "outputs"), "list", "Selected tests"),
    "test.analyze_coverage": ActionReportTemplate(("metrics", "coverage"), "none"),
    "test.generate_focused": ActionReportTemplate(
        ("metrics", "outputs"), "list", "Focused test proposals"
    ),
    "test.diagnose_failure": ActionReportTemplate(("metrics", "issues"), "none"),
    "lint.run": ActionReportTemplate(("metrics", "outputs"), "blocks", "Lint diagnostics"),
    "lint.evaluate_gate": ActionReportTemplate(
        ("metrics", "outputs"), "blocks", "Gate diagnostics"
    ),
    "deadcode.scan": ActionReportTemplate(
        ("metrics", "issues", "outputs"), "list", "Analyzer notes"
    ),
    "dependency.audit_vulnerabilities": ActionReportTemplate(
        ("metrics", "issues", "outputs"), "list", "Dependency inventory"
    ),
    "dependency.plan_upgrade": ActionReportTemplate(
        ("metrics", "outputs"), "list", "Upgrade steps"
    ),
    "type.scan": ActionReportTemplate(("metrics", "issues", "outputs"), "list", "Analyzer notes"),
    "docs.scan_missing": ActionReportTemplate(
        ("metrics", "issues", "outputs"), "list", "Analyzer notes"
    ),
    "security.scan_secrets": ActionReportTemplate(("metrics", "issues"), "none"),
    "security.review": ActionReportTemplate(("metrics", "issues"), "none"),
    "security.create_remediation_plan": ActionReportTemplate(
        ("metrics", "outputs"), "list", "Remediation steps"
    ),
    "runtime.import_logs": ActionReportTemplate(("metrics", "outputs"), "list", "Failure clusters"),
    "runtime.explain_cluster": ActionReportTemplate(
        ("metrics", "outputs"), "blocks", "Redacted evidence"
    ),
    "verification.discover_checks": ActionReportTemplate(
        ("metrics", "outputs"), "list", "Approved checks"
    ),
    "verification.run_checks": ActionReportTemplate(
        ("metrics", "outputs"), "blocks", "Check results"
    ),
    "release.evaluate_readiness": ActionReportTemplate(
        ("metrics", "outputs"), "list", "Blockers and next steps"
    ),
    "workspace.inspect": ActionReportTemplate(
        ("metrics", "files", "outputs"), "list", "Workspace details"
    ),
    "workspace.git_status": ActionReportTemplate(
        ("metrics", "files", "outputs"), "list", "Git status details"
    ),
}

REPORT_METADATA_KEYS: Final[frozenset[str]] = frozenset(
    {
        "comparisonRevision",
        "comparisonMode",
        "baseBranch",
        "baseRevision",
        "headRevision",
        "url",
        "prNumber",
        "remotePatchFiles",
        "remotePatchAdditions",
        "remotePatchDeletions",
        "aiFindings",
        "aiEnhancementFailed",
        "aiEnhancementSkipped",
        "triagePreviousReview",
    }
)


def _metric_label(key: str) -> str:
    spaced = re.sub(r"(?<!^)([A-Z])", r" \1", key).replace("_", " ")
    return spaced[:1].upper() + spaced[1:]


def _report_metrics(summary: AnalysisSummary) -> list[tuple[str, object]]:
    return [
        (_metric_label(key), value)
        for key, value in summary.metrics.items()
        if key not in REPORT_METADATA_KEYS
        and not any(
            token in key.lower() for token in ("digest", "revision", "provider", "model", "schema")
        )
    ]


def _render_report_section(lines: list[str], heading: str, body: list[str]) -> None:
    if body:
        lines.extend([f"## {heading}", "", *body, ""])


def _render_action_metrics(summary: AnalysisSummary) -> list[str]:
    return [f"- **{label}:** `{value}`" for label, value in _report_metrics(summary)]


def _render_action_files(summary: AnalysisSummary) -> list[str]:
    return [
        f"- `{file.path}` (+{file.additions} / -{file.deletions})"
        for file in summary.files[:MAX_HANDOFF_FILES]
    ]


def _render_action_issues(summary: AnalysisSummary) -> list[str]:
    if not summary.findings:
        return ["No issues were reported by this action."]
    lines: list[str] = []
    for issue_number, finding in enumerate(summary.findings, start=1):
        lines.extend(
            _render_issue_payload(
                finding.model_dump(mode="json", by_alias=True),
                issue_number,
                include_validation=True,
            )
        )
    return lines


def _render_action_visuals(summary: AnalysisSummary) -> list[str]:
    lines: list[str] = []
    for visualization in summary.visualizations:
        lines.extend([f"### {visualization.title}", "", visualization.description, ""])
        files = [node for node in visualization.nodes if node.kind == "file"]
        lines.extend(
            f"- `{node.path or node.label}`: +{node.additions or 0} / -{node.deletions or 0} lines"
            for node in files[:MAX_HANDOFF_FILES]
        )
    return lines


def _render_action_coverage(summary: AnalysisSummary) -> list[str]:
    coverage = summary.coverage_overlay
    if coverage is None:
        return []
    lines = [
        (
            f"- **Covered changed lines:** `{coverage.changed_lines_covered}` "
            f"of `{coverage.changed_lines}`"
        ),
        (
            f"- **Covered executable lines:** `{coverage.covered_lines}` "
            f"of `{coverage.executable_lines}`"
        ),
    ]
    uncovered = [
        f"- `{item.path}:{item.line}`" for item in coverage.lines if item.changed and item.hits == 0
    ]
    if uncovered:
        lines.extend(["", "Uncovered changed lines:", "", *uncovered[:MAX_HANDOFF_FILES]])
    return lines


def _render_action_outputs(summary: AnalysisSummary, template: ActionReportTemplate) -> list[str]:
    outputs = summary.outputs[:MAX_HANDOFF_FILES]
    if not outputs or template.output_mode == "none":
        return []
    if template.output_mode == "blocks":
        lines: list[str] = []
        for index, output in enumerate(outputs, start=1):
            lines.extend([f"### Result {index}", ""])
            _render_output(lines, output)
        return lines
    return [f"- {output}" for output in outputs]


def render_action_markdown(summary: AnalysisSummary, title: str) -> str:
    """Render an explicit action-specific report without metadata noise."""
    template = ACTION_REPORT_TEMPLATES.get(
        summary.action_id,
        ActionReportTemplate(("metrics", "issues", "outputs"), "blocks"),
    )
    lines = [f"# {title}", "", summary.overview.strip(), ""]
    if summary.result_status != "succeeded":
        status_message = {
            "failed": "The action failed after producing the details below.",
            "blocked": "The action could not run with the available prerequisites.",
            "cancelled": "The action was cancelled before a complete result was produced.",
        }.get(summary.result_status, "The action did not complete successfully.")
        _render_report_section(lines, "Outcome", [status_message])
    for section in template.sections:
        if section == "metrics":
            _render_report_section(lines, "Result details", _render_action_metrics(summary))
        elif section == "files":
            _render_report_section(lines, "Changed files", _render_action_files(summary))
        elif section == "issues":
            _render_report_section(lines, "Issues", _render_action_issues(summary))
        elif section == "visual":
            _render_report_section(lines, "Visual summary", _render_action_visuals(summary))
        elif section == "coverage":
            _render_report_section(lines, "Coverage impact", _render_action_coverage(summary))
        elif section == "outputs":
            _render_report_section(
                lines,
                template.output_heading,
                _render_action_outputs(summary, template),
            )
    return "\n".join(lines).rstrip() + "\n"


def _render_checklist(review: ReviewSessionResponse) -> list[str]:
    checklist = (
        [(item.label, item.checked) for item in review.draft.checklist] if review.draft else []
    )
    if not checklist:
        checklist = [
            ("Change scope is understood", False),
            ("Relevant tests or validation are covered", False),
            ("Security-sensitive paths were reviewed", False),
        ]
    return [f"- [{'x' if checked else ' '}] {label}" for label, checked in checklist]


def render_review_markdown(review: ReviewSessionResponse) -> str:
    """Render a concise, human-readable review handoff."""
    active = _active_findings(review)
    completeness = str(review.summary.get("completeness", "unknown"))
    overview = str(review.summary.get("overview", "No summary was produced.")).strip()
    draft_summary = review.draft.summary_markdown.strip() if review.draft else ""
    outcome = (
        "No open findings in the captured evidence."
        if not active
        else "Action needed before merge: review the findings below."
    )
    lines = [
        "# Review Studio code review",
        "",
        "## Review outcome",
        "",
        outcome,
        "",
        "## Change at a glance",
        "",
        f"- Files changed: `{len(review.files)}`",
        (
            f"- Diff: `+{review.context.additions if review.context else 0} / "
            f"-{review.context.deletions if review.context else 0}`"
        ),
        f"- Evidence completeness: `{completeness}`",
        f"- Open findings: `{len(active)}`",
        "",
        "## What changed",
        "",
    ]
    if review.files:
        lines.extend(
            f"- `{file.status}` `{file.path}` (+{file.additions} / -{file.deletions})"
            for file in review.files[:MAX_HANDOFF_FILES]
        )
        if len(review.files) > MAX_HANDOFF_FILES:
            omitted = len(review.files) - MAX_HANDOFF_FILES
            lines.append(f"- _{omitted} additional files omitted from this handoff._")
    else:
        lines.append("No changed-file inventory was captured.")
    lines.extend(
        [
            "",
            "## Review summary",
            "",
            draft_summary or overview,
            "",
            "## Issues requiring action",
            "",
        ]
    )
    if not active:
        lines.append("No open issues. This is not proof that the change is risk-free.")
    for issue_number, finding in enumerate(active, start=1):
        lines.extend(
            _render_issue(
                finding,
                issue_number,
                include_validation=True,
                include_technical=False,
            )
        )
    lines.extend(["## Verification", ""])
    outputs = review.summary.get("outputs")
    if isinstance(outputs, list) and outputs:
        lines.extend(f"- {output}" for output in outputs[:20])
    else:
        lines.append("No separate verification receipt was recorded.")
    lines.extend(["", "## Reviewer checklist", "", *_render_checklist(review), ""])
    lines.extend(["## Suggested inline comments", ""])
    comments = review.draft.comments if review.draft else []
    if comments:
        for comment in comments:
            lines.extend(
                [
                    (
                        f"- `{_location({'path': comment.path, 'line': comment.line})}`: "
                        f"{comment.body}"
                    ),
                ]
            )
    else:
        lines.append("No local comment drafts.")
    lines.extend(
        [
            "",
            "## Review notes",
            "",
            "AI-assisted findings remain unverified until deterministic evidence supports them.",
        ]
    )
    return "\n".join(lines).rstrip() + "\n"


def render_evidence_markdown(review: ReviewSessionResponse) -> str:
    """Render the complete evidence-linked review file."""
    active = [
        finding for finding in review.findings if finding.status not in {"dismissed", "resolved"}
    ]
    lines = [
        "# Review Studio code review",
        "",
        f"Review: `{review.id}`",
        f"Revision: `{review.head_revision}`",
        f"Worktree fingerprint: `{review.worktree_digest}`",
        "",
        "## Summary",
        "",
        str(review.summary.get("overview", "No summary was produced.")),
        "",
        "- Completeness: " + str(review.summary.get("completeness", "unknown")),
        "- Open findings: " + str(len(active)),
        "",
        "## Issues",
        "",
    ]
    if not active:
        lines.append("No open issues. This is not proof that the change is risk-free.")
    for issue_number, finding in enumerate(active, start=1):
        lines.extend(
            _render_issue(
                finding,
                issue_number,
                include_validation=True,
                include_technical=True,
            )
        )
    lines.extend(
        [
            "## Known unknowns",
            "",
            f"Evidence completeness: `{review.summary.get('completeness', 'unknown')}`.",
            "AI-assisted findings remain unverified until deterministic evidence supports them.",
            "",
            "## Provenance",
            "",
            f"Generated locally by Review Studio from job `{review.job_id}`.",
        ]
    )
    provenance = review.summary.get("provenance")
    if isinstance(provenance, dict) and provenance.get("aiProvider"):
        lines.extend(
            [
                "",
                "## AI execution",
                "",
                f"Provider: `{provenance['aiProvider']}`",
                f"Model: `{provenance.get('aiModel', 'unknown')}`",
                (
                    "AI-assisted findings remain unverified until deterministic evidence "
                    "supports them."
                ),
            ]
        )
    return "\n".join(lines).rstrip() + "\n"


def save_workspace_copy(workspace_root: Path, review: ReviewSessionResponse, content: str) -> Path:
    """Write an explicitly requested review copy inside the selected workspace."""
    directory = (workspace_root / ".review-studio" / "reviews").resolve()
    _ = directory.relative_to(workspace_root.resolve())
    directory.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    target = directory / f"review-studio-review-{timestamp}-{review.head_revision[:7]}.md"
    _ = target.write_text(content, encoding="utf-8")
    return target
