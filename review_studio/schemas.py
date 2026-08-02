"""Typed HTTP contracts shared by Review Studio routes."""

from typing import ClassVar, Literal

from pydantic import BaseModel, ConfigDict, Field

type JsonScalar = str | int | float | bool | None
type JsonValue = JsonScalar | list[JsonValue] | dict[str, JsonValue]
type HandlerAvailability = Literal["ready", "missing_prereq", "unconfigured_live"]
type JobStatus = Literal["queued", "running", "succeeded", "failed", "cancelled", "blocked"]
type ProviderKind = Literal["openai", "anthropic", "openai_compatible"]
type AIUsageStatus = Literal["succeeded", "failed", "cache_hit", "budget_blocked"]
type ProviderStatus = Literal[
    "not_configured",
    "checking",
    "connected",
    "invalid_key",
    "endpoint_unreachable",
    "model_unavailable",
    "protocol_incompatible",
    "rate_limited",
]
type Lane = Literal[
    "change_intelligence",
    "quality_evidence",
    "maintainability",
    "protection_ops",
    "readiness",
]


def to_camel(value: str) -> str:
    """Convert internal snake case names to the dashboard contract."""
    head, *tail = value.split("_")
    return head + "".join(part.capitalize() for part in tail)


class ApiModel(BaseModel):
    """Immutable JSON boundary model with camel-case aliases."""

    model_config: ClassVar[ConfigDict] = ConfigDict(
        frozen=True, alias_generator=to_camel, populate_by_name=True
    )


class RepositoryState(ApiModel):
    """Git state captured when a job starts."""

    branch: str
    revision: str
    dirty: bool
    worktree_digest: str


class WorkspaceResponse(ApiModel):
    """Current local workspace facts."""

    id: str
    path_hash: str
    display_path: str
    repository_root: str
    repository_name: str
    branch: str
    revision: str
    short_revision: str
    dirty: bool
    worktree_digest: str
    is_git: bool
    last_opened: str
    manifests: list[str]
    handler_availability: dict[str, HandlerAvailability]


class ActionResponse(ApiModel):
    """Stable action metadata and capability state."""

    id: str
    module_id: str
    pack_name: str
    lane: Lane
    title: str
    purpose: str
    scope: str
    read_write_class: Literal["read_only", "external_write", "local_write"]
    prerequisites: list[str]
    expected_outputs: list[str]
    handler_available: bool
    handler_status: HandlerAvailability
    default_options: dict[str, JsonValue] = Field(default_factory=dict)


class JobResponse(ApiModel):
    """Persisted job snapshot."""

    id: str
    workspace_id: str
    action_id: str
    status: JobStatus
    progress: int
    phase: str
    input: dict[str, JsonValue]
    repository_state: RepositoryState
    handler_version: str
    queued_at: str
    started_at: str | None = None
    finished_at: str | None = None
    exit_code: int | None = None
    error_code: str | None = None
    error_message: str | None = None
    summary: dict[str, JsonValue] | None = None
    predecessor_id: str | None = None


class JobEventResponse(ApiModel):
    """Ordered server-sent job event."""

    job_id: str
    sequence: int
    timestamp: str
    type: Literal[
        "progress", "stdout", "stderr", "warning", "finding", "artifact", "status", "heartbeat"
    ]
    level: Literal["debug", "info", "warning", "error"]
    progress: int | None = None
    message: str
    data: dict[str, JsonValue] | None = None


class CreateJobRequest(ApiModel):
    """Job creation boundary."""

    action_id: str
    input: dict[str, JsonValue] = Field(default_factory=dict)


class ProviderResponse(ApiModel):
    """Safe provider metadata; credentials never cross this read boundary."""

    id: str
    kind: ProviderKind
    endpoint: str
    model: str
    status: ProviderStatus
    is_default: bool
    has_credential: bool
    validated_at: str | None = None
    status_message: str | None = None


class ProviderWriteRequest(ApiModel):
    """Write-only provider configuration boundary."""

    kind: ProviderKind
    endpoint: str
    model: str
    api_key: str | None = Field(default=None, min_length=1, max_length=8192)
    is_default: bool = False


class AIUsageSummaryResponse(ApiModel):
    """Safe aggregate accounting; monetary cost remains unknown without a price source."""

    calls: int
    succeeded: int
    failed: int
    cache_hits: int
    estimated_input_tokens: int
    estimated_output_tokens: int
    last_used_at: str | None = None


class SettingsResponse(ApiModel):
    """Dashboard settings without secret material."""

    storage_path: str
    concurrency_limit: int
    default_provider_id: str | None
    providers: list[ProviderResponse]
    ai_daily_call_limit: int
    ai_fallback_enabled: bool
    ai_usage_summary: AIUsageSummaryResponse


class SettingsPatchRequest(ApiModel):
    """Mutable non-secret application settings."""

    concurrency_limit: int | None = Field(default=None, ge=1, le=8)
    default_provider_id: str | None = None
    ai_daily_call_limit: int | None = Field(default=None, ge=1, le=1000)
    ai_fallback_enabled: bool | None = None


class AIUsageResponse(ApiModel):
    """One persisted, credential-free provider attempt."""

    id: str
    job_id: str
    action_id: str
    provider_id: str
    provider_kind: ProviderKind
    model: str
    endpoint_host: str
    started_at: str
    finished_at: str
    status: AIUsageStatus
    latency_ms: int
    context_digest: str
    context_files: int
    context_bytes: int
    estimated_input_tokens: int
    estimated_output_tokens: int
    token_count_estimated: bool = True
    fallback_attempt: int = 0
    error_code: str | None = None


class AIContextPreviewRequest(ApiModel):
    """Request the exact remote-data manifest without contacting a provider."""

    action_id: str
    input: dict[str, JsonValue] = Field(default_factory=dict)


class AIContextPreviewResponse(ApiModel):
    """Safe pack-specific remote context manifest."""

    action_id: str
    context_digest: str
    files: list[str]
    categories: list[str]
    byte_count: int
    character_count: int
    estimated_input_tokens: int
    redaction_count: int
    truncated: bool
    provider_id: str | None = None
    provider_kind: ProviderKind | None = None
    model: str | None = None
    endpoint_host: str | None = None
    privacy_boundary: str


class ReviewFindingResponse(ApiModel):
    """Persisted finding with local triage state."""

    id: str
    review_id: str
    payload: dict[str, JsonValue]
    status: Literal["open", "dismissed", "resolved", "reopened"]
    reason: str | None = None


class ReviewSessionResponse(ApiModel):
    """Revision-bound persisted local review."""

    id: str
    job_id: str
    workspace_id: str
    action_id: str
    base_revision: str
    head_revision: str
    worktree_digest: str
    stale: bool = False
    created_at: str
    summary: dict[str, JsonValue]
    findings: list[ReviewFindingResponse] = Field(default_factory=list)


class FindingPatchRequest(ApiModel):
    """Allowed local finding-triage mutation."""

    status: Literal["open", "dismissed", "resolved", "reopened"]
    reason: str | None = Field(default=None, max_length=1000)


class ReviewFileRequest(ApiModel):
    """Explicit review-file creation options."""

    save_to_workspace: bool = False


class ArtifactResponse(ApiModel):
    """Contained local artifact metadata."""

    id: str
    job_id: str
    review_id: str | None = None
    name: str
    media_type: str
    size_bytes: int
    sha256: str
    storage_path: str
    created_at: str


class RefreshResponse(ApiModel):
    """Completed workspace refresh response."""

    message: str
    job_id: str
    workspace: WorkspaceResponse


class ErrorBody(ApiModel):
    """Machine-readable API error details."""

    code: str
    message: str
    correlation_id: str


class ErrorResponse(ApiModel):
    """API error envelope."""

    error: ErrorBody
