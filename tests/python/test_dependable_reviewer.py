import sqlite3
import subprocess
import time
import urllib.error
from email.message import Message
from pathlib import Path
from typing import cast

import pytest
from fastapi.testclient import TestClient
from review_studio import providers
from review_studio.api import create_app
from review_studio.config import load_review_config
from review_studio.handlers.context import build_dependency_graph, collect_repository_evidence
from review_studio.handlers.github import parse_pull_request_patch
from review_studio.handlers.models import AnalysisSummary, ProviderRuntime
from review_studio.schemas import (
    AIContextPreviewResponse,
    ArtifactResponse,
    JobResponse,
    ReviewSessionResponse,
)


class MemoryCredentials:
    """Test-only credential boundary proving browser and SQLite isolation."""

    def __init__(self) -> None:
        self.values: dict[str, str] = {}

    def get(self, provider_id: str) -> str | None:
        return self.values.get(provider_id)

    def set(self, provider_id: str, credential: str) -> None:
        self.values[provider_id] = credential

    def delete(self, provider_id: str) -> None:
        _ = self.values.pop(provider_id, None)


def test_openai_compatible_endpoint_accepts_base_or_full_route() -> None:
    runtime = ProviderRuntime(
        id="nvidia",
        kind="openai_compatible",
        endpoint="https://integrate.api.nvidia.com/v1/chat/completions",
        model="minimaxai/minimax-m3",
        api_key="synthetic-key",
    )

    full_url, headers, _ = providers._request_payload(  # pyright: ignore[reportPrivateUsage]
        runtime, "CONNECTED", validation=True
    )
    base_url, _, _ = providers._request_payload(  # pyright: ignore[reportPrivateUsage]
        ProviderRuntime(
            id=runtime.id,
            kind=runtime.kind,
            endpoint="https://integrate.api.nvidia.com/v1",
            model=runtime.model,
            api_key=runtime.api_key,
        ),
        "CONNECTED",
        validation=True,
    )

    assert full_url == "https://integrate.api.nvidia.com/v1/chat/completions"
    assert base_url == full_url
    assert headers["accept"] == "application/json"


def test_keyless_openai_compatible_provider_is_loopback_only(tmp_path: Path) -> None:
    runtime = ProviderRuntime(
        id="local",
        kind="openai_compatible",
        endpoint="http://127.0.0.1:11434/v1",
        model="local-model",
        api_key=None,
    )

    url, headers, _ = providers._request_payload(  # pyright: ignore[reportPrivateUsage]
        runtime, "CONNECTED", validation=True
    )

    assert url == "http://127.0.0.1:11434/v1/chat/completions"
    assert "authorization" not in headers

    workspace = tmp_path / "repo"
    make_workspace(workspace)
    application = create_app(
        workspace_root=workspace,
        database_path=tmp_path / "review-studio.sqlite3",
        credential_store=MemoryCredentials(),
    )
    with TestClient(application) as client:
        remote = client.put(
            "/api/providers/local",
            json={
                "kind": "openai_compatible",
                "endpoint": "http://example.test/v1",
                "model": "local-model",
                "authMode": "none",
            },
        )
        local = client.put(
            "/api/providers/local",
            json={
                "kind": "openai_compatible",
                "endpoint": "http://127.0.0.1:11434/v1",
                "model": "local-model",
                "authMode": "none",
            },
        )

    assert remote.status_code == 422
    assert local.status_code == 200
    assert local.json()["authMode"] == "none"
    assert local.json()["hasCredential"] is False


def test_repository_review_policy_loads_bounded_rules_and_ignores(tmp_path: Path) -> None:
    workspace = tmp_path / "repo"
    workspace.mkdir()
    _ = (workspace / ".review-studio").mkdir()
    _ = (workspace / ".review-studio" / "config.toml").write_text(
        """
version = 1
review_model = "review-model"
triage_model = "triage-model"
context = "Prefer evidence-backed findings."
ignore = ["generated/**"]

[[rules]]
id = "security-boundary"
description = "Review changed authentication boundaries."
severity = "high"
paths = ["src/auth/**"]
""",
        encoding="utf-8",
    )

    config = load_review_config(workspace)

    assert config.review_model == "review-model"
    assert config.triage_model == "triage-model"
    assert config.is_ignored("generated/client.ts") is True
    assert config.rules_for("src/auth/login.py")[0].severity == "high"


def test_pull_request_patch_parser_preserves_changed_lines_and_counts() -> None:
    patch = """diff --git a/src/main.ts b/src/main.ts
--- a/src/main.ts
+++ b/src/main.ts
@@ -1,3 +1,3 @@
 export const answer = 41;
-export const oldName = true;
+export const newName = true;
 export const done = true;
"""

    evidence = parse_pull_request_patch(patch)

    assert evidence.changed_files == ("src/main.ts",)
    assert evidence.additions == 1
    assert evidence.deletions == 1
    assert evidence.changed_lines == (("src/main.ts", (2,)),)


def test_dependency_graph_resolves_internal_python_and_typescript_imports(tmp_path: Path) -> None:
    workspace = tmp_path / "repo"
    make_workspace(workspace)
    source = workspace / "src"
    source.mkdir()
    _ = (source / "main.ts").write_text(
        """import { helper } from './helper';
import React from 'react';
export { helper } from './helper';
""",
        encoding="utf-8",
    )
    _ = (source / "helper.ts").write_text("export const helper = () => 42;\n", encoding="utf-8")
    package = workspace / "review_studio"
    package.mkdir()
    _ = (package / "__init__.py").write_text("", encoding="utf-8")
    _ = (package / "entry.py").write_text(
        "from . import helper\nfrom pathlib import Path\n", encoding="utf-8"
    )
    _ = (package / "helper.py").write_text("VALUE = 42\n", encoding="utf-8")

    graph = build_dependency_graph(collect_repository_evidence(workspace))

    assert {edge.target for edge in graph.edges} >= {
        "file:src/helper.ts",
        "file:review_studio/helper.py",
    }
    assert any(edge.kind == "re_export" for edge in graph.edges)
    assert "react" not in graph.unresolved_specifiers


def make_workspace(root: Path) -> None:
    root.mkdir()
    _ = (root / "package.json").write_text('{"name":"trust-fixture"}', encoding="utf-8")
    _ = (root / "main.ts").write_text("export const answer = 41;\n", encoding="utf-8")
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
    _ = (root / "main.ts").write_text("export const answer = 42;\n", encoding="utf-8")


def wait_for_job(client: TestClient, job_id: str) -> JobResponse:
    for _ in range(200):
        response = client.get(f"/api/jobs/{job_id}")
        job = JobResponse.model_validate_json(response.content)
        if job.status in {"succeeded", "failed", "blocked", "cancelled"}:
            return job
        time.sleep(0.01)
    pytest.fail(f"Job {job_id} did not finish")


def test_provider_credentials_never_enter_safe_read_contract_or_sqlite(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace = tmp_path / "repo"
    database = tmp_path / "review-studio.sqlite3"
    make_workspace(workspace)
    credential = "test-provider-secret-value"
    store = MemoryCredentials()

    def connected(_runtime: ProviderRuntime, _prompt: str, *, validation: bool = False) -> str:
        _ = validation
        return "CONNECTED"

    monkeypatch.setattr(providers, "call_provider", connected)
    application = create_app(
        workspace_root=workspace,
        database_path=database,
        artifact_directory=tmp_path / "artifacts",
        credential_store=store,
    )

    with TestClient(application) as client:
        saved = client.put(
            "/api/providers/openai",
            json={
                "kind": "openai",
                "endpoint": "https://api.openai.com/v1",
                "model": "test-model",
                "apiKey": credential,
                "isDefault": True,
            },
        )
        validated = client.post("/api/providers/openai/validate")
        settings = client.get("/api/settings")

    assert saved.status_code == 200
    assert validated.json()["status"] == "connected"
    assert "validatedAt" not in saved.json()
    assert "statusMessage" not in saved.json()
    assert "validatedAt" in validated.json()
    assert "statusMessage" in validated.json()
    assert credential not in settings.text
    assert credential not in database.read_bytes().decode(errors="ignore")
    assert store.values["openai"] == credential


@pytest.mark.parametrize(
    ("failure", "expected"),
    [
        (urllib.error.HTTPError("https://provider", 401, "bad", Message(), None), "invalid_key"),
        (
            urllib.error.HTTPError("https://provider", 404, "missing", Message(), None),
            "model_unavailable",
        ),
        (
            urllib.error.HTTPError("https://provider", 429, "slow down", Message(), None),
            "rate_limited",
        ),
        (urllib.error.URLError("offline"), "endpoint_unreachable"),
        (TypeError("malformed protocol"), "protocol_incompatible"),
    ],
)
def test_provider_validation_normalizes_failure_states(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    failure: Exception,
    expected: str,
) -> None:
    workspace = tmp_path / "repo"
    make_workspace(workspace)
    store = MemoryCredentials()
    stored_secret = "provider-secret-value"  # noqa: S105 - synthetic fixture only
    store.set("openai", stored_secret)

    def fail(*_args: object, **_kwargs: object) -> str:
        raise failure

    monkeypatch.setattr(providers, "call_provider", fail)
    application = create_app(
        workspace_root=workspace,
        database_path=tmp_path / "review-studio.sqlite3",
        artifact_directory=tmp_path / "artifacts",
        credential_store=store,
    )
    with TestClient(application) as client:
        _ = client.put(
            "/api/providers/openai",
            json={
                "kind": "openai",
                "endpoint": "https://api.openai.com/v1",
                "model": "test-model",
                "isDefault": True,
            },
        )
        response = client.post("/api/providers/openai/validate")

    assert response.status_code == 200
    assert response.json()["status"] == expected
    assert stored_secret not in response.text


def test_remote_repository_redaction_removes_common_secret_shapes() -> None:
    source = """
API_KEY = 'super-secret-value'
Authorization: Bearer live-token-value
token=ghp_123456789012345678901234567890
-----BEGIN PRIVATE KEY-----\nsecret\n-----END PRIVATE KEY-----
"""
    redacted = providers.redact_repository_text(source)
    assert "super-secret-value" not in redacted
    assert "live-token-value" not in redacted
    assert "ghp_123456789012345678901234567890" not in redacted
    assert "BEGIN PRIVATE KEY" not in redacted


def test_ai_review_reuses_validated_findings_without_caching_repository_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    providers._AI_CACHE.clear()  # pyright: ignore[reportPrivateUsage]
    calls = 0

    def respond(_runtime: ProviderRuntime, _prompt: str, *, validation: bool = False) -> str:
        nonlocal calls
        _ = validation
        calls += 1
        return (
            '{"findings":[{"path":"main.ts","line":1,"severity":"low",'
            '"category":"maintainability","title":"Review boundary",'
            '"explanation":"Check the changed boundary.","impact":"Low",'
            '"recommendation":"Keep the focused test."}]}'
        )

    monkeypatch.setattr(providers, "call_provider", respond)
    runtime = ProviderRuntime(
        id="cache-test",
        kind="openai",
        endpoint="https://provider.test/v1",
        model="test-model",
        api_key="secret",
    )
    first = providers.review_patch(
        runtime,
        "diff --git a/main.ts b/main.ts",
        ("main.ts",),
        {"main.ts": (1,)},
        focus="cache-test",
    )
    second = providers.review_patch(
        runtime,
        "diff --git a/main.ts b/main.ts",
        ("main.ts",),
        {"main.ts": (1,)},
        focus="cache-test",
    )

    assert calls == 1
    assert first == second


def test_dashboard_action_can_add_optional_ai_findings_to_local_review(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace = tmp_path / "repo"
    store = MemoryCredentials()
    make_workspace(workspace)

    def respond(_runtime: ProviderRuntime, prompt: str, *, validation: bool = False) -> str:
        if validation:
            return "CONNECTED"
        assert "pr.analyze_local" in prompt
        return (
            '{"findings":[{"path":"main.ts","line":1,"severity":"low",'
            '"category":"ai-review","title":"Review changed value",'
            '"explanation":"The changed value deserves a focused test.",'
            '"impact":"Low","recommendation":"Keep the regression test."}]}'
        )

    monkeypatch.setattr(providers, "call_provider", respond)
    application = create_app(
        workspace_root=workspace,
        database_path=tmp_path / "review-studio.sqlite3",
        artifact_directory=tmp_path / "artifacts",
        credential_store=store,
    )
    with TestClient(application) as client:
        _ = client.put(
            "/api/providers/openai",
            json={
                "kind": "openai",
                "endpoint": "https://api.openai.com/v1",
                "model": "test-model",
                "apiKey": "synthetic-key",
                "isDefault": True,
            },
        )
        assert client.post("/api/providers/openai/validate").json()["status"] == "connected"
        preview = AIContextPreviewResponse.model_validate_json(
            client.post(
                "/api/ai/context-preview",
                json={"actionId": "pr.analyze_local", "input": {"baseBranch": "main"}},
            ).content
        )
        queued = client.post(
            "/api/jobs",
            json={
                "actionId": "pr.analyze_local",
                "input": {
                    "baseBranch": "main",
                    "aiEnabled": True,
                    "aiContextDigest": preview.context_digest,
                },
            },
        )
        job = wait_for_job(client, JobResponse.model_validate_json(queued.content).id)

    assert job.status == "succeeded"
    assert job.summary is not None
    summary = AnalysisSummary.model_validate(job.summary)
    assert summary.metrics["aiFindings"] == 1
    assert summary.provenance.network_used is True


def test_review_persists_reloads_becomes_stale_and_creates_audited_files(tmp_path: Path) -> None:
    workspace = tmp_path / "repo"
    database = tmp_path / "review-studio.sqlite3"
    artifacts = tmp_path / "artifacts"
    make_workspace(workspace)
    application = create_app(
        workspace_root=workspace, database_path=database, artifact_directory=artifacts
    )

    with TestClient(application) as client:
        queued = client.post(
            "/api/jobs", json={"actionId": "pr.analyze_local", "input": {"baseBranch": "main"}}
        )
        queued_job = JobResponse.model_validate_json(queued.content)
        job = wait_for_job(client, queued_job.id)
        assert job.summary is not None
        provenance = job.summary["provenance"]
        assert isinstance(provenance, dict)
        assert provenance["worktreeDigest"] == job.repository_state.worktree_digest
        review_id = job.summary["reviewSessionId"]
        assert isinstance(review_id, str)
        initial = client.get(f"/api/reviews/{review_id}")
        draft_response = client.patch(
            f"/api/reviews/{review_id}/draft",
            json={
                "version": 0,
                "summaryMarkdown": "The change narrows the retry path.",
                "checklist": [
                    {
                        "id": "scope",
                        "label": "Change scope is understood",
                        "checked": True,
                        "sourceFindingIds": [],
                    }
                ],
                "comments": [
                    {
                        "id": "comment-1",
                        "body": "Please add a regression test for this branch.",
                        "path": "src/retry.py",
                        "line": 12,
                        "stale": False,
                    }
                ],
            },
        )
        assert draft_response.status_code == 200
        artifact_response = client.post(
            f"/api/reviews/{review_id}/review-file", json={"saveToWorkspace": True}
        )
        artifact = ArtifactResponse.model_validate_json(artifact_response.content)
        download = client.get(f"/api/artifacts/{artifact.id}/download")
        jobs_payload = cast("dict[str, list[object]]", client.get("/api/jobs").json())
        jobs = [JobResponse.model_validate(item) for item in jobs_payload["items"]]

    assert initial.json()["stale"] is False
    assert artifact_response.status_code == 200
    assert download.status_code == 200
    assert download.text.startswith("# Review Studio code review")
    assert "The change narrows the retry path." in download.text
    assert "[x] Change scope is understood" in download.text
    assert "Please add a regression test for this branch." in download.text
    assert any(
        item.action_id == "pr.create_review_file"
        and item.summary is not None
        and item.summary["artifactId"] == artifact.id
        for item in jobs
    )
    assert list((workspace / ".review-studio" / "reviews").glob("review-studio-review-*.md"))

    unchanged = create_app(
        workspace_root=workspace, database_path=database, artifact_directory=artifacts
    )
    with TestClient(unchanged) as client:
        reloaded_after_export = client.get(f"/api/reviews/{review_id}")
    assert reloaded_after_export.json()["stale"] is False

    _ = (workspace / "new-untracked.py").write_text("print('changed')\n", encoding="utf-8")
    restarted = create_app(
        workspace_root=workspace, database_path=database, artifact_directory=artifacts
    )
    with TestClient(restarted) as client:
        reloaded = client.get(f"/api/reviews/{review_id}")

    assert reloaded.status_code == 200
    assert reloaded.json()["stale"] is True
    connection = sqlite3.connect(database)
    try:
        assert connection.execute("PRAGMA user_version").fetchone() == (5,)
    finally:
        connection.close()


def test_revision_triage_carries_same_revision_status_and_reopens_after_change(
    tmp_path: Path,
) -> None:
    workspace = tmp_path / "repo"
    database = tmp_path / "review-studio.sqlite3"
    make_workspace(workspace)
    sensitive = workspace / "security" / "token.ts"
    sensitive.parent.mkdir()
    _ = sensitive.write_text("export const token = true;\n", encoding="utf-8")
    application = create_app(
        workspace_root=workspace,
        database_path=database,
        artifact_directory=tmp_path / "artifacts",
    )

    with TestClient(application) as client:
        first = client.post(
            "/api/jobs", json={"actionId": "pr.analyze_local", "input": {"baseBranch": "main"}}
        )
        first_job = wait_for_job(client, JobResponse.model_validate_json(first.content).id)
        assert first_job.summary is not None
        first_review_id = first_job.summary["reviewSessionId"]
        assert isinstance(first_review_id, str)
        first_review = ReviewSessionResponse.model_validate_json(
            client.get(f"/api/reviews/{first_review_id}").content
        )
        finding_id = next(
            item.id
            for item in first_review.findings
            if item.payload.get("path") == "security/"
        )
        dismissed = client.patch(
            f"/api/reviews/{first_review_id}/findings/{finding_id}",
            json={"status": "dismissed", "reason": "Reviewed locally."},
        )
        second = client.post(
            "/api/jobs", json={"actionId": "pr.analyze_local", "input": {"baseBranch": "main"}}
        )
        second_job = wait_for_job(client, JobResponse.model_validate_json(second.content).id)
        assert second_job.summary is not None
        second_review_id = second_job.summary["reviewSessionId"]
        assert isinstance(second_review_id, str)
        second_review = ReviewSessionResponse.model_validate_json(
            client.get(f"/api/reviews/{second_review_id}").content
        )

        _ = sensitive.write_text("export const token = false;\n", encoding="utf-8")
        third = client.post(
            "/api/jobs", json={"actionId": "pr.analyze_local", "input": {"baseBranch": "main"}}
        )
        third_job = wait_for_job(client, JobResponse.model_validate_json(third.content).id)
        assert third_job.summary is not None
        third_review_id = third_job.summary["reviewSessionId"]
        assert isinstance(third_review_id, str)
        third_review = ReviewSessionResponse.model_validate_json(
            client.get(f"/api/reviews/{third_review_id}").content
        )

    assert dismissed.status_code == 200
    second_status = next(
        item.status
        for item in second_review.findings
        if item.payload.get("path") == "security/"
    )
    third_status = next(
        item.status
        for item in third_review.findings
        if item.payload.get("path") == "security/"
    )
    assert second_status == "dismissed"
    assert third_status == "open"
    metrics = third_job.summary["metrics"]
    assert isinstance(metrics, dict)
    reopened = metrics["triageReopenedFindings"]
    assert isinstance(reopened, int)
    assert reopened >= 1
