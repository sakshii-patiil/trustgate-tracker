"""Command line interface: ``tracker``."""

from __future__ import annotations

import typer

from tracker import __version__
from tracker.config import ConfigError, check_production_settings, load_settings

app = typer.Typer(
    name="tracker",
    help="Tracker: issue and test-management tracker.",
    no_args_is_help=True,
    add_completion=False,
)

_STUB_CONTEXT = {"allow_extra_args": True, "ignore_unknown_options": True}


def _not_implemented(story: str) -> None:
    typer.echo(f"not implemented yet ({story})", err=True)
    raise typer.Exit(code=2)


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"tracker {__version__}")
        raise typer.Exit()


@app.callback()
def _root(
    version: bool = typer.Option(
        False,
        "--version",
        help="Show the version and exit.",
        callback=_version_callback,
        is_eager=True,
    ),
) -> None:
    """Tracker: issue and test-management tracker."""


@app.command()
def init() -> None:
    """Create the database (TRACKER_DATABASE_URL) and apply all migrations."""
    from tracker.db import init_db

    settings = load_settings()
    revision = init_db(settings.database_url)
    typer.echo(f"Database ready at {settings.database_url} (schema revision {revision}).")


@app.command()
def serve(
    host: str = typer.Option("127.0.0.1", "--host", help="Interface to bind."),
    port: int = typer.Option(8000, "--port", help="Port to listen on."),
) -> None:
    """Run the web app and API (default http://127.0.0.1:8000)."""
    settings = load_settings()
    try:
        check_production_settings(settings)
    except ConfigError as exc:
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(code=1) from exc

    import uvicorn

    from tracker.app import create_app

    uvicorn.run(create_app(settings), host=host, port=port)


@app.command(context_settings=_STUB_CONTEXT)
def demo() -> None:
    """Seed and run the demo dataset. Not implemented yet (TR-21)."""
    _not_implemented("TR-21")


@app.command(context_settings=_STUB_CONTEXT)
def user() -> None:
    """Manage users and roles. Not implemented yet (TR-2)."""
    _not_implemented("TR-2")


@app.command(context_settings=_STUB_CONTEXT)
def token() -> None:
    """Manage API tokens. Not implemented yet (TR-2)."""
    _not_implemented("TR-2")


def main() -> None:  # pragma: no cover - thin entry point
    app()
