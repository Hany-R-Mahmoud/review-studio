#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.13"
# dependencies = [
#     "typer>=0.16",
# ]
# ///

# ─── How to run ───
# 1. Install uv (if not installed):
#      curl -LsSf https://astral.sh/uv/install.sh | sh
# 2. Run directly (no venv, no pip install needed):
#      uv run scripts/release_version.py [patch|minor|major|X.Y.Z]
# 3. Or make executable and run:
#      chmod +x scripts/release_version.py && ./scripts/release_version.py patch
# ──────────────────

"""Bump the package version and regenerate its uv lockfile."""

from __future__ import annotations

import re
import shutil
import subprocess
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated

import typer

VERSION_PATTERN = re.compile(r"(?m)^(version\s*=\s*)([\"'])(?P<version>[^\"']+)([\"'])\s*$")
VERSION_NUMBER_PATTERN = re.compile(r"^(?P<major>\d+)\.(?P<minor>\d+)\.(?P<patch>\d+)$")


class ReleaseError(Exception):
    """A release plan cannot be applied safely."""


@dataclass(frozen=True, order=True, slots=True)
class ReleaseVersion:
    """A supported three-segment Review Studio release version."""

    major: int
    minor: int
    patch: int

    @classmethod
    def parse(cls, value: str) -> ReleaseVersion:
        """Parse a three-segment release version."""
        match = VERSION_NUMBER_PATTERN.fullmatch(value)
        if match is None:
            message = f"Unsupported version {value!r}; use MAJOR.MINOR.PATCH."
            raise ReleaseError(message)
        return cls(
            major=int(match["major"]),
            minor=int(match["minor"]),
            patch=int(match["patch"]),
        )

    def bumped(self, segment: str) -> ReleaseVersion:
        """Return the next patch, minor, or major version."""
        if segment == "patch":
            return ReleaseVersion(self.major, self.minor, self.patch + 1)
        if segment == "minor":
            return ReleaseVersion(self.major, self.minor + 1, 0)
        if segment == "major":
            return ReleaseVersion(self.major + 1, 0, 0)
        message = f"Unknown release segment {segment!r}; use patch, minor, major, or X.Y.Z."
        raise ReleaseError(message)

    def __str__(self) -> str:
        """Return the PEP 440-compatible numeric version."""
        return f"{self.major}.{self.minor}.{self.patch}"


def ensure_newer(current: ReleaseVersion, target: ReleaseVersion) -> None:
    """Reject a release that would reuse or move backward from the current version."""
    if target <= current:
        message = f"New version {target} must be greater than current version {current}."
        raise ReleaseError(message)


def find_project_root(start: Path) -> Path:
    """Find the nearest project directory containing pyproject.toml."""
    for directory in (start, *start.parents):
        if (directory / "pyproject.toml").is_file():
            return directory
    message = "Could not find pyproject.toml from the current directory."
    raise ReleaseError(message)


def read_project_version(manifest: Path) -> ReleaseVersion:
    """Read and parse the project version from pyproject.toml."""
    with manifest.open("rb") as manifest_file:
        project = tomllib.load(manifest_file).get("project", {})
    version = project.get("version")
    if not isinstance(version, str):
        message = "pyproject.toml must define [project].version as a string."
        raise ReleaseError(message)
    return ReleaseVersion.parse(version)


def replace_project_version(manifest: Path, version: ReleaseVersion) -> None:
    """Replace the manifest's project version while preserving its formatting."""
    contents = manifest.read_text(encoding="utf-8")
    updated, replacements = VERSION_PATTERN.subn(rf"\g<1>\g<2>{version}\g<4>", contents, count=1)
    if replacements != 1:
        message = "Could not locate exactly one project version line in pyproject.toml."
        raise ReleaseError(message)
    manifest.write_text(updated, encoding="utf-8")


def refresh_lockfile(project_root: Path) -> None:
    """Regenerate uv.lock from the updated project manifest."""
    uv = shutil.which("uv")
    if uv is None:
        message = "uv is required to update uv.lock; install uv or rerun with --no-lock."
        raise ReleaseError(message)
    result = subprocess.run(  # noqa: S603 — uv is resolved from PATH and receives fixed arguments.
        [uv, "lock"],
        cwd=project_root,
        capture_output=True,
        check=False,
        text=True,
    )
    if result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip() or "uv lock failed without output."
        raise ReleaseError(detail)


def apply_release(project_root: Path, target: ReleaseVersion, update_lock: bool) -> None:
    """Apply a release version and refresh its lockfile when requested."""
    manifest = project_root / "pyproject.toml"
    original_manifest = manifest.read_text(encoding="utf-8")
    lockfile = project_root / "uv.lock"
    original_lockfile = lockfile.read_bytes() if lockfile.exists() else None
    try:
        replace_project_version(manifest, target)
        if update_lock:
            refresh_lockfile(project_root)
    except ReleaseError:
        manifest.write_text(original_manifest, encoding="utf-8")
        if original_lockfile is not None:
            lockfile.write_bytes(original_lockfile)
        raise


def main(
    release: Annotated[
        str,
        typer.Argument(help="patch, minor, major, or an explicit MAJOR.MINOR.PATCH version."),
    ] = "patch",
    dry_run: Annotated[
        bool,
        typer.Option(help="Show the release plan without editing files."),
    ] = False,
    update_lock: Annotated[
        bool,
        typer.Option("--lock/--no-lock", help="Regenerate uv.lock after changing pyproject.toml."),
    ] = True,
) -> None:
    """Bump Review Studio's package version without committing or publishing."""
    try:
        project_root = find_project_root(Path.cwd())
        manifest = project_root / "pyproject.toml"
        current = read_project_version(manifest)
        target = (
            current.bumped(release)
            if release in {"patch", "minor", "major"}
            else ReleaseVersion.parse(release)
        )
        ensure_newer(current, target)
        typer.echo(f"Release plan: {current} -> {target}")
        if dry_run:
            typer.echo("Dry run: no files changed.")
            return
        apply_release(project_root, target, update_lock)
        typer.echo(f"Updated {manifest.relative_to(project_root)}.")
        if update_lock:
            typer.echo("Updated uv.lock.")
        typer.echo(
            "Review the diff, run the verification commands, then commit and publish manually."
        )
    except ReleaseError as error:
        typer.echo(f"Release stopped: {error}", err=True)
        raise typer.Exit(code=1) from error


if __name__ == "__main__":
    typer.run(main)
