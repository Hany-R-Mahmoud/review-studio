"""Bounded fixed-argument execution for repository-owned checks."""

import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Final

from review_studio.handlers.context import CheckDefinition

OUTPUT_LIMIT: Final[int] = 64_000
COMMAND_TIMEOUT_SECONDS: Final[int] = 120
CAPTURE_GROUP_COUNT: Final[int] = 2
SECRET_PATTERNS: Final[tuple[re.Pattern[str], ...]] = (
    re.compile(r"(?i)(authorization\s*[:=]\s*)([^\s]+)"),
    re.compile(r"(?i)((?:token|password|secret|api[_-]?key)\s*[:=]\s*)([^\s]+)"),
    re.compile(r"(?:ghp|github_pat|sk)-[A-Za-z0-9_-]{16,}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
)


@dataclass(frozen=True, slots=True)
class CommandResult:
    """Bounded output and provenance from one approved command."""

    check_id: str
    argv: tuple[str, ...]
    exit_code: int
    stdout: str
    stderr: str
    output_digest: str
    truncated: bool


@dataclass(frozen=True, slots=True)
class CommandUnavailable:
    """An approved command whose executable is unavailable."""

    check_id: str
    executable: str


@dataclass(frozen=True, slots=True)
class CommandTimedOut:
    """An approved command that exceeded its fixed timeout."""

    check_id: str
    timeout_seconds: int


type CommandOutcome = CommandResult | CommandUnavailable | CommandTimedOut


def redact_output(value: str) -> str:
    """Mask common credential forms before persistence."""
    redacted = value
    for pattern in SECRET_PATTERNS:
        if pattern.groups >= CAPTURE_GROUP_COUNT:
            redacted = pattern.sub(r"\1[REDACTED]", redacted)
        else:
            redacted = pattern.sub("[REDACTED]", redacted)
    return redacted


def run_check(root: Path, check: CheckDefinition) -> CommandOutcome:
    """Run one registry-approved command without invoking a shell."""
    executable = shutil.which(check.argv[0])
    if executable is None:
        return CommandUnavailable(check_id=check.id, executable=check.argv[0])
    environment = {
        key: value
        for key in ("HOME", "LANG", "LC_ALL", "PATH", "TMPDIR")
        if (value := os.environ.get(key)) is not None
    }
    try:
        completed = subprocess.run(  # noqa: S603 - executable and argv come from registry discovery.
            [executable, *check.argv[1:]],
            cwd=root,
            env=environment,
            check=False,
            capture_output=True,
            text=True,
            timeout=COMMAND_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return CommandTimedOut(check_id=check.id, timeout_seconds=COMMAND_TIMEOUT_SECONDS)
    combined = f"{completed.stdout}\n{completed.stderr}"
    truncated = len(combined) > OUTPUT_LIMIT
    stdout = redact_output(completed.stdout[:OUTPUT_LIMIT])
    remaining = max(0, OUTPUT_LIMIT - len(completed.stdout))
    stderr = redact_output(completed.stderr[:remaining])
    return CommandResult(
        check_id=check.id,
        argv=check.argv,
        exit_code=completed.returncode,
        stdout=stdout,
        stderr=stderr,
        output_digest=sha256(combined.encode()).hexdigest(),
        truncated=truncated,
    )
