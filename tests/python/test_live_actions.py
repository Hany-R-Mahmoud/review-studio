import json
import subprocess
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import TypeAdapter
from review_studio.api import create_app
from review_studio.handlers import github
from review_studio.handlers.context import CheckDefinition
from review_studio.handlers.models import (
    ActionRequest,
    AnalysisSummary,
    HandlerBlocked,
    HandlerSucceeded,
)
from review_studio.handlers.runner import CommandResult
from review_studio.schemas import ActionResponse, JobResponse

LIVE_ANALYSIS_ACTION_COUNT = 28


def run_job(
    client: TestClient, action_id: str, input_data: dict[str, object] | None = None
) -> tuple[int, JobResponse]:
    """Submit one queued job and poll its public contract to a terminal state."""
    response = client.post("/api/jobs", json={"actionId": action_id, "input": input_data or {}})
    queued = JobResponse.model_validate_json(response.content)
    for _ in range(500):
        current = client.get(f"/api/jobs/{queued.id}")
        job = JobResponse.model_validate_json(current.content)
        if job.status in {"succeeded", "blocked", "failed", "cancelled"}:
            return response.status_code, job
        time.sleep(0.01)
    pytest.fail(f"Job {queued.id} did not reach a terminal state")


def _github_result(_: Path, check: CheckDefinition) -> CommandResult:
    return CommandResult(
        check_id=check.id,
        argv=check.argv,
        exit_code=0,
        stdout=json.dumps(
            {
                "number": 42,
                "title": "Harden payment validation",
                "state": "OPEN",
                "baseRefName": "main",
                "headRefName": "feature/payment",
                "headRefOid": "abc123",
                "changedFiles": 3,
                "additions": 18,
                "deletions": 4,
                "url": "https://github.com/example/repo/pull/42",
            }
        ),
        stderr="",
        output_digest="digest-42",
        truncated=False,
    )


def make_analysis_workspace(root: Path) -> None:
    root.mkdir()
    _ = (root / "package.json").write_text(
        json.dumps(
            {
                "name": "analysis-fixture",
                "scripts": {
                    "lint": "bun -e 'console.log(\"lint-ok\")'",
                    "test": "bun -e 'console.log(\"test-ok\")'",
                },
            }
        ),
        encoding="utf-8",
    )
    source = root / "src"
    source.mkdir()
    _ = (source / "payment.ts").write_text(
        "export function total(value: number): number { return value; }\n",
        encoding="utf-8",
    )
    tests = root / "tests"
    tests.mkdir()
    _ = (tests / "payment.test.ts").write_text(
        "import { total } from '../src/payment';\nvoid total(1);\n",
        encoding="utf-8",
    )
    _ = subprocess.run(["git", "init", "-b", "main", str(root)], check=True, capture_output=True)
    _ = subprocess.run(["git", "-C", str(root), "add", "."], check=True, capture_output=True)
    _ = subprocess.run(
        [
            "git",
            "-C",
            str(root),
            "-c",
            "user.name=Review Studio Test",
            "-c",
            "user.email=test@review-studio.local",
            "commit",
            "-m",
            "fixture",
        ],
        check=True,
        capture_output=True,
    )
    _ = (source / "payment.ts").write_text(
        """export function total(value: number): number {
  if (value < 0) return 0;
  return value;
}
""",
        encoding="utf-8",
    )


def test_registered_analysis_actions_have_live_handlers(tmp_path: Path) -> None:
    # Given: an analyzable local repository and the production action registry.
    workspace_root = tmp_path / "repo"
    make_analysis_workspace(workspace_root)
    application = create_app(
        workspace_root=workspace_root,
        database_path=tmp_path / "review-studio.sqlite3",
    )

    # When: the dashboard requests every registered action.
    with TestClient(application) as client:
        response = client.get("/api/actions")
        actions = TypeAdapter(list[ActionResponse]).validate_json(response.content)

    # Then: capability truth reflects the fixture's available evidence and adapters.
    live_actions = [
        action
        for action in actions
        if action.id not in {"workspace.inspect", "workspace.git_status"}
    ]
    assert len(live_actions) == LIVE_ANALYSIS_ACTION_COUNT
    unavailable = {
        action.id: (action.handler_status, action.availability_reason)
        for action in live_actions
        if not action.handler_available
    }
    assert unavailable == {
        "pr.analyze_github": (
            "unconfigured_live",
            "Network access is disabled for the GitHub adapter.",
        ),
        "runtime.import_logs": (
            "missing_prereq",
            "No bounded .log or .txt runtime source was discovered.",
        ),
        "runtime.explain_cluster": (
            "missing_prereq",
            "No bounded .log or .txt runtime source was discovered.",
        ),
    }
    assert all(
        action.handler_status == "ready"
        for action in live_actions
        if action.id not in unavailable
    )


def test_local_diff_analysis_returns_structured_evidence(tmp_path: Path) -> None:
    # Given: a repository with one changed source file.
    workspace_root = tmp_path / "repo"
    make_analysis_workspace(workspace_root)
    application = create_app(
        workspace_root=workspace_root,
        database_path=tmp_path / "review-studio.sqlite3",
    )

    # When: the local PR analysis runs through the public job API.
    with TestClient(application) as client:
        status_code, payload = run_job(client, "pr.analyze_local")

    # Then: the job contains real revision-bound diff evidence.
    assert payload.summary is not None
    summary = AnalysisSummary.model_validate(payload.summary)
    assert status_code == 202
    assert payload.status == "succeeded"
    assert summary.schema_version == 3
    assert summary.action_id == "pr.analyze_local"
    assert summary.metrics["changedFiles"] == 1
    assert (
        next(file.status for file in summary.files if file.path == "src/payment.ts")
        == "modified"
    )
    assert summary.dependency_graph is not None
    assert any(edge.target == "file:src/payment.ts" for edge in summary.dependency_graph.edges)


def test_full_review_writes_evidence_markdown_and_excludes_generated_bundles(
    tmp_path: Path,
) -> None:
    # Given: a changed source file and a generated bundle containing the same risky pattern.
    workspace_root = tmp_path / "repo"
    make_analysis_workspace(workspace_root)
    _ = (workspace_root / "src" / "payment.ts").write_text(
        "export function total(value: string): number { return eval(value); }\n",
        encoding="utf-8",
    )
    generated = workspace_root / ".next" / "dev"
    generated.mkdir(parents=True)
    _ = (generated / "bundle.js").write_text("eval(userInput);\n", encoding="utf-8")
    application = create_app(
        workspace_root=workspace_root,
        database_path=tmp_path / "review-studio.sqlite3",
        artifact_directory=tmp_path / "artifacts",
    )

    # When: the production full-review action runs through the public API.
    with TestClient(application) as client:
        _, job = run_job(client, "review.run_full")
        assert job.summary is not None
        summary = AnalysisSummary.model_validate(job.summary)
        assert len(summary.artifacts) == 1
        downloaded = client.get(f"/api/artifacts/{summary.artifacts[0].id}/download")
        evidence_artifact = client.post(
            f"/api/reviews/{summary.review_session_id}/review-file",
            json={"variant": "evidence"},
        )
        assert evidence_artifact.status_code == 200
        evidence_download = client.get(
            f"/api/artifacts/{evidence_artifact.json()['id']}/download"
        )

    # Then: the default artifact is a readable human review, and generated output
    # does not create findings.
    assert downloaded.status_code == 200
    assert ".next/" not in downloaded.text
    assert "## Review outcome" in downloaded.text
    assert "## Change at a glance" in downloaded.text
    assert "## What changed" in downloaded.text
    assert "## Issues requiring action" in downloaded.text
    assert "**Code snippet**" in downloaded.text
    assert "**Reason**" in downloaded.text
    assert "**Suggested fix**" in downloaded.text
    assert downloaded.text.index("**Code snippet**") < downloaded.text.index("**Reason**")
    assert downloaded.text.index("**Reason**") < downloaded.text.index("**Suggested fix**")
    assert "## Verification" in downloaded.text
    assert "## Review notes" in downloaded.text
    assert "## Evidence and provenance" not in downloaded.text
    assert "Worktree fingerprint" not in downloaded.text
    assert "Revision:" not in downloaded.text
    assert evidence_download.status_code == 200
    assert "## Issues" in evidence_download.text
    assert "**Code snippet**" in evidence_download.text
    assert "**Reason**" in evidence_download.text
    assert "**Suggested fix**" in evidence_download.text
    assert evidence_download.text.index("**Code snippet**") < evidence_download.text.index(
        "**Reason**"
    )
    assert evidence_download.text.index("**Reason**") < evidence_download.text.index(
        "**Suggested fix**"
    )
    assert "Rule: `security/dynamic-code-execution`" in evidence_download.text
    assert "**Validate with:**" in evidence_download.text
    assert all(".next/" not in str(finding.path) for finding in summary.findings)


def test_visualize_pr_changes_returns_a_renderable_change_topology(
    tmp_path: Path,
) -> None:
    # Given: a repository with one changed file under a source directory.
    workspace_root = tmp_path / "repo"
    make_analysis_workspace(workspace_root)
    application = create_app(
        workspace_root=workspace_root,
        database_path=tmp_path / "review-studio.sqlite3",
        artifact_directory=tmp_path / "artifacts",
    )

    # When: the visualization action runs through the public job API.
    with TestClient(application) as client:
        _, job = run_job(client, "pr.build_visuals")

    # Then: the result contains graph data whose links have explicit semantics.
    assert job.summary is not None
    summary = AnalysisSummary.model_validate(job.summary)
    assert job.status == "succeeded"
    assert summary.metrics["edges"] == 1
    assert len(summary.visualizations) == 1
    graph = summary.visualizations[0]
    assert graph.kind == "change_topology"
    assert {node.kind for node in graph.nodes} == {"directory", "file"}
    assert graph.edges[0].kind == "directory_membership"
    assert graph.edges[0].source.startswith("file:")
    assert graph.edges[0].target.startswith("directory:")
    assert len(summary.artifacts) == 1
    artifact = summary.artifacts[0]
    with TestClient(application) as client:
        downloaded = client.get(f"/api/artifacts/{artifact.id}/download")
    assert downloaded.status_code == 200
    assert downloaded.text.startswith("# Visualize PR Changes")
    assert "## Visual summary" in downloaded.text
    assert "worktreeDigest" not in downloaded.text


def test_local_diff_analysis_includes_branch_commits_when_base_is_selected(
    tmp_path: Path,
) -> None:
    # Given: a feature branch with one commit and one additional working-tree change.
    workspace_root = tmp_path / "repo"
    make_analysis_workspace(workspace_root)
    _ = subprocess.run(
        ["git", "-C", str(workspace_root), "switch", "-c", "feature/review"],
        check=True,
        capture_output=True,
    )
    _ = subprocess.run(
        ["git", "-C", str(workspace_root), "add", "src/payment.ts"],
        check=True,
        capture_output=True,
    )
    _ = subprocess.run(
        [
            "git",
            "-C",
            str(workspace_root),
            "-c",
            "user.name=Review Studio Test",
            "-c",
            "user.email=test@review-studio.local",
            "commit",
            "-m",
            "feature change",
        ],
        check=True,
        capture_output=True,
    )
    _ = (workspace_root / "src" / "local.ts").write_text(
        "export const localChange = true;\n",
        encoding="utf-8",
    )
    application = create_app(
        workspace_root=workspace_root,
        database_path=tmp_path / "review-studio.sqlite3",
    )

    # When: local analysis targets the main branch as its comparison base.
    with TestClient(application) as client:
        _, payload = run_job(client, "pr.analyze_local", {"baseBranch": "main"})

    # Then: committed branch work and the working-tree change are both included.
    assert payload.summary is not None
    summary = AnalysisSummary.model_validate(payload.summary)
    assert payload.status == "succeeded"
    assert summary.metrics["changedFiles"] == 2
    assert summary.metrics["baseBranch"] == "main"
    assert set(summary.outputs) == {"src/payment.ts", "src/local.ts"}


def test_local_diff_analysis_blocks_an_unknown_base_branch(tmp_path: Path) -> None:
    # Given: a local repository without the requested comparison branch.
    workspace_root = tmp_path / "repo"
    make_analysis_workspace(workspace_root)
    application = create_app(
        workspace_root=workspace_root,
        database_path=tmp_path / "review-studio.sqlite3",
    )

    # When: local analysis receives a branch name Git cannot resolve.
    with TestClient(application) as client:
        _, payload = run_job(client, "pr.analyze_local", {"baseBranch": "missing/base"})

    # Then: execution stops with a precise prerequisite result.
    assert payload.status == "blocked"
    assert payload.error_code == "BASE_BRANCH_NOT_FOUND"


@pytest.mark.parametrize(
    ("action_id", "expected_heading"),
    [
        ("workspace.inspect", "# Inspect Workspace Structure"),
        ("workspace.git_status", "# Check Git Status"),
    ],
)
def test_workspace_actions_persist_primary_human_report(
    tmp_path: Path, action_id: str, expected_heading: str
) -> None:
    # Given: a local repository with workspace and Git evidence.
    workspace_root = tmp_path / "repo"
    make_analysis_workspace(workspace_root)
    application = create_app(
        workspace_root=workspace_root,
        database_path=tmp_path / "review-studio.sqlite3",
        artifact_directory=tmp_path / "artifacts",
    )

    # When: a workspace action completes through the public job API.
    with TestClient(application) as client:
        _, payload = run_job(client, action_id)
        assert payload.summary is not None
        summary = AnalysisSummary.model_validate(payload.summary)
        assert summary.primary_report_artifact_id is not None
        downloaded = client.get(
            f"/api/artifacts/{summary.primary_report_artifact_id}/download"
        )

    # Then: the primary result is Markdown details without implementation metadata.
    assert payload.status == "succeeded"
    assert downloaded.status_code == 200
    assert downloaded.text.startswith(expected_heading)
    assert "Manifest: package.json" in downloaded.text
    assert "worktreeDigest" not in downloaded.text
    assert '"metrics"' not in downloaded.text


def test_blocked_action_persists_human_report(tmp_path: Path) -> None:
    # Given: a local repository without the requested comparison branch.
    workspace_root = tmp_path / "repo"
    make_analysis_workspace(workspace_root)
    application = create_app(
        workspace_root=workspace_root,
        database_path=tmp_path / "review-studio.sqlite3",
        artifact_directory=tmp_path / "artifacts",
    )

    # When: an action is blocked by an unavailable prerequisite.
    with TestClient(application) as client:
        _, payload = run_job(client, "pr.analyze_local", {"baseBranch": "missing/base"})
        assert payload.summary is not None
        summary = AnalysisSummary.model_validate(payload.summary)
        assert summary.primary_report_artifact_id is not None
        downloaded = client.get(
            f"/api/artifacts/{summary.primary_report_artifact_id}/download"
        )

    # Then: the user receives a readable terminal-state explanation.
    assert payload.status == "blocked"
    assert summary.result_status == "blocked"
    assert downloaded.status_code == 200
    assert "## Outcome" in downloaded.text
    assert "could not resolve base branch" in downloaded.text.lower()


def test_every_analysis_action_has_a_concrete_handler_result(tmp_path: Path) -> None:
    # Given: every analysis action in a small local repository.
    workspace_root = tmp_path / "repo"
    make_analysis_workspace(workspace_root)
    application = create_app(
        workspace_root=workspace_root,
        database_path=tmp_path / "review-studio.sqlite3",
    )

    # When: each action executes through the real job engine.
    with TestClient(application) as client:
        actions_response = client.get("/api/actions")
        actions = TypeAdapter(list[ActionResponse]).validate_json(actions_response.content)
        jobs = [
            run_job(client, action.id)[1]
            for action in actions
            if action.id
            not in {
                "workspace.inspect",
                "workspace.git_status",
            }
        ]

    # Then: every action produces evidence or a precise runtime prerequisite result.
    assert all(job.error_code != "HANDLER_NOT_FOUND" for job in jobs)
    assert all(job.status in {"succeeded", "blocked", "failed"} for job in jobs)


def test_generate_pr_summary_completes_through_public_job_api(tmp_path: Path) -> None:
    # Given: a local repository with a readable diff and no remote provider configured.
    workspace_root = tmp_path / "repo"
    make_analysis_workspace(workspace_root)
    application = create_app(
        workspace_root=workspace_root,
        database_path=tmp_path / "review-studio.sqlite3",
    )

    # When: the deterministic PR summary action is submitted.
    with TestClient(application) as client:
        status_code, job = run_job(client, "pr.generate_summary")

    # Then: the summary is a local terminal result and does not require AI or GitHub access.
    assert status_code == 202
    assert job.status == "succeeded"
    assert job.summary is not None
    assert job.summary["actionId"] == "pr.generate_summary"


def test_generate_pr_summary_persists_downloadable_markdown_artifact(tmp_path: Path) -> None:
    # Given: a local repository and the isolated application artifact store.
    workspace_root = tmp_path / "repo"
    artifact_root = tmp_path / "artifacts"
    make_analysis_workspace(workspace_root)
    application = create_app(
        workspace_root=workspace_root,
        database_path=tmp_path / "review-studio.sqlite3",
        artifact_directory=artifact_root,
    )

    # When: the summary is generated through the public job API.
    with TestClient(application) as client:
        _, job = run_job(client, "pr.generate_summary")
        assert job.summary is not None
        summary = AnalysisSummary.model_validate(job.summary)
        assert len(summary.artifacts) == 1
        artifact = summary.artifacts[0]
        downloaded = client.get(f"/api/artifacts/{artifact.id}/download")

    # Then: the Markdown is persisted, downloadable, and content-addressed.
    assert downloaded.status_code == 200
    assert downloaded.headers["content-type"].startswith("text/markdown")
    assert downloaded.text.startswith("## Change summary")
    assert "## Reviewer focus" in downloaded.text
    assert artifact.name.endswith(".md")
    assert artifact.size_bytes == len(downloaded.content)
    assert artifact.sha256


def test_github_pr_analysis_reports_network_policy_block_without_flag(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Given: a valid PR target and the default network-disabled policy.
    workspace_root = tmp_path / "repo"
    make_analysis_workspace(workspace_root)
    monkeypatch.delenv("REVIEW_STUDIO_ENABLE_NETWORK", raising=False)
    application = create_app(
        workspace_root=workspace_root,
        database_path=tmp_path / "review-studio.sqlite3",
    )

    # When: GitHub analysis is submitted without explicitly enabling its adapter.
    with TestClient(application) as client:
        _, job = run_job(client, "pr.analyze_github", {"prNumber": 42})

    # Then: the user receives a safe, actionable block rather than a fake result.
    assert job.status == "blocked"
    assert job.error_code == "NETWORK_DISABLED"
    assert job.error_message is not None
    assert "REVIEW_STUDIO_ENABLE_NETWORK=1" in job.error_message


def test_secret_scan_masks_detected_value(tmp_path: Path) -> None:
    # Given: a repository containing a credential-shaped test value.
    workspace_root = tmp_path / "repo"
    make_analysis_workspace(workspace_root)
    detected_value = "ghp_" + "abcdefghijklmnopqrstuvwxyz1234567890"
    _ = (workspace_root / "src" / "credential.ts").write_text(
        f'const token = "{detected_value}";\n',
        encoding="utf-8",
    )
    application = create_app(
        workspace_root=workspace_root,
        database_path=tmp_path / "review-studio.sqlite3",
    )

    # When: the live secret scanner runs.
    with TestClient(application) as client:
        _, payload = run_job(client, "security.scan_secrets")

    # Then: evidence reports the finding without persisting the detected value.
    assert payload.summary is not None
    summary = AnalysisSummary.model_validate(payload.summary)
    assert payload.status == "succeeded"
    finding_count = summary.metrics["findings"]
    assert isinstance(finding_count, int)
    assert finding_count >= 1
    assert detected_value not in payload.model_dump_json()


def test_github_analysis_uses_fixed_read_adapter(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Given: network access, a GitHub CLI capability, and a validated PR number.
    workspace_root = tmp_path / "repo"
    make_analysis_workspace(workspace_root)
    monkeypatch.setenv("REVIEW_STUDIO_ENABLE_NETWORK", "1")
    monkeypatch.setattr(github, "run_check", _github_result)

    # When: GitHub analysis invokes its fixed read adapter.
    outcome = github.analyze_github(
        ActionRequest(
            action_id="pr.analyze_github",
            workspace_root=workspace_root,
            input_data={"prNumber": 42},
        )
    )

    # Then: remote metadata is normalized with network provenance.
    assert isinstance(outcome, HandlerSucceeded)
    assert outcome.summary.metrics["prNumber"] == 42
    assert outcome.summary.metrics["changedFiles"] == 3
    assert outcome.summary.provenance.network_used is True


def test_github_analysis_validates_pr_number_before_network_policy(tmp_path: Path) -> None:
    workspace_root = tmp_path / "repo"
    make_analysis_workspace(workspace_root)

    outcome = github.analyze_github(
        ActionRequest(
            action_id="pr.analyze_github",
            workspace_root=workspace_root,
            input_data={},
        )
    )

    assert isinstance(outcome, HandlerBlocked)
    assert outcome.code == "INVALID_ACTION_INPUT"


def test_coverage_analysis_reads_bounded_lcov_artifact(tmp_path: Path) -> None:
    # Given: an existing LCOV report produced by the repository test workflow.
    workspace_root = tmp_path / "repo"
    make_analysis_workspace(workspace_root)
    coverage = workspace_root / "coverage"
    coverage.mkdir()
    _ = (coverage / "lcov.info").write_text(
        "TN:\nSF:src/payment.ts\nDA:1,1\nDA:2,0\nend_of_record\n",
        encoding="utf-8",
    )
    application = create_app(
        workspace_root=workspace_root,
        database_path=tmp_path / "review-studio.sqlite3",
    )

    # When: coverage analysis runs through the public API.
    with TestClient(application) as client:
        _, job = run_job(client, "test.analyze_coverage")

    # Then: the report is parsed rather than reported missing.
    assert job.summary is not None
    summary = AnalysisSummary.model_validate(job.summary)
    assert job.status == "succeeded"
    assert summary.metrics["linesFound"] == 2
    assert summary.metrics["lineCoveragePercent"] == 50.0
    assert summary.coverage_overlay is not None
    assert summary.coverage_overlay.changed_lines == 2
    assert summary.coverage_overlay.changed_lines_covered == 1


def test_coverage_analysis_reads_cobertura_xml_artifact(tmp_path: Path) -> None:
    workspace_root = tmp_path / "repo"
    make_analysis_workspace(workspace_root)
    coverage_xml = (
        '<coverage><packages><package name="fixture"><classes><class name="payment" '
        '{filename}<lines><line number="1" hits="1"/>'
        '<line number="2" hits="0"/></lines></class></classes></package>'
        "</packages></coverage>"
    ).format(filename='filename="src/payment.ts">')
    _ = (workspace_root / "coverage.xml").write_text(coverage_xml, encoding="utf-8")
    application = create_app(
        workspace_root=workspace_root,
        database_path=tmp_path / "review-studio.sqlite3",
    )

    with TestClient(application) as client:
        _, job = run_job(client, "test.analyze_coverage")

    assert job.status == "succeeded"
    assert job.summary is not None
    summary = AnalysisSummary.model_validate(job.summary)
    assert summary.metrics["linesFound"] == 2
    assert summary.metrics["lineCoveragePercent"] == 50.0
    assert summary.coverage_overlay is not None
    assert summary.coverage_overlay.changed_lines == 2


def test_runtime_cluster_redacts_log_credentials(tmp_path: Path) -> None:
    # Given: a supported log whose failure message includes a credential field.
    workspace_root = tmp_path / "repo"
    make_analysis_workspace(workspace_root)
    detected_value = "runtime-credential-value"
    _ = (workspace_root / "runtime.log").write_text(
        f"ValueError: authorization={detected_value}\n",
        encoding="utf-8",
    )
    application = create_app(
        workspace_root=workspace_root,
        database_path=tmp_path / "review-studio.sqlite3",
    )

    # When: the runtime cluster is explained through the live handler.
    with TestClient(application) as client:
        _, job = run_job(client, "runtime.explain_cluster")

    # Then: the persisted result keeps diagnostic shape but not the credential.
    assert job.status == "succeeded"
    assert detected_value not in job.model_dump_json()
