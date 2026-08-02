"""Optional TypeScript compiler-AST analysis using the workspace toolchain."""

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import ClassVar, Final

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from review_studio.handlers.context import RepositoryEvidence

ANALYZER_TIMEOUT_SECONDS: Final[int] = 15
MAX_ANALYZER_FILES: Final[int] = 250
MAX_ANALYZER_OUTPUT_BYTES: Final[int] = 2 * 1024 * 1024
ANALYSIS_CACHE_LIMIT: Final[int] = 8
_CACHE_LOCK = Lock()
_CACHE: dict[tuple[str, str], "TypeScriptAnalysis"] = {}


class _SymbolPayload(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)

    name: str
    kind: str
    line: int = Field(ge=1)
    complexity: int = Field(ge=1)
    exported: bool
    documented: bool
    references: int = Field(ge=0)


class _TypeEscapePayload(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)

    kind: str
    line: int = Field(ge=1)


class _FilePayload(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)

    path: str
    diagnostics: list[str]
    type_escapes: list[_TypeEscapePayload] = Field(alias="typeEscapes")
    symbols: list[_SymbolPayload]


class _AnalysisPayload(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)

    files: list[_FilePayload]


@dataclass(frozen=True, slots=True)
class TypeScriptSymbol:
    """One compiler-parsed TypeScript/JavaScript declaration."""

    path: str
    name: str
    kind: str
    line: int
    complexity: int
    exported: bool
    documented: bool
    references: int


@dataclass(frozen=True, slots=True)
class TypeScriptAnalysis:
    """Bounded compiler-AST result or an explicit capability gap."""

    symbols: tuple[TypeScriptSymbol, ...]
    type_escapes: tuple[tuple[str, int, str], ...]
    diagnostics: tuple[str, ...]
    available: bool
    reason: str | None = None


def analyze_typescript(evidence: RepositoryEvidence) -> TypeScriptAnalysis:
    """Parse supported files with the workspace TypeScript compiler without executing source."""
    cache_key = (str(evidence.root), evidence.worktree_digest)
    with _CACHE_LOCK:
        cached = _CACHE.get(cache_key)
    if cached is not None:
        return cached
    paths = tuple(
        item.path
        for item in evidence.source_files
        if item.suffix in {".js", ".jsx", ".mjs", ".ts", ".tsx"}
    )[:MAX_ANALYZER_FILES]
    if not paths:
        result = TypeScriptAnalysis(
            symbols=(), type_escapes=(), diagnostics=(), available=True
        )
        with _CACHE_LOCK:
            _CACHE[cache_key] = result
        return result
    analyzer = Path(__file__).with_name("ts_analyzer.mjs")
    try:
        completed = subprocess.run(  # noqa: S603 - fixed analyzer and bounded paths.
            ["bun", str(analyzer), *paths],  # noqa: S607 - executable capability is checked.
            cwd=evidence.root,
            check=False,
            capture_output=True,
            timeout=ANALYZER_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired):
        return TypeScriptAnalysis(
            symbols=(),
            type_escapes=(),
            diagnostics=(),
            available=False,
            reason="Bun or the workspace TypeScript compiler is unavailable.",
        )
    if completed.returncode != 0 or len(completed.stdout) > MAX_ANALYZER_OUTPUT_BYTES:
        return TypeScriptAnalysis(
            symbols=(),
            type_escapes=(),
            diagnostics=(),
            available=False,
            reason="The workspace TypeScript compiler-AST analyzer could not complete safely.",
        )
    try:
        payload = _AnalysisPayload.model_validate(json.loads(completed.stdout))
    except (json.JSONDecodeError, UnicodeDecodeError, ValidationError):
        return TypeScriptAnalysis(
            symbols=(),
            type_escapes=(),
            diagnostics=(),
            available=False,
            reason="The TypeScript compiler-AST analyzer returned malformed output.",
        )
    symbols = tuple(
        TypeScriptSymbol(
            path=file.path,
            name=symbol.name,
            kind=symbol.kind,
            line=symbol.line,
            complexity=symbol.complexity,
            exported=symbol.exported,
            documented=symbol.documented,
            references=symbol.references,
        )
        for file in payload.files
        for symbol in file.symbols
    )
    diagnostics = tuple(
        f"{file.path}: {diagnostic}"
        for file in payload.files
        for diagnostic in file.diagnostics
    )
    type_escapes = tuple(
        (file.path, escape.line, escape.kind)
        for file in payload.files
        for escape in file.type_escapes
    )
    result = TypeScriptAnalysis(
        symbols=symbols,
        type_escapes=type_escapes,
        diagnostics=diagnostics,
        available=True,
    )
    with _CACHE_LOCK:
        if len(_CACHE) >= ANALYSIS_CACHE_LIMIT:
            _ = _CACHE.pop(next(iter(_CACHE)))
        _CACHE[cache_key] = result
    return result
