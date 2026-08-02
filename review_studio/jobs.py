"""Persisted bounded background job execution."""

import asyncio
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import partial
from pathlib import Path
from time import perf_counter
from typing import Literal, final, override
from urllib.parse import urlparse
from uuid import uuid4

from anyio.to_thread import run_sync

from review_studio.ai_context import build_ai_context, collect_action_evidence
from review_studio.database import Database
from review_studio.handlers.dispatch import execute_action
from review_studio.handlers.models import (
    ActionRequest,
    HandlerBlocked,
    HandlerFailed,
    HandlerSucceeded,
)
from review_studio.providers import ProviderService, review_context
from review_studio.registry import ACTION_SEEDS, action_status
from review_studio.repository import inspect_git, inspect_workspace
from review_studio.schemas import (
    AIUsageResponse,
    ArtifactResponse,
    JobEventResponse,
    JobResponse,
    JsonValue,
    RepositoryState,
    ReviewFindingResponse,
    ReviewSessionResponse,
)

TERMINAL_STATUSES = frozenset({"succeeded", "failed", "cancelled", "blocked"})
AI_ENRICHABLE_ACTIONS = frozenset(
    {
        "pr.analyze_local",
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


@dataclass(frozen=True, slots=True)
class ActionNotFoundError(Exception):
    """Raised when a caller supplies an unknown stable action ID."""

    action_id: str

    @override
    def __str__(self) -> str:
        return f"action {self.action_id} is not registered"


class JobMissingError(LookupError):
    """Raised when a waited job no longer exists."""


@dataclass(frozen=True, slots=True)
class Transition:
    """One persisted job state transition."""

    message: str
    level: Literal["info", "warning", "error"] = "info"
    event_type: Literal["progress", "warning", "finding", "artifact", "status"] = "status"
    data: dict[str, JsonValue] | None = None


@final
class JobService:
    """Schedule and execute bounded Review Studio actions."""

    def __init__(
        self,
        database: Database,
        workspace_root: Path,
        artifact_root: Path,
        providers: ProviderService,
        *,
        concurrency: int = 2,
    ) -> None:
        """Initialize one bounded local job scheduler."""
        self._database = database
        self._workspace_root = workspace_root
        self._artifact_root = artifact_root
        self._providers = providers
        self._semaphore = asyncio.Semaphore(concurrency)
        self._tasks: dict[str, asyncio.Task[None]] = {}
        self._done: dict[str, asyncio.Event] = {}

    async def initialize(self) -> None:
        """Recover honest terminal state after an application restart."""
        await self._database.mark_interrupted_jobs()

    def set_concurrency(self, concurrency: int) -> None:
        """Apply a bounded concurrency limit to subsequently scheduled work."""
        self._semaphore = asyncio.Semaphore(concurrency)

    async def shutdown(self) -> None:
        """Stop accepting background work and cancel active job tasks."""
        tasks = tuple(self._tasks.values())
        for task in tasks:
            _ = task.cancel()
        if tasks:
            _ = await asyncio.gather(*tasks, return_exceptions=True)

    async def create(
        self,
        action_id: str,
        input_data: dict[str, JsonValue],
        *,
        predecessor_id: str | None = None,
    ) -> JobResponse:
        """Persist and schedule a queued job without blocking the HTTP request."""
        if action_id not in {seed.id for seed in ACTION_SEEDS}:
            raise ActionNotFoundError(action_id)
        workspace = await run_sync(inspect_workspace, self._workspace_root)
        job = JobResponse(
            id=f"job-{uuid4().hex}",
            workspace_id=workspace.id,
            action_id=action_id,
            status="queued",
            progress=0,
            phase="Queued",
            input=input_data,
            repository_state=RepositoryState(
                branch=workspace.branch,
                revision=workspace.revision,
                dirty=workspace.dirty,
                worktree_digest=workspace.worktree_digest,
            ),
            handler_version="0.2.0-live",
            queued_at=datetime.now(UTC).isoformat(),
            predecessor_id=predecessor_id,
        )
        await self._database.save_job(job)
        await self._record(job, Transition("Job queued"))
        self._done[job.id] = asyncio.Event()
        task = asyncio.create_task(self._run(job), name=f"review-studio:{job.id}")
        self._tasks[job.id] = task
        task.add_done_callback(lambda _: self._tasks.pop(job.id, None))
        return job

    async def wait(self, job_id: str, max_wait_seconds: float = 60) -> JobResponse:
        """Wait for a scheduled job when a synchronous API contract requires it."""
        event = self._done.get(job_id)
        if event is not None:
            _ = await asyncio.wait_for(event.wait(), timeout=max_wait_seconds)
        job = await self._database.get_job(job_id)
        if job is None:
            raise JobMissingError
        return job

    async def cancel(self, job_id: str) -> JobResponse | None:
        """Cancel queued or running work and persist the terminal state."""
        job = await self._database.get_job(job_id)
        if job is None or job.status in TERMINAL_STATUSES:
            return job
        task = self._tasks.get(job_id)
        if task is not None:
            _ = task.cancel()
        cancelled = job.model_copy(
            update={
                "status": "cancelled",
                "progress": 100,
                "phase": "Cancelled",
                "finished_at": datetime.now(UTC).isoformat(),
                "error_code": "CANCELLED_BY_USER",
                "error_message": "The user cancelled this local job.",
            }
        )
        await self._database.save_job(cancelled)
        await self._record(cancelled, Transition("Job cancelled", "warning"))
        _ = self._done.setdefault(job_id, asyncio.Event()).set()
        return cancelled

    async def retry(self, job_id: str) -> JobResponse | None:
        """Create a new auditable job from one terminal predecessor."""
        job = await self._database.get_job(job_id)
        if job is None or job.status not in TERMINAL_STATUSES:
            return None
        return await self.create(job.action_id, job.input, predecessor_id=job.id)

    async def record_completed_write(
        self,
        action_id: str,
        input_data: dict[str, JsonValue],
        summary: dict[str, JsonValue],
    ) -> JobResponse:
        """Persist an audited terminal job for an explicit synchronous local write."""
        workspace = await run_sync(inspect_workspace, self._workspace_root)
        now = datetime.now(UTC).isoformat()
        job = JobResponse(
            id=f"job-{uuid4().hex}",
            workspace_id=workspace.id,
            action_id=action_id,
            status="succeeded",
            progress=100,
            phase="Completed",
            input=input_data,
            repository_state=RepositoryState(
                branch=workspace.branch,
                revision=workspace.revision,
                dirty=workspace.dirty,
                worktree_digest=workspace.worktree_digest,
            ),
            handler_version="0.2.0-live",
            queued_at=now,
            started_at=now,
            finished_at=now,
            exit_code=0,
            summary=summary,
        )
        await self._database.save_job(job)
        await self._record(job, Transition("Explicit local review-file write recorded"))
        return job

    async def _run(self, queued: JobResponse) -> None:
        try:
            async with self._semaphore:
                if action_status(queued.action_id) != "ready":
                    _ = await self._block(queued, "UNAVAILABLE", "The action is not configured.")
                    return
                _ = await self._execute_ready(queued)
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001 - terminalize unexpected handler/provider failures safely.
            _ = await self._fail_unexpected(queued)
        finally:
            _ = self._done.setdefault(queued.id, asyncio.Event()).set()

    async def _execute_ready(self, queued: JobResponse) -> JobResponse:
        started = queued.model_copy(
            update={
                "status": "running",
                "progress": 20,
                "phase": "Inspecting local workspace",
                "started_at": datetime.now(UTC).isoformat(),
            }
        )
        await self._database.save_job(started)
        await self._record(started, Transition("Local handler started", event_type="progress"))
        if queued.action_id in {"workspace.inspect", "workspace.git_status"}:
            return await self._complete_workspace(started)

        outcome = await run_sync(
            execute_action,
            ActionRequest(
                action_id=queued.action_id,
                workspace_root=self._workspace_root,
                input_data=queued.input,
                artifact_root=self._artifact_root,
                provider=None,
                job_id=queued.id,
            ),
            abandon_on_cancel=True,
        )
        match outcome:
            case HandlerSucceeded() as succeeded:
                if (
                    queued.action_id in AI_ENRICHABLE_ACTIONS
                    and queued.input.get("aiEnabled") is True
                ):
                    succeeded = await self._enrich_success(queued, succeeded)
                return await self._complete_success(started, succeeded)
            case HandlerBlocked() as blocked:
                return await self._block_started(started, blocked)
            case HandlerFailed() as failed:
                return await self._complete_failure(started, failed)

    async def _enrich_success(
        self, queued: JobResponse, succeeded: HandlerSucceeded
    ) -> HandlerSucceeded:
        """Add one pack-specific AI pass with budget, fallback, and accounting controls."""
        evidence = await run_sync(collect_action_evidence, self._workspace_root, queued.input)
        bundle = await run_sync(
            build_ai_context, queued.action_id, evidence, succeeded.summary
        )
        expected_digest = queued.input.get("aiContextDigest")
        if not isinstance(expected_digest, str) or not expected_digest:
            return self._ai_unavailable(
                succeeded,
                "AI context was not previewed; deterministic result retained.",
                "AI_CONTEXT_PREVIEW_REQUIRED",
            )
        if expected_digest != bundle.digest:
            return self._ai_unavailable(
                succeeded,
                "AI context changed after preview; deterministic result retained. Preview again.",
                "AI_CONTEXT_STALE",
            )

        daily_limit = int(await self._database.get_setting("ai_daily_call_limit", "25"))
        start_of_day = datetime.now(UTC).replace(
            hour=0, minute=0, second=0, microsecond=0
        ).isoformat()
        calls_today = await self._database.count_ai_calls_since(start_of_day)
        if calls_today >= daily_limit:
            return self._ai_unavailable(
                succeeded,
                f"Daily AI request limit ({daily_limit}) reached; deterministic result retained.",
                "AI_DAILY_BUDGET_REACHED",
            )

        provider_id = queued.input.get("providerId")
        model = queued.input.get("model")
        fallback_enabled = (
            await self._database.get_setting("ai_fallback_enabled", "true")
        ).lower() == "true"
        runtimes = await self._providers.runtimes(
            provider_id if isinstance(provider_id, str) else None,
            model if isinstance(model, str) and model.strip() else None,
            include_fallback=fallback_enabled,
        )
        remaining_attempts = max(0, daily_limit - calls_today)
        runtimes = runtimes[:remaining_attempts]
        if not runtimes:
            budget_message = (
                "No provider attempt remains within today's AI budget; deterministic "
                "result retained."
            )
            return self._ai_unavailable(
                succeeded,
                budget_message
                if remaining_attempts == 0
                else "No connected AI provider is available; deterministic result retained.",
                (
                    "AI_DAILY_BUDGET_REACHED"
                    if remaining_attempts == 0
                    else "AI_PROVIDER_UNAVAILABLE"
                ),
            )

        errors: list[Exception] = []
        for attempt, runtime in enumerate(runtimes):
            started_at = datetime.now(UTC)
            timer = perf_counter()
            try:
                provider_review = partial(
                    review_context,
                    runtime,
                    bundle.content,
                    bundle.allowed_paths,
                    bundle.changed_lines,
                    focus=queued.action_id,
                )
                result = await run_sync(provider_review)
            except Exception as error:  # noqa: BLE001 - fallback must normalize provider failures.
                errors.append(error)
                finished_at = datetime.now(UTC)
                await self._database.save_ai_usage(
                    AIUsageResponse(
                        id=f"ai-usage-{uuid4().hex}",
                        job_id=queued.id,
                        action_id=queued.action_id,
                        provider_id=runtime.id,
                        provider_kind=runtime.kind,
                        model=runtime.model,
                        endpoint_host=urlparse(runtime.endpoint).hostname or "unknown",
                        started_at=started_at.isoformat(),
                        finished_at=finished_at.isoformat(),
                        status="failed",
                        latency_ms=round((perf_counter() - timer) * 1000),
                        context_digest=bundle.digest,
                        context_files=len(bundle.files),
                        context_bytes=bundle.byte_count,
                        estimated_input_tokens=bundle.estimated_input_tokens,
                        estimated_output_tokens=0,
                        fallback_attempt=attempt,
                        error_code=type(error).__name__[:64],
                    )
                )
                await self._providers.record_runtime_result(runtime, error)
                continue

            finished_at = datetime.now(UTC)
            await self._database.save_ai_usage(
                AIUsageResponse(
                    id=f"ai-usage-{uuid4().hex}",
                    job_id=queued.id,
                    action_id=queued.action_id,
                    provider_id=runtime.id,
                    provider_kind=runtime.kind,
                    model=runtime.model,
                    endpoint_host=urlparse(runtime.endpoint).hostname or "unknown",
                    started_at=started_at.isoformat(),
                    finished_at=finished_at.isoformat(),
                    status="cache_hit" if result.cache_hit else "succeeded",
                    latency_ms=round((perf_counter() - timer) * 1000),
                    context_digest=bundle.digest,
                    context_files=len(bundle.files),
                    context_bytes=bundle.byte_count,
                    estimated_input_tokens=result.input_tokens,
                    estimated_output_tokens=result.output_tokens,
                    fallback_attempt=attempt,
                )
            )
            if not result.cache_hit:
                await self._providers.record_runtime_result(runtime, None)
            summary = succeeded.summary.model_copy(
                update={
                    "findings": [*succeeded.summary.findings, *result.findings],
                    "outputs": [
                        *succeeded.summary.outputs,
                        (
                            f"AI enhancement added {len(result.findings)} validated-schema "
                            f"findings from {len(bundle.files)} pack-specific files."
                        ),
                        (
                            f"Remote context: {bundle.byte_count} bytes, digest "
                            f"{bundle.digest[:12]}, provider attempt {attempt + 1}."
                        ),
                    ],
                    "metrics": {
                        **succeeded.summary.metrics,
                        "aiFindings": len(result.findings),
                        "aiEnhancementFailed": False,
                        "aiContextFiles": len(bundle.files),
                        "aiContextBytes": bundle.byte_count,
                        "aiEstimatedInputTokens": result.input_tokens,
                        "aiEstimatedOutputTokens": result.output_tokens,
                        "aiContextRedactions": bundle.redaction_count,
                        "aiContextTruncated": bundle.truncated,
                        "aiFallbackAttempt": attempt,
                        "aiCacheHit": result.cache_hit,
                    },
                    "provenance": succeeded.summary.provenance.model_copy(
                        update={
                            "network_used": not result.cache_hit,
                            "ai_provider": runtime.kind,
                            "ai_model": runtime.model,
                        }
                    ),
                }
            )
            return HandlerSucceeded(summary=summary, messages=succeeded.messages)

        return self._ai_unavailable(
            succeeded,
            (
                f"All {len(errors)} connected AI provider attempts failed; "
                "deterministic result retained."
            ),
            "AI_PROVIDER_CHAIN_FAILED",
        )

    @staticmethod
    def _ai_unavailable(
        succeeded: HandlerSucceeded, message: str, code: str
    ) -> HandlerSucceeded:
        """Preserve deterministic success while surfacing an honest AI gap."""
        summary = succeeded.summary.model_copy(
            update={
                "completeness": "partial",
                "outputs": [*succeeded.summary.outputs, message],
                "metrics": {
                    **succeeded.summary.metrics,
                    "aiEnhancementFailed": True,
                    "aiFailureCode": code,
                },
            }
        )
        return HandlerSucceeded(summary=summary, messages=succeeded.messages)

    async def _fail_unexpected(self, queued: JobResponse) -> JobResponse:
        """Persist an opaque terminal failure for any unhandled job exception."""
        failed = queued.model_copy(
            update={
                "status": "failed",
                "progress": 100,
                "phase": "Failed",
                "finished_at": datetime.now(UTC).isoformat(),
                "error_code": "UNEXPECTED_HANDLER_FAILURE",
                "error_message": "The local handler failed unexpectedly; retry explicitly.",
            }
        )
        await self._database.save_job(failed)
        await self._record(failed, Transition("Unexpected local failure", "error"))
        return failed

    async def _complete_success(
        self, started: JobResponse, succeeded: HandlerSucceeded
    ) -> JobResponse:
        summary = succeeded.summary
        review_id: str | None = None
        if started.action_id in {"pr.analyze_local", "review.run_full"}:
            review_id = f"review-{uuid4().hex}"
            summary = summary.model_copy(update={"review_session_id": review_id})
            base_revision = summary.metrics.get("comparisonRevision")
            review = ReviewSessionResponse(
                id=review_id,
                job_id=started.id,
                workspace_id=started.workspace_id,
                action_id=started.action_id,
                base_revision=(
                    base_revision
                    if isinstance(base_revision, str)
                    else started.repository_state.revision
                ),
                head_revision=started.repository_state.revision,
                worktree_digest=started.repository_state.worktree_digest,
                stale=False,
                created_at=datetime.now(UTC).isoformat(),
                summary=summary.model_dump(mode="json", by_alias=True),
                findings=[
                    ReviewFindingResponse(
                        id=finding.id,
                        review_id=review_id,
                        payload=finding.model_dump(mode="json", by_alias=True),
                        status="open",
                    )
                    for finding in summary.findings
                ],
            )
            await self._database.save_review(review)

        for artifact in summary.artifacts:
            await self._database.save_artifact(
                ArtifactResponse(
                    id=artifact.id,
                    job_id=started.id,
                    review_id=review_id,
                    name=artifact.name,
                    media_type=artifact.media_type,
                    size_bytes=artifact.size_bytes,
                    sha256=artifact.sha256,
                    storage_path=artifact.storage_path,
                    created_at=datetime.now(UTC).isoformat(),
                )
            )
            await self._record(
                started,
                Transition(
                    f"Artifact created: {artifact.name}",
                    event_type="artifact",
                    data={"artifactId": artifact.id, "name": artifact.name},
                ),
            )
        for finding in summary.findings:
            await self._record(
                started,
                Transition(
                    finding.title,
                    event_type="finding",
                    data={"findingId": finding.id, "severity": finding.severity},
                ),
            )
        completed = started.model_copy(
            update={
                "status": "succeeded",
                "progress": 100,
                "phase": "Completed",
                "finished_at": datetime.now(UTC).isoformat(),
                "exit_code": succeeded.exit_code,
                "summary": summary.model_dump(mode="json", by_alias=True),
            }
        )
        await self._database.save_job(completed)
        await self._record(completed, Transition(succeeded.messages[-1]))
        return completed

    async def _complete_workspace(self, started: JobResponse) -> JobResponse:
        workspace = await run_sync(inspect_workspace, self._workspace_root)
        snapshot = await run_sync(inspect_git, self._workspace_root)
        summary: dict[str, JsonValue] = {
            "repositoryName": workspace.repository_name,
            "branch": workspace.branch,
            "revision": workspace.revision,
            "dirty": workspace.dirty,
            "worktreeDigest": workspace.worktree_digest,
            "manifests": list(workspace.manifests),
            "changedFiles": list(snapshot.changed_files),
        }
        completed = started.model_copy(
            update={
                "status": "succeeded",
                "progress": 100,
                "phase": "Completed",
                "finished_at": datetime.now(UTC).isoformat(),
                "exit_code": 0,
                "summary": summary,
            }
        )
        await self._database.save_job(completed)
        await self._record(completed, Transition("Workspace evidence refreshed"))
        return completed

    async def _complete_failure(self, started: JobResponse, failed: HandlerFailed) -> JobResponse:
        result = started.model_copy(
            update={
                "status": "failed",
                "progress": 100,
                "phase": "Failed",
                "finished_at": datetime.now(UTC).isoformat(),
                "exit_code": failed.exit_code,
                "error_code": failed.code,
                "error_message": failed.message,
                "summary": (
                    failed.summary.model_dump(mode="json", by_alias=True)
                    if failed.summary is not None
                    else None
                ),
            }
        )
        await self._database.save_job(result)
        await self._record(result, Transition(failed.messages[-1], "warning"))
        return result

    async def _block_started(self, started: JobResponse, outcome: HandlerBlocked) -> JobResponse:
        return await self._block(started, outcome.code, outcome.message, outcome.messages[-1])

    async def _block(
        self, job: JobResponse, code: str, message: str, event_message: str | None = None
    ) -> JobResponse:
        blocked = job.model_copy(
            update={
                "status": "blocked",
                "progress": 100,
                "phase": "Blocked",
                "finished_at": datetime.now(UTC).isoformat(),
                "error_code": code,
                "error_message": message,
            }
        )
        await self._database.save_job(blocked)
        await self._record(blocked, Transition(event_message or message, "warning"))
        return blocked

    async def _record(self, job: JobResponse, transition: Transition) -> None:
        sequence = await self._database.next_event_sequence(job.id)
        await self._database.add_event(
            JobEventResponse(
                job_id=job.id,
                sequence=sequence,
                timestamp=datetime.now(UTC).isoformat(),
                type=transition.event_type,
                level=transition.level,
                progress=job.progress,
                message=transition.message,
                data=transition.data or {"status": job.status, "phase": job.phase},
            )
        )
