"""Typed HTTP contracts shared by Review Studio routes."""

from typing import ClassVar, Literal

from pydantic import BaseModel, ConfigDict, Field

type JsonScalar = str | int | float | bool | None
type JsonValue = JsonScalar | list[JsonValue] | dict[str, JsonValue]
type HandlerAvailability = Literal["ready", "missing_prereq", "unconfigured_live"]
type JobStatus = Literal["queued", "running", "succeeded", "failed", "cancelled", "blocked"]
type ProviderKind = Literal["openai", "anthropic", "openai_compatible"]
type ProviderAuthMode = Literal["api_key", "none"]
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
type ReviewSource = Literal["local", "github"]
type ComparisonMode = Literal["base_branch", "staged", "unstaged", "commit_range", "github_pr"]
type DiffLineKind = Literal["context", "added", "removed"]
type ReviewLensState = Literal["ready", "partial", "blocked", "unavailable"]
type DependencyLanguage = Literal["python", "javascript", "typescript"]
type DependencyConfidence = Literal["verified", "inferred"]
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
    default_base_branch: str | None = None
    changed_file_count: int = 0


class ActionInputField(ApiModel):
    """One typed input required to prepare an action."""

    key: str
    type: Literal["string", "integer", "boolean"]
    label: str
    required: bool = False
    default: JsonValue | None = None
    minimum: int | None = None
    placeholder: str | None = None
    help: str | None = None


class ActionConfirmation(ApiModel):
    """Server-enforced confirmation metadata for side-effecting commands."""

    required: bool
    kind: Literal["fixed_command"]
    preview_endpoint: str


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
    availability_reason: str | None = None
    input_fields: list[ActionInputField] = Field(default_factory=list)
    confirmation: ActionConfirmation | None = None
    ai_supported: bool = False
    default_options: dict[str, JsonValue] = Field(default_factory=dict)


class ActionPreviewRequest(ApiModel):
    """Inputs used to build a safe fixed-command preview."""

    action_id: str
    input: dict[str, JsonValue] = Field(default_factory=dict)


class ActionPreviewResponse(ApiModel):
    """Exact command and evidence state shown before confirmation."""

    action_id: str
    commands: list[list[str]]
    sources: list[str]
    side_effects: list[str]
    timeout_seconds: int
    worktree_digest: str
    confirmation_digest: str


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
    auth_mode: ProviderAuthMode = "api_key"
    validated_at: str | None = None
    status_message: str | None = None


class ProviderWriteRequest(ApiModel):
    """Write-only provider configuration boundary."""

    kind: ProviderKind
    endpoint: str
    model: str
    api_key: str | None = Field(default=None, min_length=1, max_length=8192)
    auth_mode: ProviderAuthMode = "api_key"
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


class AIUsagePageResponse(ApiModel):
    """One bounded page of AI provider-attempt receipts."""

    items: list[AIUsageResponse]
    next_cursor: str | None = None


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


class DiffLineResponse(ApiModel):
    """One bounded line in a parsed diff hunk."""

    kind: DiffLineKind
    content: str
    old_line: int | None = None
    new_line: int | None = None


class DiffHunkResponse(ApiModel):
    """One reviewable unified-diff hunk."""

    id: str
    path: str
    old_start: int
    old_lines: int
    new_start: int
    new_lines: int
    header: str
    lines: list[DiffLineResponse] = Field(default_factory=list)


class ChangedFileResponse(ApiModel):
    """One changed file with bounded, structured diff evidence."""

    path: str
    status: Literal["added", "modified", "deleted", "renamed", "unknown"] = "unknown"
    additions: int = 0
    deletions: int = 0
    binary: bool = False
    truncated: bool = False
    hunks: list[DiffHunkResponse] = Field(default_factory=list)


class DependencyGraphNode(ApiModel):
    """One source file in the bounded, repository-local import graph."""

    id: str
    path: str
    language: DependencyLanguage
    changed: bool = False


class DependencyGraphEdge(ApiModel):
    """One statically resolved internal import relationship."""

    source: str
    target: str
    specifier: str
    kind: Literal["import", "re_export", "require"]
    language: DependencyLanguage
    line: int | None = None
    confidence: DependencyConfidence = "verified"


class DependencyGraphResponse(ApiModel):
    """Typed internal dependency evidence with explicit unresolved imports."""

    schema_version: int = 1
    nodes: list[DependencyGraphNode] = Field(default_factory=list)
    edges: list[DependencyGraphEdge] = Field(default_factory=list)
    unresolved_specifiers: list[str] = Field(default_factory=list)
    unsupported_files: list[str] = Field(default_factory=list)
    truncated: bool = False


class CoverageLineResponse(ApiModel):
    """One executable coverage line tied to the captured repository snapshot."""

    path: str
    line: int
    hits: int
    changed: bool = False


class CoverageOverlayResponse(ApiModel):
    """Per-line coverage evidence with explicit snapshot binding."""

    schema_version: int = 1
    report_path: str
    revision: str
    worktree_digest: str
    lines: list[CoverageLineResponse] = Field(default_factory=list)
    executable_lines: int = 0
    covered_lines: int = 0
    changed_lines: int = 0
    changed_lines_covered: int = 0
    truncated: bool = False


class ReviewContextResponse(ApiModel):
    """Revision and comparison facts displayed above the review workspace."""

    source: ReviewSource
    comparison_mode: ComparisonMode
    title: str | None = None
    pr_number: int | None = None
    url: str | None = None
    state: str | None = None
    base_ref: str | None = None
    head_ref: str | None = None
    base_revision: str
    head_revision: str
    additions: int = 0
    deletions: int = 0
    changed_file_count: int = 0
    truncated: bool = False


class ReviewLensResponse(ApiModel):
    """An evidence-backed review lens with an honest availability state."""

    id: str
    kind: str
    title: str
    state: ReviewLensState
    description: str
    data: dict[str, JsonValue] = Field(default_factory=dict)
    provenance_sources: list[str] = Field(default_factory=list)
    source_finding_ids: list[str] = Field(default_factory=list)
    truncated: bool = False
    reason: str | None = None


class ChecklistItemResponse(ApiModel):
    """One local review checklist item."""

    id: str
    label: str
    checked: bool = False
    source_finding_ids: list[str] = Field(default_factory=list)


class CommentDraftResponse(ApiModel):
    """Local-only comment draft anchored to revision-bound evidence."""

    id: str
    body: str
    path: str | None = None
    line: int | None = None
    end_line: int | None = None
    hunk_id: str | None = None
    finding_id: str | None = None
    stale: bool = False


class ReviewDraftResponse(ApiModel):
    """Versioned local authoring state; never a GitHub write."""

    review_id: str
    version: int
    summary_markdown: str = ""
    checklist: list[ChecklistItemResponse] = Field(default_factory=list)
    comments: list[CommentDraftResponse] = Field(default_factory=list)
    updated_at: str


class ReviewDraftPatchRequest(ApiModel):
    """Optimistically versioned local draft update."""

    version: int = Field(ge=0)
    summary_markdown: str = Field(default="", max_length=100_000)
    checklist: list[ChecklistItemResponse] = Field(default_factory=list, max_length=200)
    comments: list[CommentDraftResponse] = Field(default_factory=list, max_length=200)


class ReviewComparisonResponse(ApiModel):
    """Revision-to-revision finding delta for local review history."""

    review_id: str
    previous_review_id: str | None = None
    new_finding_ids: list[str] = Field(default_factory=list)
    fixed_finding_ids: list[str] = Field(default_factory=list)
    persistent_finding_ids: list[str] = Field(default_factory=list)
    reopened_finding_ids: list[str] = Field(default_factory=list)


class JobPageResponse(ApiModel):
    """One workspace-scoped page of persisted jobs."""

    items: list[JobResponse]
    next_cursor: str | None = None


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
    schema_version: int = 1
    context: ReviewContextResponse | None = None
    files: list[ChangedFileResponse] = Field(default_factory=list)
    lenses: list[ReviewLensResponse] = Field(default_factory=list)
    draft: ReviewDraftResponse | None = None


class FindingPatchRequest(ApiModel):
    """Allowed local finding-triage mutation."""

    status: Literal["open", "dismissed", "resolved", "reopened"]
    reason: str | None = Field(default=None, max_length=1000)


ReviewExportVariant = Literal["human", "evidence"]


class ReviewFileRequest(ApiModel):
    """Explicit review-file creation options."""

    save_to_workspace: bool = False
    variant: ReviewExportVariant = "human"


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
