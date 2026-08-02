"""Release-version helper behavior tests."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

SCRIPT_PATH = Path(__file__).parents[2] / "scripts" / "release_version.py"


def write_pyproject(directory: Path, version: str) -> Path:
    """Create the smallest project manifest accepted by the release helper."""
    manifest = directory / "pyproject.toml"
    contents = f'[project]\nname = "review-studio"\nversion = "{version}"\n'
    _ = manifest.write_text(contents, encoding="utf-8")
    return manifest


def run_release(directory: Path, release: str, *options: str) -> subprocess.CompletedProcess[str]:
    """Run the release helper against an isolated temporary project."""
    return subprocess.run(
        [sys.executable, str(SCRIPT_PATH), release, "--no-lock", *options],
        cwd=directory,
        capture_output=True,
        check=False,
        text=True,
    )


def test_patch_release_updates_project_version(tmp_path: Path) -> None:
    """A patch release increments only the patch segment."""
    manifest = write_pyproject(tmp_path, "0.1.0")

    result = run_release(tmp_path, "patch")

    assert result.returncode == 0
    assert 'version = "0.1.1"' in manifest.read_text(encoding="utf-8")


def test_explicit_release_rejects_non_increasing_version(tmp_path: Path) -> None:
    """An explicit release must be newer than the current project version."""
    manifest = write_pyproject(tmp_path, "0.1.0")

    result = run_release(tmp_path, "0.1.0")

    assert result.returncode != 0
    assert 'version = "0.1.0"' in manifest.read_text(encoding="utf-8")


def test_dry_run_does_not_modify_project_version(tmp_path: Path) -> None:
    """A dry run reports the planned release without changing the manifest."""
    manifest = write_pyproject(tmp_path, "0.1.0")

    result = run_release(tmp_path, "minor", "--dry-run")

    assert result.returncode == 0
    assert 'version = "0.1.0"' in manifest.read_text(encoding="utf-8")
    assert "0.1.0 -> 0.2.0" in result.stdout
