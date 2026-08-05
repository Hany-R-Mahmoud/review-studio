"""Safe local repository inspection."""

import shutil
import subprocess
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from typing import Final

from review_studio.registry import list_actions
from review_studio.schemas import HandlerAvailability, WorkspaceResponse

MANIFEST_NAMES: Final[frozenset[str]] = frozenset(
    {
        "Cargo.toml",
        "go.mod",
        "package.json",
        "pyproject.toml",
        "requirements.txt",
        "tsconfig.json",
    }
)
GIT_TIMEOUT_SECONDS: Final[int] = 10
STATUS_PREFIX_LENGTH: Final[int] = 3
MAX_UNTRACKED_HASH_BYTES: Final[int] = 8 * 1024 * 1024
REVIEW_ARTIFACT_PARTS: Final[int] = 2
GENERATED_DIRECTORIES: Final[frozenset[str]] = frozenset(
    {
        ".cache",
        ".git",
        ".next",
        ".nuxt",
        ".parcel-cache",
        ".svelte-kit",
        ".turbo",
        ".venv",
        ".vercel",
        "__pycache__",
        "build",
        "dist",
        "node_modules",
        "out",
    }
)


def is_generated_repository_path(relative: str) -> bool:
    """Return whether a path is generated output rather than reviewable source."""
    return any(part in GENERATED_DIRECTORIES for part in Path(relative).parts)


def is_review_artifact_path(relative: str) -> bool:
    """Return whether a path is a Review Studio output copy."""
    parts = Path(relative).parts
    return len(parts) >= REVIEW_ARTIFACT_PARTS and parts[:REVIEW_ARTIFACT_PARTS] == (
        ".review-studio",
        "reviews",
    )


@dataclass(frozen=True, slots=True)
class GitSnapshot:
    """Git facts used by workspace and job contracts."""

    is_git: bool
    branch: str
    revision: str
    dirty: bool
    changed_files: tuple[str, ...]
    default_base_branch: str | None = None


def worktree_fingerprint(root: Path, snapshot: GitSnapshot | None = None) -> str:
    """Hash committed, index, working-tree, and untracked repository state."""
    current = snapshot or inspect_git(root)
    digest = sha256()
    digest.update(current.revision.encode())
    for arguments in (
        ["diff", "--binary", "HEAD"],
        ["diff", "--binary", "--cached", "HEAD"],
    ):
        result = run_git(root, arguments)
        if result is not None:
            digest.update(result.stdout.encode(errors="replace"))

    untracked = run_git(root, ["ls-files", "--others", "--exclude-standard", "-z"])
    if untracked is not None and untracked.returncode == 0:
        for relative in sorted(path for path in untracked.stdout.split("\0") if path):
            if is_generated_repository_path(relative) or is_review_artifact_path(relative):
                continue
            digest.update(relative.encode(errors="replace"))
            candidate = (root / relative).resolve()
            try:
                _ = candidate.relative_to(root.resolve())
                size = candidate.stat().st_size
                digest.update(str(size).encode())
                with candidate.open("rb") as handle:
                    digest.update(handle.read(MAX_UNTRACKED_HASH_BYTES))
            except (OSError, ValueError):
                digest.update(b"unreadable")
    return digest.hexdigest()


def run_git(root: Path, arguments: list[str]) -> subprocess.CompletedProcess[str] | None:
    """Run Git with argument arrays and a bounded timeout."""
    executable = shutil.which("git")
    if executable is None:
        return None
    try:
        return subprocess.run(  # noqa: S603 - fixed executable and args; no shell.
            [executable, "-C", str(root), *arguments],
            check=False,
            capture_output=True,
            text=True,
            timeout=GIT_TIMEOUT_SECONDS,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None


def inspect_git(root: Path) -> GitSnapshot:
    """Read current Git facts without invoking a shell."""
    revision_result = run_git(root, ["rev-parse", "HEAD"])
    if revision_result is None or revision_result.returncode != 0:
        return GitSnapshot(
            is_git=False,
            branch="",
            revision="",
            dirty=False,
            changed_files=(),
            default_base_branch=None,
        )

    branch_result = run_git(root, ["branch", "--show-current"])
    status_result = run_git(root, ["status", "--porcelain=v1", "-z"])
    branch = branch_result.stdout.strip() if branch_result is not None else ""
    remote_head_result = run_git(
        root,
        ["symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD"],
    )
    remote_head = (
        remote_head_result.stdout.strip()
        if remote_head_result and remote_head_result.returncode == 0
        else ""
    )
    default_base_branch = remote_head.removeprefix("origin/") or None
    if default_base_branch is None:
        configured_default_result = run_git(root, ["config", "--get", "init.defaultBranch"])
        configured_default = (
            configured_default_result.stdout.strip()
            if configured_default_result and configured_default_result.returncode == 0
            else ""
        )
        candidates = tuple(
            candidate
            for candidate in (configured_default, "main", "master", "trunk", "develop")
            if candidate
        )
        for candidate in candidates:
            candidate_result = run_git(
                root,
                ["show-ref", "--verify", "--quiet", f"refs/heads/{candidate}"],
            )
            if candidate_result is not None and candidate_result.returncode == 0:
                default_base_branch = candidate
                break
    entries = status_result.stdout.split("\0") if status_result is not None else []
    changed_files: list[str] = []
    entry_index = 0
    while entry_index < len(entries):
        entry = entries[entry_index]
        entry_index += 1
        if len(entry) <= STATUS_PREFIX_LENGTH:
            continue
        status = entry[:2]
        relative = entry[STATUS_PREFIX_LENGTH:]
        if not is_generated_repository_path(relative) and not is_review_artifact_path(relative):
            changed_files.append(relative)
        if "R" in status or "C" in status:
            entry_index += 1
    return GitSnapshot(
        is_git=True,
        branch=branch or "detached",
        revision=revision_result.stdout.strip(),
        dirty=bool(changed_files),
        changed_files=tuple(changed_files),
        default_base_branch=default_base_branch,
    )


def inspect_workspace(root: Path) -> WorkspaceResponse:
    """Build the public workspace contract from local facts."""
    resolved_root = root.resolve(strict=True)
    snapshot = inspect_git(resolved_root)
    manifests = sorted(path.name for path in resolved_root.iterdir() if path.name in MANIFEST_NAMES)
    availability: dict[str, HandlerAvailability] = {
        action.id: action.handler_status for action in list_actions(resolved_root)
    }
    path_hash = sha256(str(resolved_root).encode()).hexdigest()
    revision = snapshot.revision
    return WorkspaceResponse(
        id=f"ws-{path_hash[:12]}",
        path_hash=path_hash,
        display_path=str(resolved_root),
        repository_root=str(resolved_root),
        repository_name=resolved_root.name,
        branch=snapshot.branch,
        revision=revision,
        short_revision=revision[:7],
        dirty=snapshot.dirty,
        worktree_digest=worktree_fingerprint(resolved_root, snapshot),
        is_git=snapshot.is_git,
        last_opened=datetime.now(UTC).isoformat(),
        manifests=manifests,
        handler_availability=availability,
        default_base_branch=snapshot.default_base_branch,
        changed_file_count=len(snapshot.changed_files),
    )
