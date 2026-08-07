"""Persisted bounded background job execution."""

import asyncio
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import partial
from hashlib import sha256
from pathlib import Path
from time import perf_counter
from typing import Final, Literal, cast, final, override
from urllib.parse import urlparse
from uuid import uuid4

from anyio.to_thread import run_sync

from review_studio.action_preview import COMMAND_ACTIONS, build_action_preview
from review_studio.ai_context import build_ai_context, collect_action_evidence
from review_studio.artifacts import render_action_markdown, render_review_markdown, write_artifact
from review_studio.config import load_review_config
from review_studio.database import Database
from review_studio.handlers.dispatch import execute_action
from review_studio.handlers.models import (
    ActionRequest,
    AnalysisProvenance,
    AnalysisSummary,
    ArtifactEvidence,
    HandlerBlocked,
    HandlerFailed,
    HandlerSucceeded,
)
from review_studio.providers import ProviderService, review_context
from review_studio.registry import ACTION_SEEDS
from review_studio.repository import inspect_git, inspect_workspace
from review_studio.schemas import (
    AIUsageResponse,
    ArtifactResponse,
    ComparisonMode,
    JobEventResponse,
    JobResponse,
    JsonScalar,
    JsonValue,
    RepositoryState,
    ReviewContextResponse,
    ReviewFindingResponse,
    ReviewLensResponse,
    ReviewSessionResponse,
)

TERMINAL_STATUSES = frozenset({"succeeded", "failed", "cancelled", "blocked"})
AI_ENRICHABLE_ACTIONS = frozenset(
    {
        "pr.analyze_local",
        "pr.analyze_github",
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


def _finding_thread_key(finding: object) -> str:
    """Build a revision-stable key for local finding triage."""
    path = str(getattr(finding, "path", None) or "")
    rule = str(getattr(finding, "rule_id", None) or getattr(finding, "category", ""))
    title = " ".join(str(getattr(finding, "title", "")).lower().split())
    digest = sha256(f"{path}\0{rule}\0{title}".encode()).hexdigest()
    return f"thread-{digest[:20]}"


def _metric_int(metrics: Mapping[str, JsonScalar], key: str) -> int:
    value = metrics.get(key)
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def _metric_str(metrics: Mapping[str, JsonScalar], key: str) -> str | None:
    value = metrics.get(key)
    return value if isinstance(value, str) else None


ACTION_TITLES: Final[dict[str, str]] = {seed.id: seed.title for seed in ACTION_SEEDS}


def _review_context(started: JobResponse, summary: AnalysisSummary) -> ReviewContextResponse:
    """Build the orientation contract from handler-owned revision metrics."""
    metrics = summary.metrics
    github = started.action_id == "pr.analyze_github"
    comparison_mode: ComparisonMode = "github_pr" if github else "base_branch"
    metric_mode = _metric_str(metrics, "comparisonMode")
    if not github and metric_mode in {"base_branch", "staged", "unstaged", "commit_range"}:
        comparison_mode = cast("ComparisonMode", metric_mode)
    return ReviewContextResponse(
        source="github" if github else "local",
        comparison_mode=comparison_mode,
        title=_metric_str(metrics, "title"),
        pr_number=_metric_int(metrics, "prNumber") or None,
        url=_metric_str(metrics, "url"),
        state=_metric_str(metrics, "state"),
        base_ref=_metric_str(metrics, "baseRef"),
        head_ref=_metric_str(metrics, "headRef"),
        base_revision=(
            _metric_str(metrics, "comparisonRevision")
            or _metric_str(metrics, "baseRevision")
            or started.repository_state.revision
        ),
        head_revision=(_metric_str(metrics, "headRevision") or started.repository_state.revision),
        additions=_metric_int(metrics, "remotePatchAdditions" if github else "additions"),
        deletions=_metric_int(metrics, "remotePatchDeletions" if github else "deletions"),
        changed_file_count=_metric_int(metrics, "remotePatchFiles" if github else "changedFiles"),
        truncated=summary.diff_truncated,
    )


def _review_lenses(summary: AnalysisSummary) -> list[ReviewLensResponse]:
    """Expose existing visual evidence through the shared lens contract."""
    lenses: list[ReviewLensResponse] = []
    for visualization in summary.visualizations:
        kind = visualization.kind
        lenses.append(
            ReviewLensResponse(
                id=visualization.id,
                kind=kind,
                title=visualization.title,
                state="ready",
                description=visualization.description,
                data=visualization.model_dump(mode="json", by_alias=True),
                provenance_sources=["bounded repository evidence"],
                truncated=visualization.truncated,
            )
        )
    severity_weights = {"critical": 10, "high": 7, "medium": 4, "low": 2, "info": 1}
    severity_weights_json: dict[str, JsonValue] = dict(severity_weights)
    risk_files: list[JsonValue] = []
    for changed_file in summary.files:
        file_findings = [
            finding for finding in summary.findings if finding.path == changed_file.path
        ]
        score = sum(severity_weights.get(finding.severity, 0) for finding in file_findings)
        risk_files.append(
            {
                "path": changed_file.path,
                "status": changed_file.status,
                "additions": changed_file.additions,
                "deletions": changed_file.deletions,
                "findingCount": len(file_findings),
                "riskScore": score,
                "findingIds": [finding.id for finding in file_findings],
            }
        )
    finding_counts_by_severity: dict[str, JsonValue] = {
        severity: sum(1 for finding in summary.findings if finding.severity == severity)
        for severity in severity_weights
    }
    finding_counts_by_category: dict[str, JsonValue] = {
        category: sum(1 for finding in summary.findings if finding.category == category)
        for category in sorted({finding.category for finding in summary.findings})
    }
    dependency_graph = summary.dependency_graph
    if dependency_graph is not None:
        dependency_state = (
            "partial"
            if dependency_graph.truncated
            or dependency_graph.unresolved_specifiers
            or dependency_graph.unsupported_files
            else "ready"
        )
        dependency_reason = None
        if dependency_state == "partial":
            dependency_reason = (
                "Some imports could not be resolved or the bounded source scan was truncated."
            )
        dependency_lens = ReviewLensResponse(
            id="dependency-map",
            kind="dependency_graph",
            title="Dependency map",
            state=dependency_state,
            description=(
                "Internal Python and JavaScript/TypeScript imports resolved from repository "
                "source text; external packages are intentionally omitted."
            ),
            data=dependency_graph.model_dump(mode="json", by_alias=True),
            provenance_sources=["bounded repository source evidence", "static import resolution"],
            truncated=dependency_graph.truncated,
            reason=dependency_reason,
        )
    else:
        dependency_lens = ReviewLensResponse(
            id="dependency-map",
            kind="dependency_graph",
            title="Dependency map",
            state="unavailable",
            description=(
                "Dependency edges are not inferred from file proximity; a typed import graph "
                "for the remote source revision is required before this lens can render."
            ),
            reason="REMOTE_SOURCE_SNAPSHOT_REQUIRED",
        )
    coverage_overlay = summary.coverage_overlay
    if coverage_overlay is not None:
        coverage_state = "partial" if coverage_overlay.truncated else "ready"
        coverage_reason = None
        if coverage_overlay.changed_lines == 0:
            coverage_state = "partial"
            coverage_reason = (
                "No changed-line entries were present in the captured coverage report."
            )
        coverage_lens = ReviewLensResponse(
            id="coverage-overlay",
            kind="coverage_overlay",
            title="Coverage overlay",
            state=coverage_state,
            description=(
                "Per-line executable coverage from a report captured with the same repository "
                "evidence snapshot; changed-line coverage is shown separately."
            ),
            data=coverage_overlay.model_dump(mode="json", by_alias=True),
            provenance_sources=["LCOV/Cobertura report", "parsed diff", "worktree digest"],
            truncated=coverage_overlay.truncated,
            reason=coverage_reason,
        )
    else:
        coverage_lens = ReviewLensResponse(
            id="coverage-overlay",
            kind="coverage_overlay",
            title="Coverage overlay",
            state="unavailable",
            description=(
                "Coverage is not shown as a line overlay until an approved coverage analyzer "
                "returns per-line evidence bound to the captured worktree snapshot."
            ),
            reason="COVERAGE_ANALYSIS_REQUIRED",
        )
    lenses.extend(
        [
            ReviewLensResponse(
                id="risk-heatmap",
                kind="heatmap",
                title="Risk heatmap",
                state="ready",
                description=(
                    "Per-file change volume and normalized finding severity; this is a review "
                    "prioritization signal, not a defect probability."
                ),
                data={
                    "files": risk_files,
                    "severityWeights": severity_weights_json,
                },
                provenance_sources=["parsed diff", "normalized review findings"],
                source_finding_ids=[finding.id for finding in summary.findings],
            ),
            ReviewLensResponse(
                id="finding-landscape",
                kind="table",
                title="Finding landscape",
                state="ready",
                description=(
                    "Finding counts grouped by severity and category from the completed local "
                    "analyzers."
                ),
                data={
                    "total": len(summary.findings),
                    "bySeverity": finding_counts_by_severity,
                    "byCategory": finding_counts_by_category,
                },
                provenance_sources=["normalized review findings"],
                source_finding_ids=[finding.id for finding in summary.findings],
            ),
            coverage_lens,
            dependency_lens,
        ]
    )
    return lenses


def _render_ai_summary_markdown(
    base_markdown: str,
    findings: tuple[object, ...],
    provider_kind: str,
    model: str,
    context_digest: str,
) -> str:
    """Append auditable AI findings to the summary artifact without hiding the base."""
    lines = [
        base_markdown.rstrip(),
        "",
        "## AI-assisted assessment",
        "",
        f"Provider: `{provider_kind}`",
        f"Model: `{model}`",
        f"Context digest: `{context_digest}`",
        "",
        (
            f"The optional AI pass returned {len(findings)} schema-validated finding(s). "
            "Treat these as unverified until deterministic evidence or a human review "
            "confirms them."
        ),
        "",
    ]
    for finding in findings:
        path = getattr(finding, "path", None) or "General review"
        line = getattr(finding, "line", None)
        location = f"{path}:{line}" if line else path
        lines.extend(
            [
                (
                    f"### [{str(getattr(finding, 'severity', 'info')).upper()}] "
                    f"{getattr(finding, 'title', 'Finding')}"
                ),
                "",
                f"- Evidence: `{location}`",
                f"- Confidence: {getattr(finding, 'confidence', 'unknown')}",
                f"- Verification: {getattr(finding, 'verification_state', 'unverified')}",
                f"- Rule: {getattr(finding, 'rule_id', 'ai-structured-review')}",
                "",
                str(getattr(finding, "explanation", "")),
                "",
                (
                    "Recommendation: "
                    f"{getattr(finding, 'recommendation', 'Review the linked evidence.')}"
                ),
                "",
            ]
        )
        validation_hint = getattr(finding, "validation_hint", None)
        if validation_hint:
            lines.extend([f"Validation: {validation_hint}", ""])
    return "\n".join(lines).rstrip() + "\n"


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
        workspace_id = inspect_workspace(self._workspace_root).id
        await self._database.mark_interrupted_jobs(workspace_id)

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
        summary = self._attach_action_markdown(
            job,
            self._terminal_summary(
                job,
                "cancelled",
                "The user cancelled this local job before it completed.",
            ),
        )
        cancelled = job.model_copy(
            update={
                "status": "cancelled",
                "progress": 100,
                "phase": "Cancelled",
                "finished_at": datetime.now(UTC).isoformat(),
                "error_code": "CANCELLED_BY_USER",
                "error_message": "The user cancelled this local job.",
                "summary": summary.model_dump(mode="json", by_alias=True),
            }
        )
        await self._database.save_job(cancelled)
        await self._save_summary_artifacts(cancelled, summary)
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
        report_artifact: ArtifactResponse | None = None,
    ) -> JobResponse:
        """Persist an audited terminal job for an explicit synchronous local write."""
        workspace = await run_sync(inspect_workspace, self._workspace_root)
        now = datetime.now(UTC).isoformat()
        artifact_evidence = (
            ArtifactEvidence(
                id=report_artifact.id,
                name=report_artifact.name,
                media_type=report_artifact.media_type,
                size_bytes=report_artifact.size_bytes,
                sha256=report_artifact.sha256,
                storage_path=report_artifact.storage_path,
                provenance="review-studio/explicit-review-file",
            )
            if report_artifact is not None
            else None
        )
        normalized_summary = AnalysisSummary(
            action_id=action_id,
            overview="Created the requested review Markdown file.",
            completeness="complete",
            metrics={"workspaceCopy": bool(summary.get("workspacePath"))},
            findings=[],
            outputs=(
                [
                    "A workspace copy was saved."
                    if summary.get("workspacePath")
                    else "Review Markdown was created.",
                ]
            ),
            artifacts=[artifact_evidence] if artifact_evidence is not None else [],
            primary_report_artifact_id=report_artifact.id if report_artifact is not None else None,
            provenance=AnalysisProvenance(
                handler=f"review-studio/{action_id}@explicit-write",
                workspace=str(self._workspace_root),
                revision=workspace.revision,
                sources=["explicit local review-file request"],
                worktree_digest=workspace.worktree_digest,
            ),
        )
        summary_payload = normalized_summary.model_dump(mode="json", by_alias=True)
        if report_artifact is not None:
            summary_payload["artifactId"] = report_artifact.id
            summary_payload["artifactSha256"] = report_artifact.sha256
        if summary.get("workspacePath"):
            summary_payload["workspacePath"] = summary["workspacePath"]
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
            summary=summary_payload,
        )
        await self._database.save_job(job)
        await self._record(job, Transition("Explicit local review-file write recorded"))
        return job

    async def _run(self, queued: JobResponse) -> None:
        try:
            async with self._semaphore:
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

        if queued.action_id in COMMAND_ACTIONS:
            try:
                preview = await run_sync(
                    build_action_preview,
                    self._workspace_root,
                    queued.action_id,
                    queued.input,
                )
            except ValueError as error:
                return await self._block_started(
                    started,
                    HandlerBlocked(
                        code="COMMAND_PREVIEW_UNAVAILABLE",
                        message=str(error),
                        messages=("Repository command discovery failed",),
                    ),
                )
            supplied_digest = queued.input.get("confirmationDigest")
            if (
                queued.input.get("confirmed") is not True
                or supplied_digest != preview.confirmation_digest
            ):
                return await self._block_started(
                    started,
                    HandlerBlocked(
                        code=(
                            "STALE_COMMAND_PREVIEW"
                            if supplied_digest
                            else "EXECUTION_CONFIRMATION_REQUIRED"
                        ),
                        message=(
                            "The command preview is stale; rebuild it against the current workspace."  # noqa: E501
                            if supplied_digest
                            else "Confirm the exact command preview before execution."
                        ),
                        messages=("Execution gate checked the command preview",),
                    ),
                )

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

    async def _enrich_success(  # noqa: C901, PLR0911
        self, queued: JobResponse, succeeded: HandlerSucceeded
    ) -> HandlerSucceeded:
        """Add one pack-specific AI pass with budget, fallback, and accounting controls."""
        config = await run_sync(load_review_config, self._workspace_root)
        evidence = await run_sync(
            collect_action_evidence, self._workspace_root, queued.input, queued.action_id
        )
        previous = await self._database.get_latest_review(
            queued.workspace_id, queued.action_id, exclude_job_id=queued.id
        )
        changed_paths = set(evidence.diff.changed_files)
        unchanged_findings = 0
        if previous is not None:
            unchanged_findings = sum(
                1
                for finding in previous.findings
                if isinstance(finding.payload.get("path"), str)
                and finding.payload.get("path") not in changed_paths
            )
            if previous.worktree_digest == queued.repository_state.worktree_digest:
                return self._ai_skipped(
                    succeeded,
                    skipped_findings=len(previous.findings),
                    triage_model=config.triage_model,
                    message="No repository change since the previous review; AI triage skipped.",
                )
        bundle = await run_sync(build_ai_context, queued.action_id, evidence, succeeded.summary)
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
        start_of_day = (
            datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
        )
        calls_today = await self._database.count_ai_calls_since(start_of_day)
        if calls_today >= daily_limit:
            return self._ai_unavailable(
                succeeded,
                f"Daily AI request limit ({daily_limit}) reached; deterministic result retained.",
                "AI_DAILY_BUDGET_REACHED",
            )

        provider_id = queued.input.get("providerId")
        model = queued.input.get("model")
        model_override = model if isinstance(model, str) and model.strip() else config.review_model
        fallback_enabled = (
            await self._database.get_setting("ai_fallback_enabled", "true")
        ).lower() == "true"
        runtimes = await self._providers.runtimes(
            provider_id if isinstance(provider_id, str) else None,
            model_override,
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
                        "triageModel": config.triage_model,
                        "triageUnchangedFindings": unchanged_findings,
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
            if queued.action_id == "pr.generate_summary":
                base_markdown = succeeded.summary.outputs[0] if succeeded.summary.outputs else ""
                ai_markdown = _render_ai_summary_markdown(
                    base_markdown,
                    result.findings,
                    runtime.kind,
                    runtime.model,
                    bundle.digest,
                )
                stored = await run_sync(
                    partial(
                        write_artifact,
                        self._artifact_root,
                        job_id=queued.id,
                        review_id=None,
                        name=f"review-studio-summary-ai-{succeeded.summary.provenance.revision[:7]}.md",
                        media_type="text/markdown",
                        content=ai_markdown,
                    )
                )
                summary = summary.model_copy(
                    update={
                        "artifacts": [
                            *summary.artifacts,
                            ArtifactEvidence(
                                id=stored.id,
                                name=stored.name,
                                media_type=stored.media_type,
                                size_bytes=stored.size_bytes,
                                sha256=stored.sha256,
                                storage_path=stored.storage_path,
                                provenance=f"review-studio/{queued.action_id}@ai",
                            ),
                        ],
                        "outputs": [
                            *summary.outputs,
                            f"AI-enriched Markdown artifact created: {stored.name}",
                        ],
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
    def _ai_unavailable(succeeded: HandlerSucceeded, message: str, code: str) -> HandlerSucceeded:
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

    @staticmethod
    def _ai_skipped(
        succeeded: HandlerSucceeded,
        *,
        skipped_findings: int,
        triage_model: str,
        message: str,
    ) -> HandlerSucceeded:
        """Return deterministic output when incremental triage proves no change."""
        summary = succeeded.summary.model_copy(
            update={
                "outputs": [*succeeded.summary.outputs, message],
                "metrics": {
                    **succeeded.summary.metrics,
                    "aiEnhancementSkipped": True,
                    "triageModel": triage_model,
                    "triageSkippedFindings": skipped_findings,
                    "triageUnchangedFindings": skipped_findings,
                },
            }
        )
        return HandlerSucceeded(summary=summary, messages=succeeded.messages)

    async def _fail_unexpected(self, queued: JobResponse) -> JobResponse:
        """Persist an opaque terminal failure for any unhandled job exception."""
        summary = self._attach_action_markdown(
            queued,
            self._terminal_summary(
                queued,
                "failed",
                "The local handler failed unexpectedly; retry explicitly.",
            ),
        )
        failed = queued.model_copy(
            update={
                "status": "failed",
                "progress": 100,
                "phase": "Failed",
                "finished_at": datetime.now(UTC).isoformat(),
                "error_code": "UNEXPECTED_HANDLER_FAILURE",
                "error_message": "The local handler failed unexpectedly; retry explicitly.",
                "summary": summary.model_dump(mode="json", by_alias=True),
            }
        )
        await self._database.save_job(failed)
        await self._save_summary_artifacts(failed, summary)
        await self._record(failed, Transition("Unexpected local failure", "error"))
        return failed

    def _attach_action_markdown(
        self, started: JobResponse, summary: AnalysisSummary
    ) -> AnalysisSummary:
        if summary.primary_report_artifact_id:
            return summary
        existing = next(
            (artifact for artifact in summary.artifacts if artifact.media_type == "text/markdown"),
            None,
        )
        if existing is not None:
            return summary.model_copy(update={"primary_report_artifact_id": existing.id})
        markdown = render_action_markdown(
            summary,
            ACTION_TITLES.get(started.action_id, "Review Studio action result"),
        )
        artifact = write_artifact(
            self._artifact_root,
            job_id=started.id,
            review_id=None,
            name=(
                f"review-studio-{started.action_id.replace('.', '-')}-"
                f"{started.repository_state.revision[:7]}.md"
            ),
            media_type="text/markdown",
            content=markdown,
        )
        return summary.model_copy(
            update={
                "artifacts": [
                    *summary.artifacts,
                    ArtifactEvidence(
                        id=artifact.id,
                        name=artifact.name,
                        media_type=artifact.media_type,
                        size_bytes=artifact.size_bytes,
                        sha256=artifact.sha256,
                        storage_path=artifact.storage_path,
                        provenance=f"review-studio/{started.action_id}@markdown",
                    ),
                ],
                "primary_report_artifact_id": artifact.id,
            }
        )

    async def _complete_success(  # noqa: C901
        self, started: JobResponse, succeeded: HandlerSucceeded
    ) -> JobResponse:
        summary = succeeded.summary
        review_id: str | None = None
        if started.action_id in {"pr.analyze_local", "pr.analyze_github", "review.run_full"}:
            review_id = f"review-{uuid4().hex}"
            summary = summary.model_copy(update={"review_session_id": review_id})
            previous = await self._database.get_latest_review(
                started.workspace_id, started.action_id, exclude_job_id=started.id
            )
            prior_by_thread: dict[str, ReviewFindingResponse] = {}
            if previous is not None:
                for prior in previous.findings:
                    key = prior.payload.get("threadKey")
                    if isinstance(key, str):
                        prior_by_thread[key] = prior
            persisted_findings: list[ReviewFindingResponse] = []
            triage_reopened = 0
            triage_carried = 0
            same_revision = (
                previous is not None
                and previous.worktree_digest == started.repository_state.worktree_digest
            )
            for finding in summary.findings:
                thread_key = _finding_thread_key(finding)
                prior = prior_by_thread.get(thread_key)
                status = prior.status if prior is not None and same_revision else "open"
                reason = prior.reason if prior is not None and same_revision else None
                if prior is not None and (
                    (not same_revision and prior.status != "open") or status == "reopened"
                ):
                    triage_reopened += 1
                elif prior is not None and status != "open":
                    triage_carried += 1
                payload = finding.model_dump(mode="json", by_alias=True)
                payload["threadKey"] = thread_key
                persisted_findings.append(
                    ReviewFindingResponse(
                        id=finding.id,
                        review_id=review_id,
                        payload=payload,
                        status=status,
                        reason=reason,
                    )
                )
            if previous is not None:
                summary = summary.model_copy(
                    update={
                        "metrics": {
                            **summary.metrics,
                            "triageCarriedStatuses": triage_carried,
                            "triageReopenedFindings": triage_reopened,
                            "triagePreviousReview": previous.id,
                        }
                    }
                )
            review_context = _review_context(started, summary)
            review = ReviewSessionResponse(
                id=review_id,
                job_id=started.id,
                workspace_id=started.workspace_id,
                action_id=started.action_id,
                base_revision=review_context.base_revision,
                head_revision=review_context.head_revision,
                worktree_digest=started.repository_state.worktree_digest,
                stale=False,
                created_at=datetime.now(UTC).isoformat(),
                summary=summary.model_dump(mode="json", by_alias=True),
                findings=persisted_findings,
                schema_version=2,
                context=review_context,
                files=list(summary.files),
                lenses=_review_lenses(summary),
            )
            if started.action_id in {"pr.analyze_local", "pr.analyze_github", "review.run_full"}:
                markdown = render_review_markdown(review)
                artifact = write_artifact(
                    self._artifact_root,
                    job_id=started.id,
                    review_id=review.id,
                    name=f"review-studio-full-review-{review.head_revision[:7]}.md",
                    media_type="text/markdown",
                    content=markdown,
                )
                artifact_evidence = ArtifactEvidence(
                    id=artifact.id,
                    name=artifact.name,
                    media_type=artifact.media_type,
                    size_bytes=artifact.size_bytes,
                    sha256=artifact.sha256,
                    storage_path=artifact.storage_path,
                    provenance="Review Studio full review renderer",
                )
                summary = summary.model_copy(
                    update={
                        "artifacts": [*summary.artifacts, artifact_evidence],
                        "primary_report_artifact_id": artifact.id,
                    }
                )
                review = review.model_copy(
                    update={"summary": summary.model_dump(mode="json", by_alias=True)}
                )
            await self._database.save_review(review)

        summary = self._attach_action_markdown(started, summary)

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

    def _terminal_summary(
        self,
        job: JobResponse,
        status: Literal["failed", "blocked", "cancelled"],
        overview: str,
        outputs: tuple[str, ...] = (),
    ) -> AnalysisSummary:
        """Build a typed report shell when no handler summary exists."""
        return AnalysisSummary(
            action_id=job.action_id,
            result_status=status,
            overview=overview,
            completeness="unknown",
            metrics={},
            findings=[],
            outputs=list(outputs),
            provenance=AnalysisProvenance(
                handler=f"review-studio/{job.action_id}@terminal",
                workspace=str(self._workspace_root),
                revision=job.repository_state.revision,
                sources=["job terminal state"],
                worktree_digest=job.repository_state.worktree_digest,
            ),
        )

    async def _save_summary_artifacts(self, job: JobResponse, summary: AnalysisSummary) -> None:
        for artifact in summary.artifacts:
            await self._database.save_artifact(
                ArtifactResponse(
                    id=artifact.id,
                    job_id=job.id,
                    review_id=None,
                    name=artifact.name,
                    media_type=artifact.media_type,
                    size_bytes=artifact.size_bytes,
                    sha256=artifact.sha256,
                    storage_path=artifact.storage_path,
                    created_at=datetime.now(UTC).isoformat(),
                )
            )
            await self._record(
                job,
                Transition(
                    f"Artifact created: {artifact.name}",
                    event_type="artifact",
                    data={"artifactId": artifact.id, "name": artifact.name},
                ),
            )

    async def _complete_workspace(self, started: JobResponse) -> JobResponse:
        workspace = await run_sync(inspect_workspace, self._workspace_root)
        snapshot = await run_sync(inspect_git, self._workspace_root)
        summary = AnalysisSummary(
            action_id=started.action_id,
            overview=(
                f"Inspected {workspace.repository_name or 'the selected workspace'}; "
                f"the worktree is {'dirty' if workspace.dirty else 'clean'}."
            ),
            completeness="complete",
            metrics={
                "dirty": workspace.dirty,
                "manifestCount": len(workspace.manifests),
                "changedFiles": len(snapshot.changed_files),
            },
            findings=[],
            outputs=[
                *(f"Manifest: {manifest}" for manifest in workspace.manifests),
                *(f"Changed file: {path}" for path in snapshot.changed_files),
            ],
            provenance=AnalysisProvenance(
                handler=f"review-studio/{started.action_id}@workspace",
                workspace=str(self._workspace_root),
                revision=workspace.revision,
                sources=["workspace inspection", "git status"],
                worktree_digest=workspace.worktree_digest,
            ),
        )
        summary = self._attach_action_markdown(started, summary)
        completed = started.model_copy(
            update={
                "status": "succeeded",
                "progress": 100,
                "phase": "Completed",
                "finished_at": datetime.now(UTC).isoformat(),
                "exit_code": 0,
                "summary": summary.model_dump(mode="json", by_alias=True),
            }
        )
        await self._database.save_job(completed)
        await self._save_summary_artifacts(completed, summary)
        await self._record(completed, Transition("Workspace evidence refreshed"))
        return completed

    async def _complete_failure(self, started: JobResponse, failed: HandlerFailed) -> JobResponse:
        summary = self._attach_action_markdown(
            started,
            (
                failed.summary.model_copy(update={"result_status": "failed"})
                if failed.summary is not None
                else self._terminal_summary(started, "failed", failed.message)
            ),
        )
        result = started.model_copy(
            update={
                "status": "failed",
                "progress": 100,
                "phase": "Failed",
                "finished_at": datetime.now(UTC).isoformat(),
                "exit_code": failed.exit_code,
                "error_code": failed.code,
                "error_message": failed.message,
                "summary": summary.model_dump(mode="json", by_alias=True),
            }
        )
        await self._database.save_job(result)
        await self._save_summary_artifacts(result, summary)
        await self._record(result, Transition(failed.messages[-1], "warning"))
        return result

    async def _block_started(self, started: JobResponse, outcome: HandlerBlocked) -> JobResponse:
        return await self._block(started, outcome.code, outcome.message, outcome.messages[-1])

    async def _block(
        self, job: JobResponse, code: str, message: str, event_message: str | None = None
    ) -> JobResponse:
        summary = self._attach_action_markdown(
            job,
            self._terminal_summary(job, "blocked", message, (message,)),
        )
        blocked = job.model_copy(
            update={
                "status": "blocked",
                "progress": 100,
                "phase": "Blocked",
                "finished_at": datetime.now(UTC).isoformat(),
                "error_code": code,
                "error_message": message,
                "summary": summary.model_dump(mode="json", by_alias=True),
            }
        )
        await self._database.save_job(blocked)
        await self._save_summary_artifacts(blocked, summary)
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
