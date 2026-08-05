"""Bounded repository evidence collection for live handlers."""

import posixpath
import re
import tomllib
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Final, Literal, Protocol, cast

from pydantic import TypeAdapter, ValidationError

from review_studio.repository import (
    GENERATED_DIRECTORIES,
    GitSnapshot,
    inspect_git,
    run_git,
    worktree_fingerprint,
)
from review_studio.schemas import (
    ChangedFileResponse,
    DependencyGraphEdge,
    DependencyGraphNode,
    DependencyGraphResponse,
    DiffHunkResponse,
    DiffLineResponse,
    JsonValue,
)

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
MAX_DEPENDENCY_NODES: Final[int] = 2_000
MAX_DEPENDENCY_EDGES: Final[int] = 5_000
NUMSTAT_FIELD_COUNT: Final[int] = 3
HUNK_HEADER = re.compile(
    r"^@@ -(?P<old_start>\d+)(?:,(?P<old_lines>\d+))? \+(?P<new_start>\d+)(?:,(?P<new_lines>\d+))? @@(?P<context>.*)$"  # noqa: E501
)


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
    root: Path,
    snapshot: GitSnapshot,
    diff_base: str,
    diff_mode: str = "base_branch",
) -> DiffEvidence:
    if not snapshot.is_git:
        return DiffEvidence(changed_files=(), additions=0, deletions=0, patch="", changed_lines=())
    diff_arguments = ["diff"]
    if diff_mode == "staged":
        diff_arguments.append("--cached")
    diff_arguments.append("--numstat")
    if diff_mode not in {"staged", "unstaged"}:
        diff_arguments.append(diff_base)
    result = run_git(root, diff_arguments)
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
    names_arguments = ["diff"]
    if diff_mode == "staged":
        names_arguments.append("--cached")
    names_arguments.append("--name-only")
    if diff_mode not in {"staged", "unstaged"}:
        names_arguments.append(diff_base)
    names_result = run_git(root, names_arguments)
    diff_names = names_result.stdout.splitlines() if names_result is not None else []
    changed_files = tuple(dict.fromkeys((*diff_names, *paths, *snapshot.changed_files)))
    patch_arguments = ["diff"]
    if diff_mode == "staged":
        patch_arguments.append("--cached")
    patch_arguments.extend(["--no-ext-diff", "--unified=3"])
    if diff_mode not in {"staged", "unstaged"}:
        patch_arguments.append(diff_base)
    patch_result = run_git(root, patch_arguments)
    patch = patch_result.stdout if patch_result is not None and patch_result.returncode == 0 else ""
    tracked = set(diff_names)
    for relative in changed_files:
        if diff_mode == "staged":
            continue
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


def _diff_status(
    path: str, patch: str
) -> Literal["added", "modified", "deleted", "renamed", "unknown"]:
    """Infer a conservative file status from bounded Git headers."""
    marker = f"diff --git a/{path} b/{path}"
    start = patch.find(marker)
    section = patch[start:] if start >= 0 else ""
    next_marker = section.find("\ndiff --git ", len(marker))
    if next_marker >= 0:
        section = section[:next_marker]
    if "new file mode" in section or "--- /dev/null" in section:
        return "added"
    if "deleted file mode" in section or "+++ /dev/null" in section:
        return "deleted"
    if "similarity index" in section or "rename from" in section:
        return "renamed"
    return "modified" if section else "unknown"


def _parse_diff_hunks(  # noqa: C901, PLR0912 - bounded parser keeps malformed input contained
    path: str, patch: str
) -> tuple[DiffHunkResponse, ...]:
    """Parse only unified hunks; malformed or oversized sections stay unavailable."""
    marker = f"diff --git a/{path} b/{path}"
    start = patch.find(marker)
    if start < 0:
        return ()
    section = patch[start:]
    next_marker = section.find("\ndiff --git ", len(marker))
    if next_marker >= 0:
        section = section[:next_marker]
    hunks: list[DiffHunkResponse] = []
    current: dict[str, object] | None = None
    current_lines: list[DiffLineResponse] = []
    old_line = 0
    new_line = 0
    for raw in section.splitlines():
        match = HUNK_HEADER.match(raw)
        if match:
            if current is not None:
                hunks.append(DiffHunkResponse.model_validate(current))
            old_line = int(match.group("old_start"))
            new_line = int(match.group("new_start"))
            old_lines = int(match.group("old_lines") or "1")
            new_lines = int(match.group("new_lines") or "1")
            current_lines = []
            current = {
                "id": f"{path}:{len(hunks) + 1}",
                "path": path,
                "oldStart": old_line,
                "oldLines": old_lines,
                "newStart": new_line,
                "newLines": new_lines,
                "header": raw,
                "lines": current_lines,
            }
            continue
        if current is None or raw.startswith(("---", "+++")):
            continue
        if raw.startswith("\\ No newline"):
            continue
        kind = "context"
        content = raw
        if raw.startswith("+"):
            kind = "added"
            content = raw[1:]
        elif raw.startswith("-"):
            kind = "removed"
            content = raw[1:]
        elif raw.startswith(" "):
            content = raw[1:]
        elif raw:
            continue
        current_lines.append(
            DiffLineResponse(
                kind=kind,
                content=content,
                old_line=None if kind == "added" else old_line,
                new_line=None if kind == "removed" else new_line,
            )
        )
        if kind != "added":
            old_line += 1
        if kind != "removed":
            new_line += 1
    if current is not None:
        hunks.append(DiffHunkResponse.model_validate(current))
    return tuple(hunks)


def build_changed_files(evidence: DiffEvidence) -> tuple[ChangedFileResponse, ...]:
    """Expose bounded diff evidence as stable file/hunk contracts."""
    stats = {path: (added, removed) for path, added, removed in evidence.file_stats}
    return tuple(
        ChangedFileResponse(
            path=path,
            status=_diff_status(path, evidence.patch),
            additions=stats.get(path, (0, 0))[0],
            deletions=stats.get(path, (0, 0))[1],
            binary=False,
            truncated=len(evidence.patch) >= MAX_PATCH_CHARS,
            hunks=list(_parse_diff_hunks(path, evidence.patch)),
        )
        for path in evidence.changed_files
    )


def _source_language(path: str) -> Literal["python", "javascript", "typescript"] | None:
    suffix = Path(path).suffix.lower()
    if suffix == ".py":
        return "python"
    if suffix in {".ts", ".tsx"}:
        return "typescript"
    if suffix in {".js", ".jsx", ".mjs"}:
        return "javascript"
    return None


def _python_module(path: str) -> str:
    pure = Path(path).with_suffix("")
    if pure.name == "__init__":
        pure = pure.parent
    return ".".join(part for part in pure.parts if part not in {"", "."})


def _resolve_python_import(
    source: str,
    specifier: str,
    modules: dict[str, str],
    top_level_modules: set[str],
) -> str | None:
    if specifier.startswith("."):
        level = len(specifier) - len(specifier.lstrip("."))
        remainder = specifier[level:]
        source_module = _python_module(source)
        source_parts = source_module.split(".")
        package_parts = source_parts if Path(source).name == "__init__.py" else source_parts[:-1]
        base = package_parts[: max(0, len(package_parts) - level + 1)]
        module = ".".join((*base, remainder)) if remainder else ".".join(base)
    else:
        module = specifier
        if module.split(".", 1)[0] not in top_level_modules:
            return None
    return modules.get(module) or modules.get(module.rsplit(".", 1)[0])


def _resolve_javascript_import(source: str, specifier: str, files: set[str]) -> str | None:
    if not specifier.startswith("."):
        return None
    base = posixpath.normpath(posixpath.join(posixpath.dirname(source), specifier))
    suffixes = ("", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".json")
    candidates = [f"{base}{suffix}" for suffix in suffixes]
    candidates.extend(f"{base}/index{suffix}" for suffix in suffixes[1:-1])
    return next((candidate for candidate in candidates if candidate in files), None)


def _import_specifiers(
    language: Literal["python", "javascript", "typescript"], content: str
) -> tuple[tuple[str, str, int], ...]:
    imports: list[tuple[str, str, int]] = []
    for line_number, raw in enumerate(content.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith(("#", "//", "/*", "*")):
            continue
        if language == "python":
            from_match = re.match(r"from\s+([.\w]+)\s+import\s+([.\w]+)", line)
            if from_match:
                base = from_match.group(1)
                imported = from_match.group(2)
                separator = "" if base.startswith(".") else "."
                imports.append(
                    (f"{base}{separator}{imported}", "import", line_number)
                )
                continue
            import_match = re.match(r"import\s+(.+)$", line)
            if import_match:
                for item in import_match.group(1).split(","):
                    specifier = item.strip().split(" as ", 1)[0].strip()
                    if re.fullmatch(r"[.\w]+", specifier):
                        imports.append((specifier, "import", line_number))
            continue
        for match in re.finditer(
            r"(?:\bfrom\s+|\bimport\s*\(|\brequire\s*\(|\bimport\s+)[\"']([^\"']+)[\"']",
            line,
        ):
            kind = "require" if "require" in match.group(0) else "import"
            if "export" in line and "from" in match.group(0):
                kind = "re_export"
            imports.append((match.group(1), kind, line_number))
    return tuple(imports)


def build_dependency_graph(evidence: RepositoryEvidence) -> DependencyGraphResponse:
    """Build a bounded internal Python/JS/TS import graph from repository text."""
    source_files = tuple(
        item for item in evidence.files if _source_language(item.path) is not None
    )
    changed = set(evidence.diff.changed_files)
    files = {item.path for item in source_files}
    modules = {
        _python_module(item.path): item.path for item in source_files if item.suffix == ".py"
    }
    top_level_modules = {module.split(".", 1)[0] for module in modules}
    nodes = [
        DependencyGraphNode(
            id=f"file:{item.path}",
            path=item.path,
            language=_source_language(item.path) or "python",
            changed=item.path in changed,
        )
        for item in source_files[:MAX_DEPENDENCY_NODES]
    ]
    edges: list[DependencyGraphEdge] = []
    unresolved: set[str] = set()
    for item in source_files[:MAX_DEPENDENCY_NODES]:
        language = _source_language(item.path)
        if language is None:
            continue
        for specifier, kind, line in _import_specifiers(language, item.content):
            target = (
                _resolve_python_import(item.path, specifier, modules, top_level_modules)
                if language == "python"
                else _resolve_javascript_import(item.path, specifier, files)
            )
            if target is None:
                if specifier.startswith(".") or (
                    language == "python" and specifier.split(".", 1)[0] in top_level_modules
                ):
                    unresolved.add(specifier)
                continue
            if len(edges) >= MAX_DEPENDENCY_EDGES:
                break
            edges.append(
                DependencyGraphEdge(
                    source=f"file:{item.path}",
                    target=f"file:{target}",
                    specifier=specifier,
                    kind=cast("Literal['import', 're_export', 'require']", kind),
                    language=language,
                    line=line,
                )
            )
    unsupported = sorted(
        path for path in changed if _source_language(path) is None and Path(path).suffix
    )
    return DependencyGraphResponse(
        nodes=nodes,
        edges=edges,
        unresolved_specifiers=sorted(unresolved),
        unsupported_files=unsupported,
        truncated=(
            evidence.truncated
            or len(source_files) > MAX_DEPENDENCY_NODES
            or len(edges) >= MAX_DEPENDENCY_EDGES
        ),
    )


def collect_repository_evidence(
    root: Path, *, diff_base: str = "HEAD", diff_mode: str = "base_branch"
) -> RepositoryEvidence:
    """Collect bounded source, Git, and approved-check evidence."""
    resolved = root.resolve(strict=True)
    snapshot = inspect_git(resolved)
    files, truncated = _read_files(resolved)
    package_checks = _read_package_checks(resolved)
    python_checks = _read_python_checks(resolved)
    return RepositoryEvidence(
        root=resolved,
        git=snapshot,
        diff=_read_diff(resolved, snapshot, diff_base, diff_mode),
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
