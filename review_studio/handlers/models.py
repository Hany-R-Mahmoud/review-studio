"""Typed contracts shared by live action handlers."""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Literal, Protocol

from pydantic import Field

from review_studio.schemas import ApiModel, JsonScalar, JsonValue

if TYPE_CHECKING:
    from review_studio.handlers.context import RepositoryEvidence

type Completeness = Literal["complete", "partial", "unknown"]
type FindingSeverity = Literal["critical", "high", "medium", "low", "info"]
type FindingConfidence = Literal["verified", "inferred", "unknown"]
type VerificationState = Literal["verified", "unverified", "unknown"]
type FindingStatus = Literal["open", "dismissed", "resolved", "reopened"]


class ArtifactEvidence(ApiModel):
    """Artifact metadata emitted by a handler."""

    id: str
    name: str
    media_type: str
    size_bytes: int
    sha256: str
    storage_path: str
    provenance: str
    incomplete: bool = False


class FindingEvidence(ApiModel):
    """One normalized evidence-linked finding."""

    id: str
    severity: FindingSeverity
    category: str
    title: str
    explanation: str
    path: str | None = None
    line: int | None = None
    end_line: int | None = None
    code_snippet: str | None = None
    hunk: str | None = None
    symbol: str | None = None
    confidence: FindingConfidence
    verification_state: VerificationState = "unverified"
    impact: str = "Review the linked evidence before merging."
    recommendation: str
    tool: str = "review-studio"
    rule_id: str | None = None
    status: FindingStatus = "open"


class AnalysisProvenance(ApiModel):
    """Origin and completeness of one handler result."""

    handler: str
    workspace: str
    revision: str
    sources: list[str]
    network_used: bool = False
    ai_provider: str | None = None
    ai_model: str | None = None
    worktree_digest: str | None = None


class AnalysisSummary(ApiModel):
    """Normalized action result rendered by the dashboard."""

    schema_version: int = 2
    action_id: str
    overview: str
    completeness: Completeness
    metrics: dict[str, JsonScalar]
    findings: list[FindingEvidence]
    outputs: list[str]
    artifacts: list[ArtifactEvidence] = Field(default_factory=list)
    review_session_id: str | None = None
    provenance: AnalysisProvenance


@dataclass(frozen=True, slots=True)
class AnalysisDetails:
    """Handler-authored content before provenance is attached."""

    overview: str
    metrics: Mapping[str, JsonScalar]
    findings: tuple[FindingEvidence, ...] = ()
    outputs: tuple[str, ...] = ()
    artifacts: tuple[ArtifactEvidence, ...] = ()
    sources: tuple[str, ...] = ()
    completeness: Completeness = "complete"
    network_used: bool = False


@dataclass(frozen=True, slots=True)
class FindingDetails:
    """Human-readable fields used to construct one stable finding."""

    path: str
    title: str
    explanation: str
    category: str
    severity: FindingSeverity = "info"
    confidence: FindingConfidence = "inferred"
    recommendation: str = "Review the linked evidence."
    line: int | None = None
    end_line: int | None = None
    code_snippet: str | None = None
    hunk: str | None = None
    symbol: str | None = None
    verification_state: VerificationState = "unverified"
    impact: str = "Review the linked evidence before merging."
    tool: str = "review-studio"
    rule_id: str | None = None


@dataclass(frozen=True, slots=True)
class ProviderRuntime:
    """Credential-bearing provider state kept inside the backend process."""

    id: str
    kind: Literal["openai", "anthropic", "openai_compatible"]
    endpoint: str
    model: str
    api_key: str


@dataclass(frozen=True, slots=True)
class ActionRequest:
    """Validated job input bound to one local workspace."""

    action_id: str
    workspace_root: Path
    input_data: Mapping[str, JsonValue]
    artifact_root: Path | None = None
    provider: ProviderRuntime | None = None
    job_id: str | None = None
    evidence: "RepositoryEvidence | None" = None


@dataclass(frozen=True, slots=True)
class HandlerSucceeded:
    """A completed live handler result."""

    summary: AnalysisSummary
    messages: tuple[str, ...]
    exit_code: int = 0


@dataclass(frozen=True, slots=True)
class HandlerBlocked:
    """A real handler that cannot run for a precise prerequisite."""

    code: str
    message: str
    messages: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class HandlerFailed:
    """A handler that executed but returned a failed result."""

    code: str
    message: str
    messages: tuple[str, ...]
    exit_code: int
    summary: AnalysisSummary | None = None


type HandlerOutcome = HandlerSucceeded | HandlerBlocked | HandlerFailed


class ActionHandler(Protocol):
    """Contract implemented by every allowlisted local handler."""

    def __call__(self, request: ActionRequest) -> HandlerOutcome:
        """Execute one validated request."""
        ...
