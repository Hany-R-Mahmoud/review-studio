"""Async SQLite persistence for jobs and ordered events."""

from datetime import UTC, datetime
from pathlib import Path
from typing import cast, final
from uuid import uuid4

from sqlalchemy import and_, or_, select, update
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from review_studio.models import (
    AIUsageRecord,
    ArtifactRecord,
    Base,
    EventRecord,
    FindingRecord,
    JobRecord,
    ProviderRecord,
    ReviewDraftRecord,
    ReviewRecord,
    SettingRecord,
)
from review_studio.schemas import (
    AIUsageResponse,
    AIUsageStatus,
    AIUsageSummaryResponse,
    ArtifactResponse,
    JobEventResponse,
    JobResponse,
    ProviderAuthMode,
    ProviderKind,
    ProviderResponse,
    ProviderStatus,
    ReviewComparisonResponse,
    ReviewDraftPatchRequest,
    ReviewDraftResponse,
    ReviewFindingResponse,
    ReviewSessionResponse,
)

SQLITE_BUSY_TIMEOUT_SECONDS = 30


@final
class Database:
    """Own the SQLite engine and persistence operations."""

    def __init__(self, path: Path) -> None:
        """Create an isolated SQLite engine for one control plane."""
        self._engine: AsyncEngine = create_async_engine(
            f"sqlite+aiosqlite:///{path}",
            connect_args={"timeout": SQLITE_BUSY_TIMEOUT_SECONDS},
        )
        self._sessions: async_sessionmaker[AsyncSession] = async_sessionmaker(
            self._engine, expire_on_commit=False
        )

    async def initialize(self) -> None:
        """Apply the idempotent version-five local schema migration."""
        async with self._engine.begin() as connection:
            _ = await connection.exec_driver_sql("PRAGMA journal_mode = WAL")
            _ = await connection.exec_driver_sql("PRAGMA synchronous = NORMAL")
            _ = await connection.exec_driver_sql(
                f"PRAGMA busy_timeout = {SQLITE_BUSY_TIMEOUT_SECONDS * 1000}"
            )
            await connection.run_sync(Base.metadata.create_all)
            columns = await connection.exec_driver_sql("PRAGMA table_info(providers)")
            provider_columns = {row[1] for row in columns.fetchall()}
            if "auth_mode" not in provider_columns:
                _ = await connection.exec_driver_sql(
                    "ALTER TABLE providers ADD COLUMN auth_mode VARCHAR(16) NOT NULL DEFAULT 'api_key'"  # noqa: E501
                )
            _ = await connection.exec_driver_sql(
                "CREATE INDEX IF NOT EXISTS ix_jobs_workspace_queued_id ON jobs (workspace_id, queued_at DESC, id DESC)"  # noqa: E501
            )
            _ = await connection.exec_driver_sql("PRAGMA user_version = 5")

    async def dispose(self) -> None:
        """Release database resources."""
        await self._engine.dispose()

    async def save_job(self, job: JobResponse) -> None:
        """Insert or update one job snapshot."""
        async with self._sessions() as session:
            record = await session.get(JobRecord, job.id)
            payload = job.model_dump_json(by_alias=True)
            if record is None:
                session.add(
                    JobRecord(
                        id=job.id,
                        workspace_id=job.workspace_id,
                        action_id=job.action_id,
                        status=job.status,
                        queued_at=job.queued_at,
                        payload=payload,
                    )
                )
            else:
                record.status = job.status
                record.payload = payload
            await session.commit()

    async def get_job(self, job_id: str, workspace_id: str | None = None) -> JobResponse | None:
        """Load one job by ID, optionally enforcing workspace ownership."""
        async with self._sessions() as session:
            query = select(JobRecord).where(JobRecord.id == job_id)
            if workspace_id is not None:
                query = query.where(JobRecord.workspace_id == workspace_id)
            record = (await session.execute(query)).scalar_one_or_none()
            return None if record is None else JobResponse.model_validate_json(record.payload)

    async def list_jobs(self, workspace_id: str | None = None) -> list[JobResponse]:
        """List jobs newest first, optionally scoped to one workspace."""
        async with self._sessions() as session:
            query = select(JobRecord).order_by(JobRecord.queued_at.desc(), JobRecord.id.desc())
            if workspace_id is not None:
                query = query.where(JobRecord.workspace_id == workspace_id)
            result = await session.execute(query)
            return [JobResponse.model_validate_json(record.payload) for record in result.scalars()]

    async def page_jobs(
        self,
        workspace_id: str,
        *,
        limit: int,
        after: tuple[str, str] | None = None,
        query_text: str | None = None,
    ) -> tuple[list[JobResponse], bool]:
        """Return one bounded workspace-scoped job page."""
        async with self._sessions() as session:
            query = select(JobRecord).where(JobRecord.workspace_id == workspace_id)
            if after is not None:
                queued_at, job_id = after
                query = query.where(
                    (JobRecord.queued_at < queued_at)
                    | and_(JobRecord.queued_at == queued_at, JobRecord.id < job_id)
                )
            if query_text:
                pattern = f"%{query_text.lower()}%"
                query = query.where(
                    JobRecord.id.ilike(pattern) | JobRecord.action_id.ilike(pattern)
                )
            query = query.order_by(JobRecord.queued_at.desc(), JobRecord.id.desc()).limit(limit + 1)
            result = await session.execute(query)
            records = list(result.scalars())
            has_more = len(records) > limit
            return (
                [JobResponse.model_validate_json(record.payload) for record in records[:limit]],
                has_more,
            )

    async def add_event(self, event: JobEventResponse) -> None:
        """Append a sequenced job event."""
        async with self._sessions() as session:
            session.add(
                EventRecord(
                    job_id=event.job_id,
                    sequence=event.sequence,
                    payload=event.model_dump_json(by_alias=True),
                )
            )
            await session.commit()

    async def list_events(self, job_id: str) -> list[JobEventResponse]:
        """Replay job events in sequence order."""
        async with self._sessions() as session:
            result = await session.execute(
                select(EventRecord)
                .where(EventRecord.job_id == job_id)
                .order_by(EventRecord.sequence.asc())
            )
            return [
                JobEventResponse.model_validate_json(record.payload) for record in result.scalars()
            ]

    async def next_event_sequence(self, job_id: str) -> int:
        """Return the next persisted event sequence for one job."""
        events = await self.list_events(job_id)
        return events[-1].sequence + 1 if events else 1

    async def mark_interrupted_jobs(self, workspace_id: str) -> None:
        """Convert this workspace's interrupted jobs into honest terminal failures."""
        jobs = await self.list_jobs(workspace_id)
        for job in jobs:
            if job.status not in {"queued", "running"}:
                continue
            interrupted = job.model_copy(
                update={
                    "status": "failed",
                    "progress": 100,
                    "phase": "Interrupted",
                    "error_code": "PROCESS_INTERRUPTED",
                    "error_message": (
                        "Review Studio stopped before this job completed; retry explicitly."
                    ),
                }
            )
            await self.save_job(interrupted)

    async def save_provider(self, provider: ProviderResponse) -> None:
        """Insert or update safe provider metadata."""
        async with self._sessions() as session:
            if provider.is_default:
                _ = await session.execute(update(ProviderRecord).values(is_default=False))
            record = await session.get(ProviderRecord, provider.id)
            if record is None:
                session.add(
                    ProviderRecord(
                        id=provider.id,
                        kind=provider.kind,
                        endpoint=provider.endpoint,
                        model=provider.model,
                        status=provider.status,
                        is_default=provider.is_default,
                        has_credential=provider.has_credential,
                        auth_mode=provider.auth_mode,
                        validated_at=provider.validated_at,
                        status_message=provider.status_message,
                    )
                )
            else:
                record.kind = provider.kind
                record.endpoint = provider.endpoint
                record.model = provider.model
                record.status = provider.status
                record.is_default = provider.is_default
                record.has_credential = provider.has_credential
                record.auth_mode = provider.auth_mode
                record.validated_at = provider.validated_at
                record.status_message = provider.status_message
            await session.commit()

    async def get_provider(self, provider_id: str) -> ProviderResponse | None:
        """Load safe provider metadata."""
        async with self._sessions() as session:
            record = await session.get(ProviderRecord, provider_id)
            if record is None:
                return None
            return ProviderResponse(
                id=record.id,
                kind=cast("ProviderKind", record.kind),
                endpoint=record.endpoint,
                model=record.model,
                status=cast("ProviderStatus", record.status),
                is_default=record.is_default,
                has_credential=record.has_credential,
                auth_mode=cast("ProviderAuthMode", record.auth_mode),
                validated_at=record.validated_at,
                status_message=record.status_message,
            )

    async def list_providers(self) -> list[ProviderResponse]:
        """List providers with the default first."""
        async with self._sessions() as session:
            result = await session.execute(
                select(ProviderRecord).order_by(
                    ProviderRecord.is_default.desc(), ProviderRecord.id.asc()
                )
            )
            return [
                ProviderResponse(
                    id=record.id,
                    kind=cast("ProviderKind", record.kind),
                    endpoint=record.endpoint,
                    model=record.model,
                    status=cast("ProviderStatus", record.status),
                    is_default=record.is_default,
                    has_credential=record.has_credential,
                    auth_mode=cast("ProviderAuthMode", record.auth_mode),
                    validated_at=record.validated_at,
                    status_message=record.status_message,
                )
                for record in result.scalars()
            ]

    async def delete_provider(self, provider_id: str) -> None:
        """Delete provider metadata after its credential is removed."""
        async with self._sessions() as session:
            record = await session.get(ProviderRecord, provider_id)
            if record is not None:
                await session.delete(record)
                await session.commit()

    async def get_setting(self, key: str, default: str) -> str:
        """Load a non-secret setting."""
        async with self._sessions() as session:
            record = await session.get(SettingRecord, key)
            return default if record is None else record.value

    async def set_setting(self, key: str, value: str) -> None:
        """Persist a non-secret setting."""
        async with self._sessions() as session:
            record = await session.get(SettingRecord, key)
            if record is None:
                session.add(SettingRecord(key=key, value=value))
            else:
                record.value = value
            await session.commit()

    async def save_review(
        self,
        review: ReviewSessionResponse,
    ) -> None:
        """Persist one review and its normalized findings."""
        async with self._sessions() as session:
            session.add(
                ReviewRecord(
                    id=review.id,
                    job_id=review.job_id,
                    workspace_id=review.workspace_id,
                    action_id=review.action_id,
                    base_revision=review.base_revision,
                    head_revision=review.head_revision,
                    worktree_digest=review.worktree_digest,
                    created_at=review.created_at,
                    payload=review.model_dump_json(by_alias=True, exclude={"findings", "stale"}),
                )
            )
            for finding in review.findings:
                session.add(
                    FindingRecord(
                        review_id=review.id,
                        finding_id=finding.id,
                        status=finding.status,
                        reason=finding.reason,
                        payload=ReviewFindingResponse(
                            id=finding.id,
                            review_id=review.id,
                            payload=finding.payload,
                            status=finding.status,
                            reason=finding.reason,
                        ).model_dump_json(by_alias=True),
                    )
                )
            await session.commit()

    async def get_review(
        self,
        review_id: str,
        *,
        workspace_id: str | None = None,
        current_digest: str | None = None,
    ) -> ReviewSessionResponse | None:
        """Load a review and calculate current staleness."""
        async with self._sessions() as session:
            query = select(ReviewRecord).where(ReviewRecord.id == review_id)
            if workspace_id is not None:
                query = query.where(ReviewRecord.workspace_id == workspace_id)
            record = (await session.execute(query)).scalar_one_or_none()
            if record is None:
                return None
            result = await session.execute(
                select(FindingRecord)
                .where(FindingRecord.review_id == review_id)
                .order_by(FindingRecord.id.asc())
            )
            findings = [
                ReviewFindingResponse.model_validate_json(item.payload).model_copy(
                    update={"status": item.status, "reason": item.reason}
                )
                for item in result.scalars()
            ]
            payload = ReviewSessionResponse.model_validate_json(record.payload)
            draft_record = (
                await session.execute(
                    select(ReviewDraftRecord).where(ReviewDraftRecord.review_id == review_id)
                )
            ).scalar_one_or_none()
            draft = (
                ReviewDraftResponse.model_validate_json(draft_record.payload)
                if draft_record is not None
                else None
            )
            return payload.model_copy(
                update={
                    "findings": findings,
                    "draft": draft,
                    "stale": current_digest is not None
                    and current_digest != record.worktree_digest,
                }
            )

    async def get_latest_review(
        self,
        workspace_id: str,
        action_id: str,
        *,
        exclude_job_id: str | None = None,
    ) -> ReviewSessionResponse | None:
        """Load latest review session for deterministic cross-revision triage."""
        async with self._sessions() as session:
            query = (
                select(ReviewRecord)
                .where(
                    ReviewRecord.workspace_id == workspace_id,
                    ReviewRecord.action_id == action_id,
                )
                .order_by(ReviewRecord.created_at.desc())
                .limit(1)
            )
            if exclude_job_id is not None:
                query = query.where(ReviewRecord.job_id != exclude_job_id)
            record = (await session.execute(query)).scalar_one_or_none()
            if record is None:
                return None
            result = await session.execute(
                select(FindingRecord)
                .where(FindingRecord.review_id == record.id)
                .order_by(FindingRecord.id.asc())
            )
            findings = [
                ReviewFindingResponse.model_validate_json(item.payload).model_copy(
                    update={"status": item.status, "reason": item.reason}
                )
                for item in result.scalars()
            ]
            payload = ReviewSessionResponse.model_validate_json(record.payload)
            return payload.model_copy(update={"findings": findings})

    async def list_reviews(
        self,
        workspace_id: str,
        *,
        action_id: str | None = None,
        current_digest: str | None = None,
    ) -> list[ReviewSessionResponse]:
        """List local review sessions newest first, with staleness calculated."""
        async with self._sessions() as session:
            query = select(ReviewRecord).where(ReviewRecord.workspace_id == workspace_id)
            if action_id is not None:
                query = query.where(ReviewRecord.action_id == action_id)
            result = await session.execute(query.order_by(ReviewRecord.created_at.desc()))
            reviews: list[ReviewSessionResponse] = []
            for record in result.scalars():
                review = ReviewSessionResponse.model_validate_json(record.payload)
                reviews.append(
                    review.model_copy(
                        update={
                            "stale": current_digest is not None
                            and current_digest != record.worktree_digest
                        }
                    )
                )
            return reviews

    async def save_draft(
        self, review_id: str, payload: ReviewDraftPatchRequest
    ) -> ReviewDraftResponse:
        """Save one local draft only when its optimistic version is current."""
        async with self._sessions() as session:
            review = await session.get(ReviewRecord, review_id)
            if review is None:
                message = "Review not found"
                raise LookupError(message)
            record = (
                await session.execute(
                    select(ReviewDraftRecord).where(ReviewDraftRecord.review_id == review_id)
                )
            ).scalar_one_or_none()
            current_version = record.version if record is not None else 0
            if payload.version != current_version:
                message = f"Draft version conflict: expected {current_version}"
                raise ValueError(message)
            now = datetime.now(UTC).isoformat()
            draft = ReviewDraftResponse(
                review_id=review_id,
                version=current_version + 1,
                summary_markdown=payload.summary_markdown,
                checklist=payload.checklist,
                comments=payload.comments,
                updated_at=now,
            )
            if record is None:
                session.add(
                    ReviewDraftRecord(
                        id=f"draft-{uuid4().hex}",
                        review_id=review_id,
                        version=draft.version,
                        payload=draft.model_dump_json(by_alias=True),
                        updated_at=now,
                    )
                )
            else:
                record.version = draft.version
                record.payload = draft.model_dump_json(by_alias=True)
                record.updated_at = now
            await session.commit()
            return draft

    async def compare_review(self, review_id: str) -> ReviewComparisonResponse | None:
        """Compare one review with the prior session for the same workspace/action."""
        async with self._sessions() as session:
            current = await session.get(ReviewRecord, review_id)
            if current is None:
                return None
            previous_query = (
                select(ReviewRecord)
                .where(
                    ReviewRecord.workspace_id == current.workspace_id,
                    ReviewRecord.action_id == current.action_id,
                    ReviewRecord.created_at < current.created_at,
                )
                .order_by(ReviewRecord.created_at.desc())
                .limit(1)
            )
            previous = (await session.execute(previous_query)).scalar_one_or_none()

            async def finding_ids(target_id: str) -> tuple[set[str], set[str]]:
                result = await session.execute(
                    select(FindingRecord).where(FindingRecord.review_id == target_id)
                )
                records = list(result.scalars())
                return (
                    {record.finding_id for record in records},
                    {record.finding_id for record in records if record.status == "reopened"},
                )

            current_ids, current_reopened = await finding_ids(current.id)
            previous_ids: set[str] = set()
            if previous is not None:
                previous_ids, _ = await finding_ids(previous.id)
            return ReviewComparisonResponse(
                review_id=current.id,
                previous_review_id=previous.id if previous is not None else None,
                new_finding_ids=sorted(current_ids - previous_ids),
                fixed_finding_ids=sorted(previous_ids - current_ids),
                persistent_finding_ids=sorted(current_ids & previous_ids),
                reopened_finding_ids=sorted(current_reopened),
            )

    async def update_finding(
        self, review_id: str, finding_id: str, status: str, reason: str | None
    ) -> ReviewFindingResponse | None:
        """Update local triage state without modifying source files."""
        async with self._sessions() as session:
            result = await session.execute(
                select(FindingRecord).where(
                    FindingRecord.review_id == review_id,
                    FindingRecord.finding_id == finding_id,
                )
            )
            record = result.scalar_one_or_none()
            if record is None:
                return None
            record.status = status
            record.reason = reason
            parsed = ReviewFindingResponse.model_validate_json(record.payload).model_copy(
                update={"status": status, "reason": reason}
            )
            record.payload = parsed.model_dump_json(by_alias=True)
            await session.commit()
            return parsed

    async def save_artifact(self, artifact: ArtifactResponse) -> None:
        """Persist one artifact lookup."""
        async with self._sessions() as session:
            session.add(ArtifactRecord(**artifact.model_dump()))
            await session.commit()

    async def get_artifact(
        self, artifact_id: str, workspace_id: str | None = None
    ) -> ArtifactResponse | None:
        """Load one artifact lookup."""
        async with self._sessions() as session:
            query = select(ArtifactRecord).where(ArtifactRecord.id == artifact_id)
            if workspace_id is not None:
                query = query.join(JobRecord, ArtifactRecord.job_id == JobRecord.id).where(
                    JobRecord.workspace_id == workspace_id
                )
            record = (await session.execute(query)).scalar_one_or_none()
            if record is None:
                return None
            return ArtifactResponse(
                id=record.id,
                job_id=record.job_id,
                review_id=record.review_id,
                name=record.name,
                media_type=record.media_type,
                size_bytes=record.size_bytes,
                sha256=record.sha256,
                storage_path=record.storage_path,
                created_at=record.created_at,
            )

    async def save_ai_usage(self, usage: AIUsageResponse) -> None:
        """Persist one safe provider-attempt receipt."""
        async with self._sessions() as session:
            session.add(AIUsageRecord(**usage.model_dump()))
            await session.commit()

    async def list_ai_usage(self, limit: int = 100) -> list[AIUsageResponse]:
        """List recent safe provider-attempt receipts."""
        async with self._sessions() as session:
            result = await session.execute(
                select(AIUsageRecord).order_by(AIUsageRecord.started_at.desc()).limit(limit)
            )
            return [
                AIUsageResponse(
                    id=record.id,
                    job_id=record.job_id,
                    action_id=record.action_id,
                    provider_id=record.provider_id,
                    provider_kind=cast("ProviderKind", record.provider_kind),
                    model=record.model,
                    endpoint_host=record.endpoint_host,
                    started_at=record.started_at,
                    finished_at=record.finished_at,
                    status=cast("AIUsageStatus", record.status),
                    latency_ms=record.latency_ms,
                    context_digest=record.context_digest,
                    context_files=record.context_files,
                    context_bytes=record.context_bytes,
                    estimated_input_tokens=record.estimated_input_tokens,
                    estimated_output_tokens=record.estimated_output_tokens,
                    token_count_estimated=record.token_count_estimated,
                    fallback_attempt=record.fallback_attempt,
                    error_code=record.error_code,
                )
                for record in result.scalars()
            ]

    async def page_ai_usage(
        self, limit: int = 100, after: tuple[str, str] | None = None
    ) -> tuple[list[AIUsageResponse], bool]:
        """Return a bounded, stable page of usage receipts."""
        async with self._sessions() as session:
            query = select(AIUsageRecord).order_by(
                AIUsageRecord.started_at.desc(), AIUsageRecord.id.desc()
            )
            if after is not None:
                started_at, record_id = after
                query = query.where(
                    or_(
                        AIUsageRecord.started_at < started_at,
                        and_(
                            AIUsageRecord.started_at == started_at,
                            AIUsageRecord.id < record_id,
                        ),
                    )
                )
            result = await session.execute(query.limit(limit + 1))
            records = list(result.scalars())
            has_more = len(records) > limit
            records = records[:limit]
            return [
                AIUsageResponse(
                    id=record.id,
                    job_id=record.job_id,
                    action_id=record.action_id,
                    provider_id=record.provider_id,
                    provider_kind=cast("ProviderKind", record.provider_kind),
                    model=record.model,
                    endpoint_host=record.endpoint_host,
                    started_at=record.started_at,
                    finished_at=record.finished_at,
                    status=cast("AIUsageStatus", record.status),
                    latency_ms=record.latency_ms,
                    context_digest=record.context_digest,
                    context_files=record.context_files,
                    context_bytes=record.context_bytes,
                    estimated_input_tokens=record.estimated_input_tokens,
                    estimated_output_tokens=record.estimated_output_tokens,
                    token_count_estimated=record.token_count_estimated,
                    fallback_attempt=record.fallback_attempt,
                    error_code=record.error_code,
                )
                for record in records
            ], has_more

    async def ai_usage_summary(self) -> AIUsageSummaryResponse:
        """Aggregate bounded local AI accounting without inventing monetary cost."""
        usage = await self.list_ai_usage(limit=10_000)
        return AIUsageSummaryResponse(
            calls=sum(item.status != "cache_hit" for item in usage),
            succeeded=sum(item.status == "succeeded" for item in usage),
            failed=sum(item.status == "failed" for item in usage),
            cache_hits=sum(item.status == "cache_hit" for item in usage),
            estimated_input_tokens=sum(item.estimated_input_tokens for item in usage),
            estimated_output_tokens=sum(item.estimated_output_tokens for item in usage),
            last_used_at=usage[0].started_at if usage else None,
        )

    async def count_ai_calls_since(self, timestamp: str) -> int:
        """Count real provider attempts since an ISO timestamp for budget enforcement."""
        usage = await self.list_ai_usage(limit=10_000)
        return sum(item.started_at >= timestamp and item.status != "cache_hit" for item in usage)
