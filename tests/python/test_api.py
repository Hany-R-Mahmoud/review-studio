import re
import sqlite3
import subprocess
import time
from pathlib import Path
from typing import cast

import pytest
from fastapi.testclient import TestClient
from pydantic import TypeAdapter
from review_studio import __version__, cli
from review_studio.api import create_app
from review_studio.jobs import JobService
from review_studio.schemas import (
    ActionPreviewResponse,
    ActionResponse,
    JobResponse,
    JsonValue,
    RefreshResponse,
    WorkspaceResponse,
)
from sqlalchemy.exc import OperationalError
from starlette.websockets import WebSocketDisconnect
from typer.testing import CliRunner

RUNNER = CliRunner()
ANSI_ESCAPE = re.compile(r"\x1b\[[0-9;]*m")


def make_git_workspace(root: Path) -> None:
    root.mkdir()
    _ = (root / "package.json").write_text('{"name":"fixture"}', encoding="utf-8")
    _ = subprocess.run(["git", "init", "-b", "main", str(root)], check=True, capture_output=True)
    _ = subprocess.run(
        ["git", "-C", str(root), "add", "package.json"], check=True, capture_output=True
    )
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


def wait_for_job(client: TestClient, job_id: str) -> JobResponse:
    """Poll one public job contract until it reaches a terminal state."""
    for _ in range(300):
        job = JobResponse.model_validate_json(client.get(f"/api/jobs/{job_id}").content)
        if job.status in {"succeeded", "failed", "blocked", "cancelled"}:
            return job
        time.sleep(0.01)
    pytest.fail(f"Job {job_id} did not finish")


def test_health_reports_review_studio_when_api_is_running() -> None:
    # Given: a running local control-plane application.
    application = create_app()

    # When: the health contract is requested.
    with TestClient(application) as client:
        response = client.get("/api/health")

    # Then: the service identifies itself without exposing credentials.
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "name": "Review Studio", "version": __version__}


def test_workspace_contract_uses_the_selected_repository(tmp_path: Path) -> None:
    # Given: a real local Git workspace and isolated SQLite file.
    workspace_root = tmp_path / "repo"
    make_git_workspace(workspace_root)
    application = create_app(
        workspace_root=workspace_root,
        database_path=tmp_path / "review-studio.sqlite3",
    )

    # When: the current workspace is requested.
    with TestClient(application) as client:
        response = client.get("/api/workspaces/current")

    # Then: repository facts come from that workspace.
    payload = WorkspaceResponse.model_validate_json(response.content)
    assert response.status_code == 200
    assert payload.repository_name == "repo"
    assert payload.branch == "main"
    assert payload.is_git is True
    assert payload.dirty is False
    assert payload.manifests == ["package.json"]


def test_actions_expose_live_local_handlers_truthfully(tmp_path: Path) -> None:
    # Given: the local control plane with no external adapters configured.
    workspace_root = tmp_path / "repo"
    make_git_workspace(workspace_root)
    application = create_app(
        workspace_root=workspace_root,
        database_path=tmp_path / "review-studio.sqlite3",
    )

    # When: registered actions are listed.
    with TestClient(application) as client:
        response = client.get("/api/actions")

    # Then: capability status reflects repository prerequisites.
    action_list = TypeAdapter(list[ActionResponse]).validate_json(response.content)
    actions = {item.id: item for item in action_list}
    assert response.status_code == 200
    assert len(actions) == 30
    assert actions["workspace.inspect"].handler_status == "ready"
    assert actions["workspace.git_status"].handler_status == "ready"
    assert actions["pr.create_review_file"].handler_status == "ready"
    assert actions["review.run_full"].handler_status == "ready"
    assert actions["lint.run"].handler_status == "missing_prereq"
    assert actions["lint.run"].availability_reason == (
        "No repository-owned lint script was discovered."
    )
    assert actions["lint.run"].prerequisites == ["A repository-owned lint script"]
    assert actions["lint.run"].expected_outputs == [
        "Exit code, redacted diagnostics, and output digest",
        "A pass or failed gate bound to the current revision",
    ]
    assert actions["pr.export_report"].expected_outputs == [
        "Revision-bound normalized report evidence",
        "JSON, Markdown, and HTML downloads",
    ]
    assert actions["pr.generate_summary"].expected_outputs == [
        "Deterministic Markdown summary bound to the current revision",
        "Downloadable Markdown artifact",
        "Optional AI-enriched Markdown artifact when explicitly enabled",
    ]
    assert any(action.handler_status != "ready" for action in actions.values())


def test_actions_omit_null_optional_fields_for_dashboard_contract(tmp_path: Path) -> None:
    # Given: the action registry contains optional fields that are unset for some actions.
    workspace_root = tmp_path / "repo"
    make_git_workspace(workspace_root)
    application = create_app(
        workspace_root=workspace_root,
        database_path=tmp_path / "review-studio.sqlite3",
    )

    # When: the dashboard requests the public action catalog.
    with TestClient(application) as client:
        response = client.get("/api/actions")

    # Then: unset optional values are omitted instead of serialized as JSON null.
    assert response.status_code == 200
    payload = cast("list[dict[str, object]]", response.json())
    assert all(value is not None for action in payload for value in action.values())
    assert all(
        value is not None
        for action in payload
        for field in cast("list[dict[str, object]]", action["inputFields"])
        for value in field.values()
    )


def test_command_preview_and_server_confirmation_gate_are_consistent(tmp_path: Path) -> None:
    # Given: a repository-owned lint script exposed through the approved command catalog.
    workspace_root = tmp_path / "repo"
    make_git_workspace(workspace_root)
    _ = (workspace_root / "package.json").write_text(
        '{"name":"fixture","scripts":{"lint":"echo lint-ok"}}', encoding="utf-8"
    )
    application = create_app(
        workspace_root=workspace_root,
        database_path=tmp_path / "review-studio.sqlite3",
    )

    with TestClient(application) as client:
        preview_response = client.post(
            "/api/actions/lint.run/preview",
            json={"actionId": "lint.run", "input": {}},
        )
        preview = ActionPreviewResponse.model_validate_json(preview_response.content)
        unconfirmed = client.post("/api/jobs", json={"actionId": "lint.run", "input": {}})
        blocked = wait_for_job(client, JobResponse.model_validate_json(unconfirmed.content).id)
        confirmed = client.post(
            "/api/jobs",
            json={
                "actionId": "lint.run",
                "input": {
                    "confirmed": True,
                    "confirmationDigest": preview.confirmation_digest,
                },
            },
        )
        completed = wait_for_job(client, JobResponse.model_validate_json(confirmed.content).id)

    assert preview_response.status_code == 200
    assert preview.commands == [["bun", "run", "lint"]]
    assert preview.sources == ["package.json"]
    assert blocked.status == "blocked"
    assert blocked.error_code == "EXECUTION_CONFIRMATION_REQUIRED"
    assert completed.status == "succeeded"


def test_jobs_reviews_events_and_artifacts_are_scoped_to_workspace(tmp_path: Path) -> None:
    # Given: two repositories sharing the durable local database.
    workspace_a = tmp_path / "repo-a"
    workspace_b = tmp_path / "repo-b"
    make_git_workspace(workspace_a)
    make_git_workspace(workspace_b)
    database = tmp_path / "review-studio.sqlite3"
    artifacts = tmp_path / "artifacts"
    application_a = create_app(
        workspace_root=workspace_a, database_path=database, artifact_directory=artifacts
    )
    application_b = create_app(
        workspace_root=workspace_b, database_path=database, artifact_directory=artifacts
    )

    with TestClient(application_a) as client_a:
        queued = client_a.post(
            "/api/jobs",
            json={"actionId": "pr.analyze_local", "input": {"baseBranch": "main"}},
        )
        job = wait_for_job(client_a, JobResponse.model_validate_json(queued.content).id)
        assert job.summary is not None
        review_id = job.summary["reviewSessionId"]
        assert isinstance(review_id, str)
        artifact = client_a.post(
            f"/api/reviews/{review_id}/review-file", json={"saveToWorkspace": False}
        )
        artifact_payload = cast("dict[str, object]", artifact.json())
        artifact_id = artifact_payload["id"]
        assert isinstance(artifact_id, str)

    with TestClient(application_b) as client_b:
        listed = client_b.get("/api/jobs")
        foreign_job = client_b.get(f"/api/jobs/{job.id}")
        foreign_events = client_b.get(f"/api/jobs/{job.id}/events")
        foreign_review = client_b.get(f"/api/reviews/{review_id}")
        foreign_artifact = client_b.get(f"/api/artifacts/{artifact_id}/download")

    assert listed.status_code == 200
    assert listed.json()["items"] == []
    assert foreign_job.status_code == 404
    assert foreign_events.status_code == 404
    assert foreign_review.status_code == 404
    assert foreign_artifact.status_code == 404


def test_refresh_persists_a_terminal_git_status_job(tmp_path: Path) -> None:
    # Given: a clean Git workspace and isolated control-plane database.
    workspace_root = tmp_path / "repo"
    make_git_workspace(workspace_root)
    database_path = tmp_path / "review-studio.sqlite3"
    application = create_app(
        workspace_root=workspace_root,
        database_path=database_path,
    )

    # When: the workspace refresh action runs.
    with TestClient(application) as client:
        refresh = client.post("/api/workspaces/refresh")
        refresh_payload = RefreshResponse.model_validate_json(refresh.content)
        job_id = refresh_payload.job_id
        job = client.get(f"/api/jobs/{job_id}")
        events = client.get(f"/api/jobs/{job_id}/events")

    # Then: the persisted job and SSE replay agree on the terminal outcome.
    assert refresh.status_code == 200
    job_payload = JobResponse.model_validate_json(job.content)
    assert job_payload.status == "succeeded"
    assert job_payload.action_id == "workspace.git_status"
    assert job_payload.progress == 100
    assert '"type":"status"' in events.text
    assert '"progress":100' in events.text
    assert '"status":"succeeded"' in events.text


def test_queued_job_responses_omit_absent_optional_values(tmp_path: Path) -> None:
    # Given: a registered background action.
    workspace_root = tmp_path / "repo"
    make_git_workspace(workspace_root)
    application = create_app(
        workspace_root=workspace_root,
        database_path=tmp_path / "review-studio.sqlite3",
    )

    # When: a queued job is created.
    with TestClient(application) as client:
        created = client.post(
            "/api/jobs",
            json={"actionId": "pr.analyze_local", "input": {}},
        )

    # Then: 202 returns immediately and absent values are not serialized as nulls.
    assert created.status_code == 202
    assert created.json()["status"] == "queued"
    assert "startedAt" not in created.json()
    assert "exitCode" not in created.json()


def test_locked_database_returns_actionable_service_unavailable_response(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Given: a local service whose SQLite write is contended by another process.
    workspace_root = tmp_path / "repo"
    make_git_workspace(workspace_root)

    async def locked_create(
        _self: JobService,
        _action_id: str,
        _input_data: dict[str, JsonValue],
        *,
        predecessor_id: str | None = None,
    ) -> JobResponse:
        _ = predecessor_id
        statement = "INSERT INTO jobs"
        cause = sqlite3.OperationalError("database is locked")
        raise OperationalError(statement, {}, cause)

    monkeypatch.setattr(JobService, "create", locked_create)
    application = create_app(
        workspace_root=workspace_root,
        database_path=tmp_path / "review-studio.sqlite3",
    )

    # When: a job is submitted while the local database is busy.
    with TestClient(application) as client:
        response = client.post("/api/jobs", json={"actionId": "pr.generate_summary", "input": {}})

    # Then: the client receives a safe, actionable response instead of opaque HTTP 500.
    assert response.status_code == 503
    assert "database is busy" in response.json()["detail"]


def test_cli_help_exposes_only_loopback_server_options() -> None:
    # Given: the canonical Review Studio command.
    command = cli.app

    # When: its help surface is requested.
    result = RUNNER.invoke(command, ["--help"])

    # Then: the server is configurable without exposing a public host switch.
    assert result.exit_code == 0
    visible_output = ANSI_ESCAPE.sub("", result.output)
    assert "--workspace" in visible_output
    assert "--port" in visible_output
    assert "--host" not in visible_output


def test_dashboard_build_is_served_from_the_control_plane(tmp_path: Path) -> None:
    # Given: a built dashboard and an isolated repository.
    workspace_root = tmp_path / "repo"
    make_git_workspace(workspace_root)
    static_directory = tmp_path / "dist"
    static_directory.mkdir()
    _ = (static_directory / "index.html").write_text(
        "<!doctype html><title>Review Studio</title>",
        encoding="utf-8",
    )
    application = create_app(
        workspace_root=workspace_root,
        database_path=tmp_path / "review-studio.sqlite3",
        static_directory=static_directory,
    )

    # When: the loopback dashboard root and a client-side route are requested.
    with TestClient(application) as client:
        response = client.get("/")
        deep_link = client.get("/jobs/job-1")

    # Then: the same process serves the production UI and its history routes.
    assert response.status_code == 200
    assert "<title>Review Studio</title>" in response.text
    assert response.headers["x-robots-tag"] == "noindex, nofollow, noarchive, nosnippet"
    assert deep_link.status_code == 200
    assert "<title>Review Studio</title>" in deep_link.text


def test_dashboard_publishes_private_crawler_policy(tmp_path: Path) -> None:
    # Given: Review Studio's loopback control plane.
    application = create_app(database_path=tmp_path / "review-studio.sqlite3")

    # When: a crawler requests the conventional policy endpoint.
    with TestClient(application) as client:
        response = client.get("/robots.txt")

    # Then: the endpoint is plain text and disallows every dashboard route.
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert response.headers["x-robots-tag"] == "noindex, nofollow, noarchive, nosnippet"
    assert response.text == "User-agent: *\nDisallow: /\n"


def test_dashboard_rejects_websocket_without_crashing_static_mount(tmp_path: Path) -> None:
    # Given: the production dashboard mounted at the HTTP catch-all route.
    static_directory = tmp_path / "dist"
    static_directory.mkdir()
    _ = (static_directory / "index.html").write_text(
        "<!doctype html><title>Review Studio</title>",
        encoding="utf-8",
    )
    application = create_app(
        database_path=tmp_path / "review-studio.sqlite3",
        static_directory=static_directory,
    )

    # When: a browser or extension probes the dashboard with WebSocket.
    with (
        TestClient(application) as client,
        pytest.raises(WebSocketDisconnect) as disconnect,
        client.websocket_connect("/"),
    ):
        pass

    # Then: the unsupported protocol is closed normally instead of raising HTTP 500.
    assert disconnect.value.code == 1008
