from review_studio.artifacts import ACTION_REPORT_TEMPLATES, render_action_markdown
from review_studio.handlers.models import AnalysisProvenance, AnalysisSummary, FindingEvidence
from review_studio.registry import ACTION_SEEDS


def _summary(action_id: str, **overrides: object) -> AnalysisSummary:
    values: dict[str, object] = {
        "action_id": action_id,
        "overview": "A readable action result.",
        "completeness": "complete",
        "metrics": {
            "changedFiles": 2,
            "worktreeDigest": "internal-digest",
            "aiFindings": 1,
        },
        "findings": [],
        "outputs": ["A useful detail."],
        "provenance": AnalysisProvenance(
            handler="review-studio/test",
            workspace="/private/workspace",
            revision="internal-revision",
            sources=["test"],
            worktree_digest="internal-digest",
        ),
    }
    values.update(overrides)
    return AnalysisSummary.model_validate(values)


def test_report_templates_cover_every_registered_action() -> None:
    assert set(ACTION_REPORT_TEMPLATES) == {seed.id for seed in ACTION_SEEDS}


def test_action_report_is_readable_and_omits_execution_metadata() -> None:
    report = render_action_markdown(_summary("complexity.scan"), "Scan Code Complexity")

    assert report.startswith("# Scan Code Complexity")
    assert "A readable action result." in report
    assert "Changed Files" in report
    assert "internal-digest" not in report
    assert "internal-revision" not in report
    assert "worktreeDigest" not in report
    assert "aiFindings" not in report


def test_issue_template_orders_snippet_reason_and_fix_without_metadata() -> None:
    finding = FindingEvidence(
        id="finding-1",
        severity="high",
        category="security",
        title="Unsafe execution",
        explanation="User-controlled input reaches the executor.",
        path="src/run.ts",
        line=12,
        code_snippet="execute(input)",
        confidence="inferred",
        verification_state="unverified",
        recommendation="Validate and constrain the command before execution.",
        rule_id="security/unsafe-execution",
    )
    report = render_action_markdown(
        _summary("security.review", findings=[finding]),
        "Review Security Vulnerabilities",
    )

    assert report.index("**Code snippet**") < report.index("**Reason**")
    assert report.index("**Reason**") < report.index("**Suggested fix**")
    assert "Confidence:" not in report
    assert "Rule:" not in report


def test_terminal_action_report_explains_blocked_outcome() -> None:
    report = render_action_markdown(
        _summary(
            "verification.run_checks",
            result_status="blocked",
            overview="No approved check can run.",
            outputs=["Confirm the fixed command preview before execution."],
        ),
        "Run Verification Checks",
    )

    assert "## Outcome" in report
    assert "could not run" in report
    assert "Confirm the fixed command preview" in report


def test_workspace_report_uses_details_instead_of_raw_payload_keys() -> None:
    report = render_action_markdown(
        _summary(
            "workspace.inspect",
            metrics={"dirty": True, "manifestCount": 2, "changedFiles": 1},
            outputs=["Manifest: package.json", "Changed file: src/app.ts"],
        ),
        "Inspect Workspace Structure",
    )

    assert "## Result details" in report
    assert "Manifest: package.json" in report
    assert '"metrics"' not in report
    assert "raw payload" not in report.lower()
