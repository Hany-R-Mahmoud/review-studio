"""Review Studio command line boundary."""

import shutil
import socket
import subprocess
import webbrowser
from pathlib import Path
from threading import Timer
from typing import Annotated, Final

import typer
import uvicorn

from review_studio.api import create_app

LOOPBACK_HOST: Final[str] = "127.0.0.1"
DEFAULT_PORT: Final[int] = 3000
DEFAULT_WORKSPACE: Final[Path] = Path.cwd()
PORT_SEARCH_LIMIT: Final[int] = 20

app = typer.Typer(
    name="review-studio",
    help="Run the local Review Studio repository review dashboard.",
    add_completion=False,
    invoke_without_command=True,
    no_args_is_help=False,
)


@app.callback()
def serve(
    workspace: Annotated[
        Path,
        typer.Option(exists=True, file_okay=False, resolve_path=True, help="Repository root."),
    ] = DEFAULT_WORKSPACE,
    port: Annotated[
        int,
        typer.Option(min=1, max=65_535, help="Loopback HTTP port."),
    ] = DEFAULT_PORT,
    open_browser: Annotated[
        bool,
        typer.Option("--open/--no-open", help="Open the dashboard in the default browser."),
    ] = True,
) -> None:
    """Serve the dashboard and API on loopback only."""
    _ensure_dashboard()
    selected_port = _select_port(port)
    if selected_port != port:
        typer.echo(f"Port {port} is busy; using loopback port {selected_port}.")
    if open_browser:
        timer = Timer(
            0.8, webbrowser.open, args=(f"http://{LOOPBACK_HOST}:{selected_port}/overview",)
        )
        timer.daemon = True
        timer.start()
    uvicorn.run(
        create_app(workspace_root=workspace),
        host=LOOPBACK_HOST,
        port=selected_port,
        access_log=False,
    )


def _select_port(requested: int) -> int:
    """Choose the requested loopback port or the next available local port."""
    candidates = range(requested, min(65_535, requested + PORT_SEARCH_LIMIT) + 1)
    for candidate in candidates:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            try:
                probe.bind((LOOPBACK_HOST, candidate))
            except OSError:
                continue
            return candidate
    message = "No available loopback port was found."
    raise RuntimeError(message)


def _ensure_dashboard() -> None:
    """Build a stale editable-checkout dashboard before serving it."""
    package_root = Path(__file__).resolve().parent
    if (package_root / "static").is_dir():
        return
    source_root = package_root.parent
    package_json = source_root / "package.json"
    dashboard = source_root / "build" / "dashboard"
    if not package_json.is_file():
        if dashboard.is_dir():
            return
        message = (
            "The packaged dashboard is missing; reinstall Review Studio or build the checkout."
        )
        raise RuntimeError(message)
    source_files = [package_json, source_root / "vite.config.ts"]
    source_files.extend((source_root / "src").rglob("*"))
    newest_source = max(
        (path.stat().st_mtime for path in source_files if path.is_file()),
        default=0.0,
    )
    entrypoint = dashboard / "index.html"
    if entrypoint.is_file() and entrypoint.stat().st_mtime >= newest_source:
        return
    bun = shutil.which("bun")
    if bun is None:
        message = "Bun is required to build the editable dashboard before launching Review Studio."
        raise RuntimeError(message)
    result = subprocess.run([bun, "run", "build"], cwd=source_root, check=False)  # noqa: S603
    if result.returncode != 0 or not entrypoint.is_file():
        message = "The dashboard build failed; Review Studio was not started."
        raise RuntimeError(message)
