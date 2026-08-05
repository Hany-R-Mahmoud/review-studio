import json
import subprocess
import time
import urllib.error
from pathlib import Path
from typing import cast

import pytest
from fastapi.testclient import TestClient
from review_studio import providers
from review_studio.ai_context import build_ai_context, collect_action_evidence
from review_studio.api import create_app
from review_studio.handlers.maintainability import scan_type_safety
from review_studio.handlers.models import (
    ActionRequest,
    AnalysisSummary,
    HandlerSucceeded,
    ProviderRuntime,
)
from review_studio.schemas import AIContextPreviewResponse, AIUsageResponse, JobResponse
from review_studio.ts_analysis import analyze_typescript


class MemoryCredentials:
    """Test-only credential store with the production write-only boundary."""

    def __init__(self) -> None:
        self.values: dict[str, str] = {}

    def get(self, provider_id: str) -> str | None:
        return self.values.get(provider_id)

    def set(self, provider_id: str, credential: str) -> None:
        self.values[provider_id] = credential

    def delete(self, provider_id: str) -> None:
        _ = self.values.pop(provider_id, None)


def make_rich_workspace(root: Path) -> None:
    """Create a mixed TS/Python fixture with tests, reports, logs, and manifests."""
    (root / "src").mkdir(parents=True)
    (root / "tests").mkdir()
    (root / "coverage").mkdir()
    _ = (root / "package.json").write_text(
        json.dumps({"name": "ai-fixture", "dependencies": {"react": "19.0.0"}}),
        encoding="utf-8",
    )
    _ = (root / "pyproject.toml").write_text(
        '[project]\nname = "ai-fixture"\ndependencies = ["pydantic>=2"]\n',
        encoding="utf-8",
    )
    _ = (root / "bun.lock").write_text("lockfileVersion = 1\n", encoding="utf-8")
    _ = (root / "src" / "payment.ts").write_text(
        "/** Calculate a total. */\nexport function total(value: number) { return value; }\n",
        encoding="utf-8",
    )
    _ = (root / "tests" / "payment.test.ts").write_text(
        "import { total } from '../src/payment';\nvoid total(1);\n",
        encoding="utf-8",
    )
    _ = (root / "coverage" / "lcov.info").write_text(
        "SF:src/payment.ts\nDA:1,1\nend_of_record\n", encoding="utf-8"
    )
    _ = (root / "runtime.log").write_text(
        "Authorization: Bearer super-secret-runtime-token\nERROR payment failed\n",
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
    _ = (root / "src" / "payment.ts").write_text(
        (
            "/** Calculate a total. */\nexport function total(value: number) {\n"
            "  if (value < 0) return 0;\n  return value;\n}\n"
        ),
        encoding="utf-8",
    )


def wait_for_job(client: TestClient, job_id: str) -> JobResponse:
    for _ in range(500):
        job = JobResponse.model_validate_json(client.get(f"/api/jobs/{job_id}").content)
        if job.status in {"succeeded", "failed", "blocked", "cancelled"}:
            return job
        time.sleep(0.01)
    pytest.fail(f"Job {job_id} did not finish")


def configure_connected_providers(client: TestClient) -> None:
    for provider_id, kind, endpoint, default in (
        ("primary", "openai", "https://primary.test/v1", True),
        ("fallback", "anthropic", "https://fallback.test/v1", False),
    ):
        response = client.put(
            f"/api/providers/{provider_id}",
            json={
                "kind": kind,
                "endpoint": endpoint,
                "model": f"{provider_id}-model",
                "apiKey": f"{provider_id}-synthetic-key",
                "isDefault": default,
            },
        )
        assert response.status_code == 200
        assert client.post(f"/api/providers/{provider_id}/validate").json()["status"] == "connected"


def test_pack_context_is_specific_bounded_and_secret_redacted(tmp_path: Path) -> None:
    workspace = tmp_path / "repo"
    make_rich_workspace(workspace)
    evidence = collect_action_evidence(workspace, {"baseBranch": "main"})

    test_context = build_ai_context("test.diagnose_failure", evidence)
    dependency_context = build_ai_context("dependency.plan_upgrade", evidence)
    complexity_context = build_ai_context("complexity.create_refactor_plan", evidence)

    assert {"tests", "coverage", "runtime-logs", "source"} <= set(test_context.categories)
    assert "tests/payment.test.ts" in test_context.files
    assert "coverage/lcov.info" in test_context.files
    assert "runtime.log" in test_context.files
    assert "super-secret-runtime-token" not in test_context.content
    assert test_context.redaction_count >= 1
    assert set(dependency_context.files) == {"bun.lock", "package.json", "pyproject.toml"}
    assert "if (value < 0)" not in dependency_context.content
    assert "tests/payment.test.ts" in complexity_context.files
    assert "coverage/lcov.info" not in complexity_context.files
    assert "runtime.log" not in complexity_context.files
    assert complexity_context.byte_count <= 120_000


@pytest.mark.parametrize(
    ("action_id", "required_categories"),
    [
        ("pr.analyze_local", {"source", "tests"}),
        ("pr.generate_summary", {"source", "tests"}),
        ("test.generate_focused", {"source", "tests", "coverage", "runtime-logs"}),
        ("test.diagnose_failure", {"source", "tests", "coverage", "runtime-logs"}),
        ("complexity.create_refactor_plan", {"source"}),
        ("dependency.plan_upgrade", {"manifests-and-lockfiles"}),
        ("docs.scan_missing", {"source"}),
        ("type.scan", {"source"}),
        ("security.review", {"source", "runtime-logs"}),
        ("security.create_remediation_plan", {"source", "runtime-logs"}),
        ("runtime.explain_cluster", {"source", "tests", "coverage", "runtime-logs"}),
        (
            "review.run_full",
            {"source", "tests", "coverage", "runtime-logs", "manifests-and-lockfiles"},
        ),
    ],
)
def test_ai_pack_context_benchmark_covers_every_enriched_action(
    tmp_path: Path, action_id: str, required_categories: set[str]
) -> None:
    workspace = tmp_path / "repo"
    make_rich_workspace(workspace)
    evidence = collect_action_evidence(workspace, {"baseBranch": "main"})

    context = build_ai_context(action_id, evidence)

    assert required_categories <= set(context.categories)
    assert context.action_id == action_id
    assert context.files
    assert context.byte_count <= 120_000
    assert "super-secret-runtime-token" not in context.content


def test_typescript_analyzer_uses_compiler_ast_and_cross_file_references(tmp_path: Path) -> None:
    workspace = tmp_path / "repo"
    make_rich_workspace(workspace)
    evidence = collect_action_evidence(workspace, {"baseBranch": "main"})

    analysis = analyze_typescript(evidence)
    assert analysis.available is True, analysis.reason
    total = next(symbol for symbol in analysis.symbols if symbol.name == "total")

    assert total.documented is True
    assert total.complexity == 2
    assert total.references >= 3


def test_type_scan_uses_ast_nodes_without_matching_harmless_text(tmp_path: Path) -> None:
    workspace = tmp_path / "repo"
    make_rich_workspace(workspace)
    _ = (workspace / "src" / "types.ts").write_text(
        (
            'const harmless = "any @ts-ignore";\n'
            "export const loose: any = 1;\n"
            "// @ts-expect-error fixture suppression\n"
            "export const forced = loose as unknown;\n"
            "void harmless;\n"
        ),
        encoding="utf-8",
    )
    _ = (workspace / "types_fixture.py").write_text(
        (
            "from typing import Any\n"
            'harmless = "Any"\n'
            "def parse(value: Any) -> Any:\n"
            "    return value\n"
        ),
        encoding="utf-8",
    )
    evidence = collect_action_evidence(workspace, {"baseBranch": "main"})

    outcome = scan_type_safety(
        ActionRequest(
            action_id="types.scan_safety",
            workspace_root=workspace,
            input_data={},
            evidence=evidence,
        )
    )

    assert isinstance(outcome, HandlerSucceeded)
    findings = {(item.path, item.line, item.title) for item in outcome.summary.findings}
    assert ("src/types.ts", 2, "Explicit any") in findings
    assert ("src/types.ts", 3, "Type suppression") in findings
    assert ("src/types.ts", 4, "Type assertion") in findings
    assert ("types_fixture.py", 3, "Explicit Any") in findings
    assert not any(line == 1 for path, line, _title in findings if path == "src/types.ts")
    assert not any(line == 2 for path, line, _title in findings if path == "types_fixture.py")


def test_ai_schema_guard_rejects_hallucinations_and_downgrades_far_lines(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    providers._AI_CACHE.clear()  # pyright: ignore[reportPrivateUsage]

    def respond(_runtime: ProviderRuntime, _prompt: str, *, validation: bool = False) -> str:
        _ = validation
        return json.dumps(
            {
                "findings": [
                    {
                        "path": "invented.ts",
                        "line": 1,
                        "severity": "high",
                        "category": "bug",
                        "title": "Fabricated path",
                        "explanation": "This path does not exist.",
                        "impact": "Unknown",
                        "recommendation": "Ignore it.",
                    },
                    {
                        "path": "main.ts",
                        "line": 100,
                        "severity": "urgent",
                        "category": "bug",
                        "title": "Unsupported severity",
                        "explanation": "This severity is invalid.",
                        "impact": "Unknown",
                        "recommendation": "Ignore it.",
                    },
                    {
                        "path": "main.ts",
                        "line": 100,
                        "severity": "low",
                        "category": "maintainability",
                        "title": "General observation",
                        "explanation": "The line is not near the diff.",
                        "impact": "Low",
                        "recommendation": "Review it as a general finding.",
                    },
                ]
            }
        )

    monkeypatch.setattr(providers, "call_provider", respond)
    result = providers.review_context(
        ProviderRuntime(
            id="guard-fixture",
            kind="openai",
            endpoint="https://provider.test/v1",
            model="fixture-model",
            api_key="synthetic-key",
        ),
        "bounded context",
        ("main.ts",),
        {"main.ts": (1, 2)},
        focus="pr.analyze_local",
    )

    assert len(result.findings) == 1
    assert result.findings[0].path == "main.ts"
    assert result.findings[0].line is None
    assert result.findings[0].verification_state == "unverified"


def test_provider_retries_transient_failures_with_a_bounded_budget(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    attempts = 0

    def attempt(_runtime: ProviderRuntime, _prompt: str, *, validation: bool) -> str:
        nonlocal attempts
        _ = validation
        attempts += 1
        if attempts < 3:
            reason = "temporary network failure"
            raise urllib.error.URLError(reason)
        return "CONNECTED"

    monkeypatch.setattr(providers, "_call_provider_once", attempt)
    monkeypatch.setattr(providers, "PROVIDER_RETRY_DELAYS", (0.0, 0.0))
    result = providers.call_provider(
        ProviderRuntime(
            id="retry-fixture",
            kind="openai",
            endpoint="https://provider.test/v1",
            model="fixture-model",
            api_key="synthetic-key",
        ),
        "health check",
        validation=True,
    )

    assert result == "CONNECTED"
    assert attempts == 3


def test_context_preview_fallback_and_usage_ledger_work_end_to_end(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace = tmp_path / "repo"
    make_rich_workspace(workspace)
    store = MemoryCredentials()

    def respond(runtime: ProviderRuntime, prompt: str, *, validation: bool = False) -> str:
        if validation:
            return "CONNECTED"
        assert "test.generate_focused" in prompt
        assert "coverage/lcov.info" in prompt
        if runtime.id == "primary":
            reason = "primary unavailable"
            raise urllib.error.URLError(reason)
        return (
            '{"findings":[{"path":"src/payment.ts","line":3,"severity":"low",'
            '"category":"test-impact","title":"Cover the negative branch",'
            '"explanation":"The changed branch needs a regression test.",'
            '"impact":"A regression may go unnoticed.",'
            '"recommendation":"Add a focused negative-value test."}]}'
        )

    monkeypatch.setattr(providers, "call_provider", respond)
    application = create_app(
        workspace_root=workspace,
        database_path=tmp_path / "review-studio.sqlite3",
        artifact_directory=tmp_path / "artifacts",
        credential_store=store,
    )
    with TestClient(application) as client:
        configure_connected_providers(client)
        unsafe_preview = client.post(
            "/api/ai/context-preview",
            json={"actionId": "verification.run_checks", "input": {"confirmed": True}},
        )
        preview_response = client.post(
            "/api/ai/context-preview",
            json={"actionId": "test.generate_focused", "input": {}},
        )
        preview = AIContextPreviewResponse.model_validate_json(preview_response.content)
        queued = client.post(
            "/api/jobs",
            json={
                "actionId": "test.generate_focused",
                "input": {
                    "aiEnabled": True,
                    "aiContextDigest": preview.context_digest,
                },
            },
        )
        job = wait_for_job(client, JobResponse.model_validate_json(queued.content).id)
        usage_payload = cast("dict[str, list[object]]", client.get("/api/ai/usage").json())
        usage = [AIUsageResponse.model_validate(item) for item in usage_payload["items"]]

    assert unsafe_preview.status_code == 422
    assert preview.provider_id == "primary"
    assert "coverage" in preview.categories
    assert job.status == "succeeded"
    assert job.summary is not None
    summary = AnalysisSummary.model_validate(job.summary)
    assert summary.metrics["aiFindings"] == 1
    assert summary.metrics["aiFallbackAttempt"] == 1
    by_provider = {record.provider_id: record for record in usage}
    assert by_provider["primary"].status == "failed"
    assert by_provider["primary"].fallback_attempt == 0
    assert by_provider["fallback"].status == "succeeded"
    assert by_provider["fallback"].fallback_attempt == 1
    serialized = json.dumps([record.model_dump(mode="json") for record in usage])
    assert "synthetic-key" not in serialized
    assert "PACK-SPECIFIC EVIDENCE" not in serialized


def test_generate_summary_ai_pass_creates_auditable_enriched_artifact(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Given: an explicitly configured provider and a previewed summary context.
    workspace = tmp_path / "repo"
    make_rich_workspace(workspace)

    def respond(_runtime: ProviderRuntime, prompt: str, *, validation: bool = False) -> str:
        if validation:
            return "CONNECTED"
        assert "pr.generate_summary" in prompt
        return (
            '{"findings":[{"path":"src/payment.ts","line":3,"severity":"low",'
            '"category":"review-priority","title":"Cover the negative branch",'
            '"explanation":"The changed branch needs a regression test.",'
            '"impact":"A regression may go unnoticed.",'
            '"recommendation":"Add a focused negative-value test."}]}'
        )

    monkeypatch.setattr(providers, "call_provider", respond)
    application = create_app(
        workspace_root=workspace,
        database_path=tmp_path / "review-studio.sqlite3",
        artifact_directory=tmp_path / "artifacts",
        credential_store=MemoryCredentials(),
    )

    with TestClient(application) as client:
        configure_connected_providers(client)
        preview = AIContextPreviewResponse.model_validate_json(
            client.post(
                "/api/ai/context-preview",
                json={"actionId": "pr.generate_summary", "input": {}},
            ).content
        )
        queued = client.post(
            "/api/jobs",
            json={
                "actionId": "pr.generate_summary",
                "input": {
                    "aiEnabled": True,
                    "aiContextDigest": preview.context_digest,
                },
            },
        )
        job = wait_for_job(client, JobResponse.model_validate_json(queued.content).id)
        assert job.summary is not None
        summary = AnalysisSummary.model_validate(job.summary)
        enriched = summary.artifacts[-1]
        downloaded = client.get(f"/api/artifacts/{enriched.id}/download")

    # Then: the AI contribution is in a separate, identified artifact.
    assert job.status == "succeeded"
    assert len(summary.artifacts) == 2
    assert enriched.provenance.endswith("@ai")
    assert "## AI-assisted assessment" in downloaded.text
    assert "Provider: `openai`" in downloaded.text
    assert "Model: `primary-model`" in downloaded.text
    assert "Cover the negative branch" in downloaded.text


def test_daily_attempt_limit_preserves_deterministic_result(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace = tmp_path / "repo"
    make_rich_workspace(workspace)
    calls = 0

    def respond(_runtime: ProviderRuntime, _prompt: str, *, validation: bool = False) -> str:
        nonlocal calls
        if validation:
            return "CONNECTED"
        calls += 1
        return '{"findings":[]}'

    monkeypatch.setattr(providers, "call_provider", respond)
    application = create_app(
        workspace_root=workspace,
        database_path=tmp_path / "review-studio.sqlite3",
        artifact_directory=tmp_path / "artifacts",
        credential_store=MemoryCredentials(),
    )
    with TestClient(application) as client:
        configure_connected_providers(client)
        settings = client.patch("/api/settings", json={"aiDailyCallLimit": 1})
        assert settings.status_code == 200
        first_preview = AIContextPreviewResponse.model_validate_json(
            client.post(
                "/api/ai/context-preview",
                json={"actionId": "test.generate_focused", "input": {}},
            ).content
        )
        first = client.post(
            "/api/jobs",
            json={
                "actionId": "test.generate_focused",
                "input": {
                    "aiEnabled": True,
                    "aiContextDigest": first_preview.context_digest,
                },
            },
        )
        first_job = wait_for_job(client, JobResponse.model_validate_json(first.content).id)
        second_preview = AIContextPreviewResponse.model_validate_json(
            client.post(
                "/api/ai/context-preview",
                json={"actionId": "complexity.create_refactor_plan", "input": {}},
            ).content
        )
        second = client.post(
            "/api/jobs",
            json={
                "actionId": "complexity.create_refactor_plan",
                "input": {
                    "aiEnabled": True,
                    "aiContextDigest": second_preview.context_digest,
                },
            },
        )
        second_job = wait_for_job(client, JobResponse.model_validate_json(second.content).id)

    assert first_job.status == "succeeded"
    assert second_job.status == "succeeded"
    assert second_job.summary is not None
    summary = AnalysisSummary.model_validate(second_job.summary)
    assert summary.metrics["aiFailureCode"] == "AI_DAILY_BUDGET_REACHED"
    assert calls == 1


def test_changed_context_after_preview_skips_remote_request(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workspace = tmp_path / "repo"
    make_rich_workspace(workspace)
    action_calls = 0

    def respond(_runtime: ProviderRuntime, _prompt: str, *, validation: bool = False) -> str:
        nonlocal action_calls
        if validation:
            return "CONNECTED"
        action_calls += 1
        return '{"findings":[]}'

    monkeypatch.setattr(providers, "call_provider", respond)
    application = create_app(
        workspace_root=workspace,
        database_path=tmp_path / "review-studio.sqlite3",
        artifact_directory=tmp_path / "artifacts",
        credential_store=MemoryCredentials(),
    )
    with TestClient(application) as client:
        configure_connected_providers(client)
        unpreviewed = client.post(
            "/api/jobs",
            json={
                "actionId": "pr.analyze_local",
                "input": {"baseBranch": "main", "aiEnabled": True},
            },
        )
        unpreviewed_job = wait_for_job(
            client, JobResponse.model_validate_json(unpreviewed.content).id
        )
        preview = AIContextPreviewResponse.model_validate_json(
            client.post(
                "/api/ai/context-preview",
                json={"actionId": "pr.analyze_local", "input": {"baseBranch": "main"}},
            ).content
        )
        _ = (workspace / "src" / "payment.ts").write_text(
            "export function total(value: number) { return value + 1; }\n",
            encoding="utf-8",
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

    assert unpreviewed_job.summary is not None
    unpreviewed_summary = AnalysisSummary.model_validate(unpreviewed_job.summary)
    assert unpreviewed_summary.metrics["aiFailureCode"] == "AI_CONTEXT_PREVIEW_REQUIRED"
    assert job.status == "succeeded"
    assert job.summary is not None
    summary = AnalysisSummary.model_validate(job.summary)
    assert summary.metrics["aiFailureCode"] == "AI_CONTEXT_STALE"
    assert action_calls == 0
