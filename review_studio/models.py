"""SQLAlchemy persistence records."""

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Review Studio database metadata."""


class JobRecord(Base):
    """Mutable ORM job record managed by SQLAlchemy."""

    __tablename__: str = "jobs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(String(64), index=True)
    action_id: Mapped[str] = mapped_column(String(96), index=True)
    status: Mapped[str] = mapped_column(String(24), index=True)
    queued_at: Mapped[str] = mapped_column(String(40), index=True)
    payload: Mapped[str] = mapped_column(Text)


class EventRecord(Base):
    """Mutable ORM event record managed by SQLAlchemy."""

    __tablename__: str = "job_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_id: Mapped[str] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    sequence: Mapped[int] = mapped_column(Integer)
    payload: Mapped[str] = mapped_column(Text)


class ProviderRecord(Base):
    """Safe provider metadata; credentials live in the OS keychain."""

    __tablename__: str = "providers"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    kind: Mapped[str] = mapped_column(String(32))
    endpoint: Mapped[str] = mapped_column(String(512))
    model: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(32), index=True)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    has_credential: Mapped[bool] = mapped_column(Boolean, default=False)
    auth_mode: Mapped[str] = mapped_column(String(16), default="api_key")
    validated_at: Mapped[str | None] = mapped_column(String(40), nullable=True)
    status_message: Mapped[str | None] = mapped_column(String(500), nullable=True)


class SettingRecord(Base):
    """One non-secret local application setting."""

    __tablename__: str = "settings"

    key: Mapped[str] = mapped_column(String(96), primary_key=True)
    value: Mapped[str] = mapped_column(Text)


class ReviewRecord(Base):
    """Persisted revision-bound review session."""

    __tablename__: str = "reviews"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    job_id: Mapped[str] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    workspace_id: Mapped[str] = mapped_column(String(64), index=True)
    action_id: Mapped[str] = mapped_column(String(96), index=True)
    base_revision: Mapped[str] = mapped_column(String(64))
    head_revision: Mapped[str] = mapped_column(String(64))
    worktree_digest: Mapped[str] = mapped_column(String(64), index=True)
    created_at: Mapped[str] = mapped_column(String(40), index=True)
    payload: Mapped[str] = mapped_column(Text)


class FindingRecord(Base):
    """One review finding with independently mutable local triage state."""

    __tablename__: str = "review_findings"
    __table_args__: tuple[UniqueConstraint] = (UniqueConstraint("review_id", "finding_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    review_id: Mapped[str] = mapped_column(ForeignKey("reviews.id", ondelete="CASCADE"), index=True)
    finding_id: Mapped[str] = mapped_column(String(64), index=True)
    status: Mapped[str] = mapped_column(String(24), index=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    payload: Mapped[str] = mapped_column(Text)


class ReviewDraftRecord(Base):
    """Versioned local authoring state for one review."""

    __tablename__: str = "review_drafts"
    __table_args__: tuple[UniqueConstraint] = (UniqueConstraint("review_id"),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    review_id: Mapped[str] = mapped_column(ForeignKey("reviews.id", ondelete="CASCADE"), index=True)
    version: Mapped[int] = mapped_column(Integer)
    payload: Mapped[str] = mapped_column(Text)
    updated_at: Mapped[str] = mapped_column(String(40), index=True)


class ArtifactRecord(Base):
    """Contained artifact lookup and integrity metadata."""

    __tablename__: str = "artifacts"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    job_id: Mapped[str] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    review_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    media_type: Mapped[str] = mapped_column(String(120))
    size_bytes: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(String(64))
    storage_path: Mapped[str] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(String(40), index=True)


class AIUsageRecord(Base):
    """Credential-free accounting for one optional provider attempt."""

    __tablename__: str = "ai_usage"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    job_id: Mapped[str] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    action_id: Mapped[str] = mapped_column(String(96), index=True)
    provider_id: Mapped[str] = mapped_column(String(64), index=True)
    provider_kind: Mapped[str] = mapped_column(String(32))
    model: Mapped[str] = mapped_column(String(160))
    endpoint_host: Mapped[str] = mapped_column(String(255))
    started_at: Mapped[str] = mapped_column(String(40), index=True)
    finished_at: Mapped[str] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(24), index=True)
    latency_ms: Mapped[int] = mapped_column(Integer)
    context_digest: Mapped[str] = mapped_column(String(64), index=True)
    context_files: Mapped[int] = mapped_column(Integer)
    context_bytes: Mapped[int] = mapped_column(Integer)
    estimated_input_tokens: Mapped[int] = mapped_column(Integer)
    estimated_output_tokens: Mapped[int] = mapped_column(Integer)
    token_count_estimated: Mapped[bool] = mapped_column(Boolean, default=True)
    fallback_attempt: Mapped[int] = mapped_column(Integer, default=0)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
