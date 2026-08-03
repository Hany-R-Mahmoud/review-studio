"""Contained, atomic local review artifacts."""

import os
import re
import tempfile
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from typing import Final
from uuid import uuid4

from review_studio.schemas import ArtifactResponse, ReviewSessionResponse

SAFE_NAME: Final[re.Pattern[str]] = re.compile(r"[^a-zA-Z0-9._-]+")
MAX_ARTIFACT_BYTES: Final[int] = 8 * 1024 * 1024


class ArtifactLimitError(ValueError):
    """Raised when a generated local artifact exceeds the safe size limit."""


def write_artifact(  # noqa: PLR0913
    root: Path,
    *,
    job_id: str,
    review_id: str | None,
    name: str,
    media_type: str,
    content: str,
) -> ArtifactResponse:
    """Write one bounded artifact atomically beneath the application data root."""
    encoded = content.encode("utf-8")
    if len(encoded) > MAX_ARTIFACT_BYTES:
        raise ArtifactLimitError
    safe_name = SAFE_NAME.sub("-", Path(name).name).strip(".-") or "artifact.txt"
    artifact_id = f"artifact-{uuid4().hex}"
    directory = (root / job_id).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    target = (directory / f"{artifact_id}-{safe_name}").resolve()
    _ = target.relative_to(root.resolve())
    descriptor, temporary_name = tempfile.mkstemp(prefix=".review-studio-", dir=directory)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            _ = handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        _ = Path(temporary_name).replace(target)
    except BaseException:
        _ = Path(temporary_name).unlink(missing_ok=True)
        raise
    return ArtifactResponse(
        id=artifact_id,
        job_id=job_id,
        review_id=review_id,
        name=safe_name,
        media_type=media_type,
        size_bytes=len(encoded),
        sha256=sha256(encoded).hexdigest(),
        storage_path=str(target),
        created_at=datetime.now(UTC).isoformat(),
    )


def render_review_markdown(review: ReviewSessionResponse) -> str:
    """Render an editable evidence-linked review file."""
    active = [
        finding for finding in review.findings if finding.status not in {"dismissed", "resolved"}
    ]
    lines = [
        "# Review Studio code review",
        "",
        f"Review: `{review.id}`",
        f"Revision: `{review.head_revision}`",
        f"Worktree fingerprint: `{review.worktree_digest}`",
        "",
        "## Summary",
        "",
        str(review.summary.get("overview", "No summary was produced.")),
        "",
        "- Completeness: " + str(review.summary.get("completeness", "unknown")),
        "- Open findings: " + str(len(active)),
        "",
        "## Findings",
        "",
    ]
    if not active:
        lines.append("No open findings. This is not proof that the change is risk-free.")
    for finding in active:
        payload = finding.payload
        location = str(payload.get("path") or "General review")
        if payload.get("line"):
            location = f"{location}:{payload['line']}"
        lines.extend(
            [
                (
                    "### "
                    f"[{str(payload.get('severity', 'info')).upper()}] "
                    f"{payload.get('title', 'Finding')}"
                ),
                "",
                f"- Evidence: `{location}`",
                f"- Confidence: {payload.get('confidence', 'unknown')}",
                f"- Verification: {payload.get('verificationState', 'unverified')}",
                f"- Rule: `{payload.get('ruleId', 'unspecified')}`",
                f"- Impact: {payload.get('impact', 'Review the linked evidence.')}",
                "",
                str(payload.get("explanation", "")),
                "",
                f"Recommendation: {payload.get('recommendation', 'Review the linked evidence.')}",
                "",
            ]
        )
        validation_hint = payload.get("validationHint")
        code_evidence = payload.get("codeSnippet") or payload.get("hunk")
        if validation_hint:
            lines.extend([f"Validation: {validation_hint}", ""])
        if code_evidence:
            lines.extend(["Code evidence:", "", "```text", str(code_evidence), "```", ""])
    lines.extend(
        [
            "## Known unknowns",
            "",
            f"Evidence completeness: `{review.summary.get('completeness', 'unknown')}`.",
            "AI-assisted findings remain unverified until deterministic evidence supports them.",
            "",
            "## Provenance",
            "",
            f"Generated locally by Review Studio from job `{review.job_id}`.",
        ]
    )
    provenance = review.summary.get("provenance")
    if isinstance(provenance, dict) and provenance.get("aiProvider"):
        lines.extend(
            [
                "",
                "## AI execution",
                "",
                f"Provider: `{provenance['aiProvider']}`",
                f"Model: `{provenance.get('aiModel', 'unknown')}`",
                (
                    "AI-assisted findings remain unverified until deterministic evidence "
                    "supports them."
                ),
            ]
        )
    return "\n".join(lines).rstrip() + "\n"


def save_workspace_copy(workspace_root: Path, review: ReviewSessionResponse, content: str) -> Path:
    """Write an explicitly requested review copy inside the selected workspace."""
    directory = (workspace_root / ".review-studio" / "reviews").resolve()
    _ = directory.relative_to(workspace_root.resolve())
    directory.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    target = directory / f"review-studio-review-{timestamp}-{review.head_revision[:7]}.md"
    _ = target.write_text(content, encoding="utf-8")
    return target
