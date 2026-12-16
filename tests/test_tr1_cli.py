"""TR-1.AC1: CLI entry point and subcommands."""

from __future__ import annotations

import shutil
import subprocess
import sys

import pytest
from typer.testing import CliRunner

from tracker import __version__
from tracker.cli import app

runner = CliRunner()

REQUIRED_COMMANDS = ["init", "serve", "demo", "user", "token"]


@pytest.mark.ac("TR-1.AC1")
def test_tr1_ac1_help_lists_subcommands_and_exits_zero() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0, result.output
    for name in REQUIRED_COMMANDS:
        assert name in result.output


@pytest.mark.ac("TR-1.AC1")
def test_tr1_ac1_every_subcommand_has_one_line_help() -> None:
    import typer.main

    group = typer.main.get_command(app)
    for name in REQUIRED_COMMANDS:
        command = group.commands[name]
        short = command.get_short_help_str(limit=200)
        assert short.strip(), f"{name} has no help"
        assert "\n" not in short


@pytest.mark.ac("TR-1.AC1")
@pytest.mark.parametrize(
    ("command", "story"),
    [(["demo"], "TR-21"), (["user", "create"], "TR-2"), (["token", "--name", "x"], "TR-2")],
)
def test_tr1_ac1_later_story_stubs_exit_nonzero(command: list[str], story: str) -> None:
    result = runner.invoke(app, command)
    assert result.exit_code != 0
    assert f"not implemented yet ({story})" in result.output


@pytest.mark.ac("TR-1.AC1")
def test_tr1_ac1_no_args_shows_help() -> None:
    result = runner.invoke(app, [])
    assert "init" in result.output


@pytest.mark.ac("TR-1.AC1")
def test_tr1_ac1_version_flag() -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert __version__ in result.output


@pytest.mark.ac("TR-1.AC1")
def test_tr1_ac1_installed_console_script_help() -> None:
    exe = shutil.which("tracker")
    cmd = [exe, "--help"] if exe else [sys.executable, "-m", "tracker", "--help"]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr
    for name in REQUIRED_COMMANDS:
        assert name in proc.stdout
