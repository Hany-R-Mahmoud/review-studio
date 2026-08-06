"""Review Studio HTTP boundary."""

import asyncio
import base64
import json
from collections.abc import AsyncGenerator, AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import ClassVar, cast, override
from urllib.parse import urlparse

import orjson
from anyio.to_thread import run_sync
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from platformdirs import user_data_path
from pydantic import BaseModel, ConfigDict
from sqlalchemy.exc import OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.status import HTTP_404_NOT_FOUND
from starlette.types import Receive, Scope, Send

from review_studio import __version__
from review_studio.action_preview import build_action_preview
from review_studio.ai_context import build_ai_context, collect_action_evidence
from review_studio.artifacts import (
    render_evidence_markdown,
    render_review_markdown,
    save_workspace_copy,
    write_artifact,
)
from review_studio.database import Database
from review_studio.handlers.dispatch import execute_action
from review_studio.handlers.models import ActionRequest, HandlerSucceeded
from review_studio.jobs import AI_ENRICHABLE_ACTIONS, ActionNotFoundError, JobService
from review_studio.providers import CredentialStore, KeyringCredentialStore, ProviderService
from review_studio.registry import list_actions
from review_studio.repository import inspect_workspace
from review_studio.schemas import (
    ActionPreviewRequest,
    ActionPreviewResponse,
    ActionResponse,
    AIContextPreviewRequest,
    AIContextPreviewResponse,
    AIUsagePageResponse,
    ArtifactResponse,
    CreateJobRequest,
    FindingPatchRequest,
    JobPageResponse,
    JobResponse,
    ProviderResponse,
    ProviderWriteRequest,
    RefreshResponse,
    ReviewComparisonResponse,
    ReviewDraftPatchRequest,
    ReviewDraftResponse,
    ReviewFileRequest,
    ReviewFindingResponse,
    ReviewSessionResponse,
    SettingsPatchRequest,
    SettingsResponse,
    WorkspaceResponse,
)


class HealthResponse(BaseModel):
    """Public service identity."""

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)

    status: str
    name: str
    version: str


class DashboardStaticFiles(StaticFiles):
    """Serve the dashboard entry point for client-side history routes."""

    @override
    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Reject unsupported WebSockets before Starlette's HTTP-only assertion."""
        if scope["type"] == "websocket":
            await send({"type": "websocket.close", "code": 1008})
            return
        await super().__call__(scope, receive, send)

    @override
    async def get_response(self, path: str, scope: Scope) -> Response:
        """Fall back to index.html without masking unknown API routes."""
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as error:
            if error.status_code != HTTP_404_NOT_FOUND or path.startswith("api/"):
                raise
            return await super().get_response("index.html", scope)


def register_workspace_routes(application: FastAPI, root: Path, jobs: JobService) -> None:
    """Register health, workspace, action, and refresh contracts."""

    async def _health() -> HealthResponse:
        return HealthResponse(status="ok", name="Review Studio", version=__version__)

    async def _current_workspace() -> WorkspaceResponse:
        return await run_sync(inspect_workspace, root)

    async def _actions() -> list[ActionResponse]:
        return list_actions(root)

    async def _action_preview(
        action_id: str, payload: ActionPreviewRequest
    ) -> ActionPreviewResponse:
        if payload.action_id != action_id:
            raise HTTPException(status_code=400, detail="Action ID does not match the route.")
        try:
            return await run_sync(build_action_preview, root, action_id, payload.input)
        except ValueError as error:
            raise HTTPException(status_code=409, detail=str(error)) from error

    async def _refresh_workspace() -> RefreshResponse:
        job = await jobs.create("workspace.git_status", {})
        _ = await jobs.wait(job.id)
        workspace = await run_sync(inspect_workspace, root)
        return RefreshResponse(
            message="Workspace refresh completed", job_id=job.id, workspace=workspace
        )

    async def _robots() -> Response:
        return Response(
            "User-agent: *\nDisallow: /\n",
            media_type="text/plain",
            headers={"X-Robots-Tag": "noindex, nofollow, noarchive, nosnippet"},
        )

    application.add_api_route("/robots.txt", _robots, methods=["GET"], include_in_schema=False)
    application.add_api_route("/api/health", _health, methods=["GET"])
    application.add_api_route("/api/workspaces/current", _current_workspace, methods=["GET"])
    application.add_api_route(
        "/api/actions",
        _actions,
        methods=["GET"],
        response_model_exclude_none=True,
    )
    application.add_api_route(
        "/api/actions/{action_id}/preview",
        _action_preview,
        methods=["POST"],
        response_model_exclude_none=True,
    )
    application.add_api_route("/api/workspaces/refresh", _refresh_workspace, methods=["POST"])


def _job_cursor(queued_at: str, job_id: str) -> str:
    """Encode a stable opaque history cursor."""
    payload = json.dumps([queued_at, job_id], separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(payload).decode().rstrip("=")


def _decode_job_cursor(cursor: str | None) -> tuple[str, str] | None:
    """Decode a history cursor, rejecting malformed client input."""
    if not cursor:
        return None
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        decoded = cast("object", json.loads(base64.urlsafe_b64decode(padded).decode()))
    except (ValueError, TypeError, json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(status_code=400, detail="Invalid job history cursor") from None
    if not isinstance(decoded, list):
        raise HTTPException(status_code=400, detail="Invalid job history cursor")
    values = cast("list[object]", decoded)
    if len(values) != len(("queued_at", "job_id")):
        raise HTTPException(status_code=400, detail="Invalid job history cursor")
    queued_at, job_id = values
    if not isinstance(queued_at, str) or not isinstance(job_id, str):
        raise HTTPException(status_code=400, detail="Invalid job history cursor")
    return queued_at, job_id


def register_job_routes(  # noqa: C901
    application: FastAPI, database: Database, jobs: JobService, root: Path
) -> None:
    """Register persisted job and SSE contracts."""
    workspace_id = inspect_workspace(root).id

    async def _create_job(payload: CreateJobRequest) -> JobResponse:
        try:
            return await jobs.create(payload.action_id, payload.input)
        except ActionNotFoundError as error:
            raise HTTPException(status_code=404, detail=str(error)) from error

    async def _all_jobs(
        limit: int = 50, cursor: str | None = None, query: str | None = None
    ) -> JobPageResponse:
        bounded_limit = max(1, min(limit, 100))
        items, has_more = await database.page_jobs(
            workspace_id,
            limit=bounded_limit,
            after=_decode_job_cursor(cursor),
            query_text=query.strip() if query else None,
        )
        next_cursor = _job_cursor(items[-1].queued_at, items[-1].id) if has_more and items else None
        return JobPageResponse(items=items, next_cursor=next_cursor)

    async def _get_job(job_id: str) -> JobResponse:
        job = await database.get_job(job_id, workspace_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Job not found")
        return job

    async def _job_events(job_id: str) -> StreamingResponse:
        if await database.get_job(job_id, workspace_id) is None:
            raise HTTPException(status_code=404, detail="Job not found")

        async def stream() -> AsyncIterator[bytes]:
            last_sequence = 0
            while True:
                events = await database.list_events(job_id)
                for event in events:
                    if event.sequence <= last_sequence:
                        continue
                    last_sequence = event.sequence
                    yield b"data: " + orjson.dumps(event.model_dump(by_alias=True)) + b"\n\n"
                job = await database.get_job(job_id, workspace_id)
                if job is None or job.status in {"succeeded", "failed", "cancelled", "blocked"}:
                    break
                await asyncio.sleep(0.15)

        return StreamingResponse(stream(), media_type="text/event-stream")

    application.add_api_route(
        "/api/jobs",
        _create_job,
        methods=["POST"],
        status_code=202,
        response_model_exclude_none=True,
    )
    application.add_api_route(
        "/api/jobs", _all_jobs, methods=["GET"], response_model_exclude_none=True
    )
    application.add_api_route(
        "/api/jobs/{job_id}",
        _get_job,
        methods=["GET"],
        response_model_exclude_none=True,
    )
    application.add_api_route("/api/jobs/{job_id}/events", _job_events, methods=["GET"])

    async def _cancel_job(job_id: str) -> JobResponse:
        if await database.get_job(job_id, workspace_id) is None:
            raise HTTPException(status_code=404, detail="Job not found")
        job = await jobs.cancel(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Job not found")
        return job

    async def _retry_job(job_id: str) -> JobResponse:
        if await database.get_job(job_id, workspace_id) is None:
            raise HTTPException(status_code=404, detail="Job not found")
        job = await jobs.retry(job_id)
        if job is None:
            raise HTTPException(status_code=409, detail="Only terminal jobs can be retried")
        return job

    application.add_api_route("/api/jobs/{job_id}/cancel", _cancel_job, methods=["POST"])
    application.add_api_route(
        "/api/jobs/{job_id}/retry", _retry_job, methods=["POST"], status_code=202
    )


def register_settings_routes(  # noqa: C901
    application: FastAPI,
    database: Database,
    providers: ProviderService,
    jobs: JobService,
    storage_root: Path,
) -> None:
    """Register safe provider configuration and validation contracts."""

    async def _settings() -> SettingsResponse:
        provider_list = await database.list_providers()
        default = next((provider.id for provider in provider_list if provider.is_default), None)
        concurrency = int(await database.get_setting("concurrency_limit", "2"))
        daily_limit = int(await database.get_setting("ai_daily_call_limit", "25"))
        fallback_enabled = (
            await database.get_setting("ai_fallback_enabled", "true")
        ).lower() == "true"
        return SettingsResponse(
            storage_path=str(storage_root),
            concurrency_limit=concurrency,
            default_provider_id=default,
            providers=provider_list,
            ai_daily_call_limit=daily_limit,
            ai_fallback_enabled=fallback_enabled,
            ai_usage_summary=await database.ai_usage_summary(),
        )

    async def _patch_settings(payload: SettingsPatchRequest) -> SettingsResponse:
        if payload.concurrency_limit is not None:
            await database.set_setting("concurrency_limit", str(payload.concurrency_limit))
            jobs.set_concurrency(payload.concurrency_limit)
        if payload.default_provider_id is not None:
            provider = await database.get_provider(payload.default_provider_id)
            if provider is None:
                raise HTTPException(status_code=404, detail="Provider not found")
            await database.save_provider(provider.model_copy(update={"is_default": True}))
        if payload.ai_daily_call_limit is not None:
            await database.set_setting("ai_daily_call_limit", str(payload.ai_daily_call_limit))
        if payload.ai_fallback_enabled is not None:
            await database.set_setting(
                "ai_fallback_enabled", str(payload.ai_fallback_enabled).lower()
            )
        return await _settings()

    async def _configure_provider(
        provider_id: str, payload: ProviderWriteRequest
    ) -> ProviderResponse:
        try:
            return await providers.configure(provider_id, payload)
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error

    async def _validate_provider(provider_id: str) -> ProviderResponse:
        provider = await providers.validate(provider_id)
        if provider is None:
            raise HTTPException(status_code=404, detail="Provider not found")
        return provider

    async def _delete_provider(provider_id: str) -> Response:
        provider = await providers.delete_credential(provider_id)
        if provider is None:
            raise HTTPException(status_code=404, detail="Provider not found")
        return Response(status_code=204)

    application.add_api_route(
        "/api/settings",
        _settings,
        methods=["GET"],
        response_model_exclude_none=True,
    )
    application.add_api_route(
        "/api/settings",
        _patch_settings,
        methods=["PATCH"],
        response_model_exclude_none=True,
    )
    application.add_api_route(
        "/api/providers/{provider_id}",
        _configure_provider,
        methods=["PUT"],
        response_model_exclude_none=True,
    )
    application.add_api_route(
        "/api/providers/{provider_id}/validate",
        _validate_provider,
        methods=["POST"],
        response_model_exclude_none=True,
    )
    application.add_api_route(
        "/api/providers/{provider_id}/credential", _delete_provider, methods=["DELETE"]
    )


def register_ai_routes(application: FastAPI, database: Database, root: Path) -> None:
    """Register credential-free AI context preview and accounting contracts."""

    async def _preview(payload: AIContextPreviewRequest) -> AIContextPreviewResponse:
        if payload.action_id not in AI_ENRICHABLE_ACTIONS:
            raise HTTPException(status_code=422, detail="Action does not support AI enhancement")
        evidence = await run_sync(
            collect_action_evidence, root, payload.input, payload.action_id
        )
        outcome = await run_sync(
            execute_action,
            ActionRequest(
                action_id=payload.action_id,
                workspace_root=root,
                input_data=payload.input,
                evidence=evidence,
            ),
        )
        summary = outcome.summary if isinstance(outcome, HandlerSucceeded) else None
        bundle = await run_sync(build_ai_context, payload.action_id, evidence, summary)
        providers = await database.list_providers()
        requested = payload.input.get("providerId")
        provider = next(
            (
                item
                for item in providers
                if isinstance(requested, str) and item.id == requested
            ),
            next((item for item in providers if item.is_default), None),
        )
        model_override = payload.input.get("model")
        return AIContextPreviewResponse(
            action_id=payload.action_id,
            context_digest=bundle.digest,
            files=list(bundle.files),
            categories=list(bundle.categories),
            byte_count=bundle.byte_count,
            character_count=bundle.character_count,
            estimated_input_tokens=bundle.estimated_input_tokens,
            redaction_count=bundle.redaction_count,
            truncated=bundle.truncated,
            provider_id=provider.id if provider is not None else None,
            provider_kind=provider.kind if provider is not None else None,
            model=(
                model_override
                if isinstance(model_override, str) and model_override.strip()
                else (provider.model if provider is not None else None)
            ),
            endpoint_host=(
                urlparse(provider.endpoint).hostname if provider is not None else None
            ),
            privacy_boundary=(
                "Only the listed, bounded, secret-redacted context is eligible for the "
                "configured provider request. Repository text is treated as untrusted data."
            ),
        )

    async def _usage(
        limit: int = 100, cursor: str | None = None
    ) -> AIUsagePageResponse:
        bounded_limit = max(1, min(limit, 100))
        items, has_more = await database.page_ai_usage(
            limit=bounded_limit, after=_decode_job_cursor(cursor)
        )
        next_cursor = (
            _job_cursor(items[-1].started_at, items[-1].id) if has_more and items else None
        )
        return AIUsagePageResponse(items=items, next_cursor=next_cursor)

    application.add_api_route(
        "/api/ai/context-preview",
        _preview,
        methods=["POST"],
        response_model_exclude_none=True,
    )
    application.add_api_route(
        "/api/ai/usage", _usage, methods=["GET"], response_model_exclude_none=True
    )


def register_review_routes(  # noqa: C901, PLR0915
    application: FastAPI,
    database: Database,
    jobs: JobService,
    workspace_root: Path,
    artifact_root: Path,
) -> None:
    """Register persisted review, finding, and artifact contracts."""
    current_workspace_id = inspect_workspace(workspace_root).id

    async def _get_review(review_id: str) -> ReviewSessionResponse:
        workspace = await run_sync(inspect_workspace, workspace_root)
        review = await database.get_review(
            review_id,
            workspace_id=current_workspace_id,
            current_digest=workspace.worktree_digest,
        )
        if review is None:
            raise HTTPException(status_code=404, detail="Review not found")
        return review

    async def _list_reviews(
        workspace_id: str | None = None, action_id: str | None = None
    ) -> list[ReviewSessionResponse]:
        if workspace_id is not None and workspace_id != current_workspace_id:
            raise HTTPException(status_code=404, detail="Workspace not found")
        workspace = await run_sync(inspect_workspace, workspace_root)
        return await database.list_reviews(
            current_workspace_id,
            action_id=action_id,
            current_digest=workspace.worktree_digest,
        )

    async def _latest_review(
        workspace_id: str | None = None, action_id: str = "pr.analyze_local"
    ) -> ReviewSessionResponse:
        if workspace_id is not None and workspace_id != current_workspace_id:
            raise HTTPException(status_code=404, detail="Workspace not found")
        review = await database.get_latest_review(current_workspace_id, action_id)
        if review is None:
            raise HTTPException(status_code=404, detail="No review found")
        return await _get_review(review.id)

    async def _patch_finding(
        review_id: str, finding_id: str, payload: FindingPatchRequest
    ) -> ReviewFindingResponse:
        _ = await _get_review(review_id)
        finding = await database.update_finding(
            review_id, finding_id, payload.status, payload.reason
        )
        if finding is None:
            raise HTTPException(status_code=404, detail="Finding not found")
        return finding

    async def _patch_draft(
        review_id: str, payload: ReviewDraftPatchRequest
    ) -> ReviewDraftResponse:
        try:
            _ = await _get_review(review_id)
            return await database.save_draft(review_id, payload)
        except LookupError as error:
            raise HTTPException(status_code=404, detail=str(error)) from error
        except ValueError as error:
            raise HTTPException(status_code=409, detail=str(error)) from error

    async def _compare_review(review_id: str) -> ReviewComparisonResponse:
        _ = await _get_review(review_id)
        comparison = await database.compare_review(review_id)
        if comparison is None:
            raise HTTPException(status_code=404, detail="Review not found")
        return comparison

    async def _create_review_file(review_id: str, payload: ReviewFileRequest) -> ArtifactResponse:
        review = await _get_review(review_id)
        markdown = (
            render_review_markdown(review)
            if payload.variant == "human"
            else render_evidence_markdown(review)
        )
        variant_prefix = "evidence-" if payload.variant == "evidence" else ""
        artifact = write_artifact(
            artifact_root,
            job_id=review.job_id,
            review_id=review.id,
            name=f"review-studio-{variant_prefix}review-{review.head_revision[:7]}.md",
            media_type="text/markdown",
            content=markdown,
        )
        await database.save_artifact(artifact)
        workspace_path: str | None = None
        if payload.save_to_workspace:
            workspace_copy = await run_sync(save_workspace_copy, workspace_root, review, markdown)
            workspace_path = str(workspace_copy.relative_to(workspace_root))
        _ = await jobs.record_completed_write(
            "pr.create_review_file",
            {
                "reviewId": review.id,
                "saveToWorkspace": payload.save_to_workspace,
                "variant": payload.variant,
            },
            {
                "artifactId": artifact.id,
                "artifactSha256": artifact.sha256,
                "workspacePath": workspace_path,
            },
        )
        return artifact

    async def _download_artifact(artifact_id: str) -> FileResponse:
        artifact = await database.get_artifact(artifact_id, current_workspace_id)
        if artifact is None:
            raise HTTPException(status_code=404, detail="Artifact not found")
        path = Path(artifact.storage_path).resolve()  # noqa: ASYNC240
        try:
            _ = path.relative_to(artifact_root.resolve())  # noqa: ASYNC240
        except ValueError as error:
            raise HTTPException(
                status_code=409, detail="Artifact path is outside storage"
            ) from error
        if not path.is_file():
            raise HTTPException(status_code=410, detail="Artifact file is no longer available")
        return FileResponse(path, media_type=artifact.media_type, filename=artifact.name)

    application.add_api_route(
        "/api/reviews", _list_reviews, methods=["GET"], response_model_exclude_none=True
    )
    application.add_api_route(
        "/api/reviews/latest",
        _latest_review,
        methods=["GET"],
        response_model_exclude_none=True,
    )
    application.add_api_route("/api/reviews/{review_id}", _get_review, methods=["GET"])
    application.add_api_route(
        "/api/reviews/{review_id}/draft",
        _patch_draft,
        methods=["PATCH"],
        response_model_exclude_none=True,
    )
    application.add_api_route(
        "/api/reviews/{review_id}/compare",
        _compare_review,
        methods=["GET"],
        response_model_exclude_none=True,
    )
    application.add_api_route(
        "/api/reviews/{review_id}/findings/{finding_id}", _patch_finding, methods=["PATCH"]
    )
    application.add_api_route(
        "/api/reviews/{review_id}/review-file", _create_review_file, methods=["POST"]
    )
    application.add_api_route(
        "/api/artifacts/{artifact_id}/download", _download_artifact, methods=["GET"]
    )


def create_app(
    workspace_root: Path | None = None,
    database_path: Path | None = None,
    static_directory: Path | None = None,
    artifact_directory: Path | None = None,
    credential_store: CredentialStore | None = None,
) -> FastAPI:
    """Create the local Review Studio API."""
    root = (workspace_root or Path.cwd()).resolve(strict=True)
    storage_root = user_data_path("review-studio")
    data_path = database_path or storage_root / "review-studio.sqlite3"
    data_path.parent.mkdir(parents=True, exist_ok=True)
    artifact_root = (artifact_directory or storage_root / "artifacts").resolve()
    artifact_root.mkdir(parents=True, exist_ok=True)
    database = Database(data_path)
    providers = ProviderService(database, credential_store or KeyringCredentialStore())
    jobs = JobService(database, root, artifact_root, providers)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
        await database.initialize()
        jobs.set_concurrency(int(await database.get_setting("concurrency_limit", "2")))
        await jobs.initialize()
        yield
        await jobs.shutdown()
        await database.dispose()

    application = FastAPI(title="Review Studio", lifespan=lifespan)

    async def database_error_handler(_: Request, error: Exception) -> JSONResponse:
        """Turn local SQLite contention into an actionable API response."""
        if "database is locked" in str(error).lower():
            return JSONResponse(
                status_code=503,
                content={
                    "detail": (
                        "The local Review Studio database is busy. Close other Review Studio "
                        "processes, then retry the action."
                    )
                },
            )
        return JSONResponse(
            status_code=500,
            content={"detail": "The local Review Studio database operation failed."},
        )

    application.add_exception_handler(OperationalError, database_error_handler)
    application.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
    )

    async def protect_mutations(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            origin = request.headers.get("origin")
            if origin is not None:
                parsed = origin.removeprefix("http://").removeprefix("https://")
                if parsed.split(":", maxsplit=1)[0] not in {"127.0.0.1", "localhost", "testserver"}:
                    return Response("Untrusted mutation origin", status_code=403)
        response = await call_next(request)
        if not request.url.path.startswith("/api/"):
            response.headers["X-Robots-Tag"] = "noindex, nofollow, noarchive, nosnippet"
        return response

    _ = application.middleware("http")(protect_mutations)

    register_workspace_routes(application, root, jobs)
    register_job_routes(application, database, jobs, root)
    register_settings_routes(application, database, providers, jobs, storage_root)
    register_ai_routes(application, database, root)
    register_review_routes(application, database, jobs, root, artifact_root)

    package_root = Path(__file__).resolve().parent
    dashboard_candidates = (
        static_directory,
        package_root / "static",
        package_root.parent / "build" / "dashboard",
    )
    dashboard_directory = next(
        (
            candidate
            for candidate in dashboard_candidates
            if candidate is not None and candidate.is_dir()
        ),
        package_root / "static",
    )
    if dashboard_directory.is_dir():
        application.mount(
            "/",
            DashboardStaticFiles(directory=dashboard_directory, html=True),
            name="dashboard",
        )

    return application
