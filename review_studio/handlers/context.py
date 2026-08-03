"""Bounded repository evidence collection for live handlers."""

import tomllib
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Final, Protocol

from pydantic import TypeAdapter, ValidationError

from review_studio.repository import (
    GENERATED_DIRECTORIES,
    GitSnapshot,
    inspect_git,
    run_git,
    worktree_fingerprint,
)
from review_studio.schemas import JsonValue

IGNORED_DIRECTORIES: Final[frozenset[str]] = frozenset(
    GENERATED_DIRECTORIES
)
TEXT_SUFFIXES: Final[frozenset[str]] = frozenset(
    {
        ".c",
        ".cpp",
        ".css",
        ".go",
        ".html",
        ".info",
        ".java",
        ".js",
        ".json",
        ".jsx",
        ".lock",
        ".log",
        ".md",
        ".mjs",
        ".py",
        ".rs",
        ".toml",
        ".ts",
        ".tsx",
        ".txt",
        ".xml",
        ".yaml",
        ".yml",
    }
)
SOURCE_SUFFIXES: Final[frozenset[str]] = frozenset(
    {".c", ".cpp", ".go", ".java", ".js", ".jsx", ".mjs", ".py", ".rs", ".ts", ".tsx"}
)
MAX_FILES: Final[int] = 2_000
MAX_FILE_BYTES: Final[int] = 256_000
MAX_TOTAL_BYTES: Final[int] = 8_000_000
MAX_PATCH_CHARS: Final[int] = 512_000
NUMSTAT_FIELD_COUNT: Final[int] = 3


@dataclass(frozen=True, slots=True)
class FileEvidence:
    """One bounded UTF-8 repository file."""

    path: str
    suffix: str
    content: str
    size_bytes: int


@dataclass(frozen=True, slots=True)
class DiffEvidence:
    """Bounded Git diff statistics."""

    changed_files: tuple[str, ...]
    additions: int
    deletions: int
    patch: str
    changed_lines: tuple[tuple[str, tuple[int, ...]], ...]
    file_stats: tuple[tuple[str, int, int], ...] = ()


@dataclass(frozen=True, slots=True)
class CheckDefinition:
    """One repository-owned allowlisted check command."""

    id: str
    label: str
    argv: tuple[str, ...]
    source: str


@dataclass(frozen=True, slots=True)
class RepositoryEvidence:
    """Repository facts reused by deterministic handlers."""

    root: Path
    git: GitSnapshot
    diff: DiffEvidence
    files: tuple[FileEvidence, ...]
    checks: tuple[CheckDefinition, ...]
    truncated: bool
    worktree_digest: str

    @property
    def source_files(self) -> tuple[FileEvidence, ...]:
        """Return supported source files."""
        return tuple(item for item in self.files if item.suffix in SOURCE_SUFFIXES)

    @property
    def test_files(self) -> tuple[FileEvidence, ...]:
        """Return files that follow common test naming conventions."""
        return tuple(
            item
            for item in self.files
            if "test" in Path(item.path).parts
            or ".test." in item.path
            or ".spec." in item.path
            or Path(item.path).name.startswith("test_")
        )


def _read_package_checks(root: Path) -> tuple[CheckDefinition, ...]:
    package_path = root / "package.json"
    if not package_path.is_file():
        return ()
    try:
        payload = TypeAdapter(dict[str, JsonValue]).validate_json(
            package_path.read_text(encoding="utf-8")
        )
    except (OSError, UnicodeDecodeError, ValidationError):
        return ()
    scripts = payload.get("scripts")
    if not isinstance(scripts, dict):
        return ()
    allowed_names = ("check", "lint", "test", "typecheck", "build")
    return tuple(
        CheckDefinition(
            id=f"package.{name}",
            label=f"package.json {name}",
            argv=("bun", "run", name),
            source="package.json",
        )
        for name in allowed_names
        if isinstance(scripts.get(name), str)
    )


def _read_python_checks(root: Path) -> tuple[CheckDefinition, ...]:
    """Discover declared Python tools without executing project configuration."""
    path = root / "pyproject.toml"
    if not path.is_file():
        return ()
    try:
        raw = path.read_text(encoding="utf-8")
        _ = tomllib.loads(raw)
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        return ()
    # Use the validated source text for capability discovery. This avoids
    # treating tomllib's intentionally dynamic values as trusted executable
    # configuration while still recognizing dependencies and tool sections.
    declared = raw
    checks: list[CheckDefinition] = []
    if "ruff" in declared:
        checks.append(
            CheckDefinition(
                id="python.ruff",
                label="pyproject.toml Ruff",
                argv=("uv", "run", "ruff", "check", "."),
                source="pyproject.toml",
            )
        )
    if "basedpyright" in declared or "pyright" in declared:
        checks.append(
            CheckDefinition(
                id="python.pyright",
                label="pyproject.toml Python type check",
                argv=("uv", "run", "basedpyright"),
                source="pyproject.toml",
            )
        )
    if "mypy" in declared:
        checks.append(
            CheckDefinition(
                id="python.mypy",
                label="pyproject.toml mypy",
                argv=("uv", "run", "mypy", "."),
                source="pyproject.toml",
            )
        )
    return tuple(checks)


def _read_files(root: Path) -> tuple[tuple[FileEvidence, ...], bool]:
    evidence: list[FileEvidence] = []
    total_bytes = 0
    truncated = False
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if any(part in IGNORED_DIRECTORIES for part in relative.parts):
            continue
        if path.is_symlink() or not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        try:
            size = path.stat().st_size
        except OSError:
            continue
        if (
            size > MAX_FILE_BYTES
            or total_bytes + size > MAX_TOTAL_BYTES
            or len(evidence) >= MAX_FILES
        ):
            truncated = True
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        evidence.append(
            FileEvidence(
                path=relative.as_posix(),
                suffix=path.suffix.lower(),
                content=content,
                size_bytes=size,
            )
        )
        total_bytes += size
    return tuple(evidence), truncated


def _read_diff(  # noqa: C901, PLR0912, PLR0915 - one bounded normalization transaction
    root: Path, snapshot: GitSnapshot, diff_base: str
) -> DiffEvidence:
    if not snapshot.is_git:
        return DiffEvidence(changed_files=(), additions=0, deletions=0, patch="", changed_lines=())
    result = run_git(root, ["diff", "--numstat", diff_base])
    if result is None or result.returncode != 0:
        return DiffEvidence(
            changed_files=snapshot.changed_files,
            additions=0,
            deletions=0,
            patch="",
            changed_lines=(),
        )
    additions = 0
    deletions = 0
    paths: list[str] = []
    file_stats: dict[str, list[int]] = {}
    for line in result.stdout.splitlines():
        parts = line.split("\t", maxsplit=2)
        if len(parts) != NUMSTAT_FIELD_COUNT:
            continue
        added, removed, changed_path = parts
        paths.append(changed_path)
        added_count = int(added) if added.isdigit() else 0
        removed_count = int(removed) if removed.isdigit() else 0
        additions += added_count
        deletions += removed_count
        file_stats[changed_path] = [added_count, removed_count]
    names_result = run_git(root, ["diff", "--name-only", diff_base])
    diff_names = names_result.stdout.splitlines() if names_result is not None else []
    changed_files = tuple(dict.fromkeys((*diff_names, *paths, *snapshot.changed_files)))
    patch_result = run_git(root, ["diff", "--no-ext-diff", "--unified=3", diff_base])
    patch = patch_result.stdout if patch_result is not None and patch_result.returncode == 0 else ""
    tracked = set(diff_names)
    for relative in changed_files:
        candidate = root / relative
        if relative in tracked or not candidate.is_file() or candidate.is_symlink():
            continue
        try:
            content = candidate.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        added_lines = content.splitlines()
        file_stats[relative] = [len(added_lines), 0]
        additions += len(added_lines)
        header = (
            f"\ndiff --git a/{relative} b/{relative}\nnew file mode 100644\n"
            f"--- /dev/null\n+++ b/{relative}\n@@ -0,0 +1,{len(added_lines)} @@\n"
        )
        patch += header + "\n".join(f"+{line}" for line in added_lines) + "\n"
    patch = patch[:MAX_PATCH_CHARS]
    current_path = ""
    current_line = 0
    changed_line_map: dict[str, list[int]] = {}
    for patch_line in patch.splitlines():
        if patch_line.startswith("+++ b/"):
            current_path = patch_line[6:]
            _ = changed_line_map.setdefault(current_path, [])
            continue
        if patch_line.startswith("@@"):
            marker = patch_line.split("+")[-1].split(" ")[0]
            start = marker.split(",")[0]
            current_line = int(start) if start.isdigit() else 0
            continue
        if not current_path or patch_line.startswith("---"):
            continue
        if patch_line.startswith("+"):
            changed_line_map[current_path].append(current_line)
            current_line += 1
        elif not patch_line.startswith("-"):
            current_line += 1
    return DiffEvidence(
        changed_files=changed_files,
        additions=additions,
        deletions=deletions,
        patch=patch,
        changed_lines=tuple(
            (path, tuple(lines)) for path, lines in sorted(changed_line_map.items())
        ),
        file_stats=tuple(
            (path, counts[0], counts[1]) for path, counts in sorted(file_stats.items())
        ),
    )


def collect_repository_evidence(root: Path, *, diff_base: str = "HEAD") -> RepositoryEvidence:
    """Collect bounded source, Git, and approved-check evidence."""
    resolved = root.resolve(strict=True)
    snapshot = inspect_git(resolved)
    files, truncated = _read_files(resolved)
    package_checks = _read_package_checks(resolved)
    python_checks = _read_python_checks(resolved)
    return RepositoryEvidence(
        root=resolved,
        git=snapshot,
        diff=_read_diff(resolved, snapshot, diff_base),
        files=files,
        checks=(*package_checks, *python_checks),
        truncated=truncated,
        worktree_digest=worktree_fingerprint(resolved, snapshot),
    )


class EvidenceRequest(Protocol):
    """Structural input needed to reuse a repository evidence snapshot."""

    @property
    def workspace_root(self) -> Path:
        """Return the selected repository root."""
        ...

    @property
    def evidence(self) -> RepositoryEvidence | None:
        """Return an orchestrator-owned snapshot when available."""
        ...


def evidence_for(request: EvidenceRequest) -> RepositoryEvidence:
    """Reuse a canonical review snapshot when the orchestrator supplies one."""
    return request.evidence or collect_repository_evidence(request.workspace_root)


def scope_evidence_to_changed_files(evidence: RepositoryEvidence) -> RepositoryEvidence:
    """Limit source-oriented analysis to changed files while retaining Git facts."""
    changed = set(evidence.diff.changed_files)
    if not changed:
        return evidence
    return replace(evidence, files=tuple(item for item in evidence.files if item.path in changed))
