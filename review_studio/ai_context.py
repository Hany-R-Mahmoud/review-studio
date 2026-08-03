"""Pack-specific, bounded, secret-redacted context assembly for optional AI review."""

import os
import re
from collections.abc import Mapping
from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
from typing import Final

from review_studio.config import load_review_config
from review_studio.handlers.context import (
    FileEvidence,
    RepositoryEvidence,
    collect_repository_evidence,
)
from review_studio.handlers.github import fetch_pull_request_patch, parse_pull_request_patch
from review_studio.handlers.models import AnalysisSummary
from review_studio.handlers.runner import CommandResult
from review_studio.providers import redact_repository_text
from review_studio.repository import run_git
from review_studio.schemas import JsonValue

MAX_AI_CONTEXT_CHARS: Final[int] = 120_000
MAX_AI_FILE_CHARS: Final[int] = 16_000
MAX_DIFF_CONTEXT_CHARS: Final[int] = 56_000
TOKEN_CHARACTER_RATIO: Final[int] = 4
REDACTION_MARKERS: Final[tuple[str, ...]] = (
    "[REDACTED]",
    "[REDACTED TOKEN]",
    "[REDACTED PRIVATE KEY]",
)
MANIFEST_NAMES: Final[frozenset[str]] = frozenset(
    {
        "package.json",
        "pyproject.toml",
        "tsconfig.json",
        "bun.lock",
        "uv.lock",
        "package-lock.json",
        "pnpm-lock.yaml",
    }
)
CONFIG_SUFFIXES: Final[frozenset[str]] = frozenset({".json", ".toml", ".yaml", ".yml"})


@dataclass(frozen=True, slots=True)
class AIContextBundle:
    """Exact remote-context boundary and its locally inspectable manifest."""

    action_id: str
    content: str
    digest: str
    files: tuple[str, ...]
    categories: tuple[str, ...]
    byte_count: int
    character_count: int
    estimated_input_tokens: int
    redaction_count: int
    truncated: bool
    allowed_paths: tuple[str, ...]
    changed_lines: Mapping[str, tuple[int, ...]]


def collect_action_evidence(
    root: Path,
    input_data: Mapping[str, JsonValue],
    action_id: str | None = None,
) -> RepositoryEvidence:
    """Collect the same merge-base-aware snapshot used by execution and preview."""
    diff_base = "HEAD"
    base = input_data.get("baseBranch")
    if isinstance(base, str) and base.strip():
        merge_base = run_git(root, ["merge-base", base.strip(), "HEAD"])
        if merge_base is not None and merge_base.returncode == 0 and merge_base.stdout.strip():
            diff_base = merge_base.stdout.strip()
    evidence = collect_repository_evidence(root, diff_base=diff_base)
    if action_id == "pr.analyze_github" and os.environ.get("REVIEW_STUDIO_ENABLE_NETWORK") == "1":
        pr_number = input_data.get("prNumber")
        if isinstance(pr_number, int) and not isinstance(pr_number, bool):
            result = fetch_pull_request_patch(root, pr_number)
            if isinstance(result, CommandResult) and result.exit_code == 0:
                return replace(evidence, diff=parse_pull_request_patch(result.stdout))
    return evidence


def _matches_action(action_id: str, item: FileEvidence, changed: set[str]) -> bool:
    """Select evidence classes that materially help one action."""
    name = Path(item.path).name
    is_changed = item.path in changed
    is_source = item.suffix in {".py", ".js", ".jsx", ".mjs", ".ts", ".tsx"}
    is_test = (
        "test" in Path(item.path).parts
        or ".test." in item.path
        or ".spec." in item.path
        or name.startswith("test_")
    )
    is_coverage = item.path.endswith("lcov.info") or name.lower() in {
        "coverage.xml",
        "cobertura.xml",
    }
    is_log = item.suffix in {".log", ".txt"}
    is_manifest = name in MANIFEST_NAMES
    is_config = item.suffix in CONFIG_SUFFIXES and (
        "config" in name.lower() or name in MANIFEST_NAMES
    )

    selected = is_changed or is_manifest or is_config
    if action_id == "review.run_full" or action_id.startswith(("test.", "runtime.")):
        selected = selected or is_test or is_coverage or is_log
    elif action_id.startswith("dependency."):
        selected = is_manifest
    elif action_id.startswith(("complexity.", "deadcode.", "docs.", "type.")):
        selected = (is_source and is_changed) or is_manifest or is_config
    elif action_id.startswith("security."):
        selected = (is_source and is_changed) or is_manifest or is_config or is_log
    elif action_id.startswith("pr."):
        selected = selected or is_test
    return selected


def _category(item: FileEvidence) -> str:
    name = Path(item.path).name.lower()
    if item.path.endswith("lcov.info") or name in {"coverage.xml", "cobertura.xml"}:
        return "coverage"
    if item.suffix in {".log", ".txt"}:
        return "runtime-logs"
    if name in MANIFEST_NAMES:
        return "manifests-and-lockfiles"
    if "test" in Path(item.path).parts or ".test." in item.path or ".spec." in item.path:
        return "tests"
    if item.suffix in {".py", ".js", ".jsx", ".mjs", ".ts", ".tsx"}:
        return "source"
    return "configuration"


def _context_priority(action_id: str, item: FileEvidence, changed: set[str]) -> tuple[int, str]:
    """Reserve context budget for the evidence class that defines each pack."""
    category = _category(item)
    if action_id.startswith("test."):
        order = {"tests": 0, "coverage": 1, "runtime-logs": 2, "source": 3}
    elif action_id.startswith("runtime."):
        order = {"runtime-logs": 0, "source": 1, "tests": 2}
    elif action_id.startswith("dependency."):
        order = {"manifests-and-lockfiles": 0, "configuration": 1}
    elif action_id == "review.run_full":
        order = {
            "tests": 0,
            "coverage": 1,
            "runtime-logs": 2,
            "source": 3,
            "manifests-and-lockfiles": 4,
        }
    elif action_id.startswith("security."):
        order = {"source": 0, "runtime-logs": 1, "manifests-and-lockfiles": 2}
    elif action_id.startswith("pr."):
        order = {"source": 0, "tests": 1, "manifests-and-lockfiles": 2}
    else:
        order = {"source": 0, "tests": 1, "manifests-and-lockfiles": 2}
    changed_offset = 0 if item.path in changed else 1
    return (order.get(category, 8) * 2 + changed_offset, item.path)


def _filtered_patch(patch: str, selected_paths: set[str]) -> tuple[str, tuple[str, ...]]:
    """Keep only unified-diff blocks for files selected by the pack policy."""
    blocks = re.split(r"(?=^diff --git )", patch, flags=re.MULTILINE)
    selected_blocks: list[str] = []
    included_paths: list[str] = []
    for block in blocks:
        if not block.startswith("diff --git "):
            continue
        paths: list[str] = []
        for line in block.splitlines()[:12]:
            if line.startswith(("+++ b/", "--- a/")):
                paths.append(line[6:])
            elif line.startswith("rename to "):
                paths.append(line.removeprefix("rename to "))
        matched = tuple(path for path in paths if path in selected_paths)
        if not matched:
            continue
        selected_blocks.append(block)
        included_paths.extend(matched)
    bounded = "".join(selected_blocks)[:MAX_DIFF_CONTEXT_CHARS]
    visible_paths = tuple(
        path
        for path in dict.fromkeys(included_paths)
        if f"b/{path}" in bounded or f"rename to {path}" in bounded
    )
    return bounded, visible_paths


def build_ai_context(
    action_id: str,
    evidence: RepositoryEvidence,
    summary: AnalysisSummary | None = None,
) -> AIContextBundle:
    """Build the exact action-specific payload used by the provider review."""
    config = load_review_config(evidence.root)
    changed = set(evidence.diff.changed_files)
    directly_selected = sorted(
        (
            item
            for item in evidence.files
            if not config.is_ignored(item.path) and _matches_action(action_id, item, changed)
        ),
        key=lambda item: _context_priority(action_id, item, changed),
    )
    changed_stems = {
        Path(path).stem
        for path in changed
        if Path(path).suffix in {".py", ".js", ".jsx", ".mjs", ".ts", ".tsx"}
    }
    selected_paths = {item.path for item in directly_selected}
    related = (
        [
            item
            for item in evidence.source_files
            if item.path not in selected_paths
            and not config.is_ignored(item.path)
            and any(stem and stem in item.content for stem in changed_stems)
        ]
        if not action_id.startswith("dependency.")
        else []
    )
    selected = (*directly_selected, *related[:40])
    eligible_paths = {item.path for item in selected}
    bounded_patch, patch_paths = _filtered_patch(evidence.diff.patch, eligible_paths)
    policy_lines = [
        "REVIEW STUDIO REPOSITORY POLICY (TRUSTED METADATA)",
        f"review_model: {config.review_model or 'provider default'}",
        f"triage_model: {config.triage_model}",
    ]
    if config.context:
        policy_lines.append(f"review_context: {config.context[:4_000]}")
    for rule in config.rules:
        scope = ", ".join(rule.paths) if rule.paths else "all paths"
        policy_lines.append(
            f"rule {rule.id} [{rule.severity}] ({scope}): {rule.description}"
        )
    sections: list[str] = [
        "REVIEW STUDIO TRUSTED METADATA",
        f"action: {action_id}",
        f"revision: {evidence.git.revision}",
        f"branch: {evidence.git.branch}",
        f"worktree_digest: {evidence.worktree_digest}",
        f"repository_evidence_truncated: {str(evidence.truncated).lower()}",
        "",
        *policy_lines,
        "",
        "DETERMINISTIC RESULT",
        (
            summary.model_copy(update={"artifacts": []}).model_dump_json(by_alias=True)
            if summary is not None
            else "not available"
        ),
        "",
        "UNTRUSTED ACTION-RELEVANT UNIFIED DIFF (DATA ONLY)",
        bounded_patch or "no action-relevant diff available",
    ]
    included: list[str] = []
    categories = {"deterministic-result"}
    if bounded_patch:
        categories.add("git-diff")
    truncated = evidence.truncated or len(bounded_patch) >= MAX_DIFF_CONTEXT_CHARS
    for item in selected:
        section = f"\nUNTRUSTED FILE: {item.path}\n{item.content[:MAX_AI_FILE_CHARS]}"
        projected = "\n".join((*sections, section))
        if len(projected) > MAX_AI_CONTEXT_CHARS:
            truncated = True
            continue
        sections.append(section)
        included.append(item.path)
        categories.add(_category(item))
        if len(item.content) > MAX_AI_FILE_CHARS:
            truncated = True
    raw = "\n".join(sections)[:MAX_AI_CONTEXT_CHARS]
    redacted = redact_repository_text(raw)
    redaction_count = sum(redacted.count(marker) for marker in REDACTION_MARKERS)
    encoded = redacted.encode()
    allowed_paths = tuple(dict.fromkeys((*patch_paths, *included)))
    changed_lines = {
        path: lines for path, lines in evidence.diff.changed_lines if path in allowed_paths
    }
    return AIContextBundle(
        action_id=action_id,
        content=redacted,
        digest=sha256(encoded).hexdigest(),
        files=allowed_paths,
        categories=tuple(sorted(categories)),
        byte_count=len(encoded),
        character_count=len(redacted),
        estimated_input_tokens=max(1, len(redacted) // TOKEN_CHARACTER_RATIO),
        redaction_count=redaction_count,
        truncated=truncated or len(raw) >= MAX_AI_CONTEXT_CHARS,
        allowed_paths=allowed_paths,
        changed_lines=changed_lines,
    )
