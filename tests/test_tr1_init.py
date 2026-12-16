"""TR-1.AC2: `tracker init` creates the database and applies migrations idempotently."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.engine import make_url
from typer.testing import CliRunner

from tracker.cli import app
from tracker.db import MIGRATIONS_DIR, current_revision, get_engine, init_db

runner = CliRunner()


def _head_revision() -> str:
    from alembic.script import ScriptDirectory

    from tracker.db import alembic_config

    return ScriptDirectory.from_config(alembic_config("sqlite://")).get_current_head()


@pytest.mark.ac("TR-1.AC2")
def test_tr1_ac2_init_creates_db_and_applies_migrations(
    db_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_path = Path(make_url(db_url).database)
    assert not db_path.exists()
    monkeypatch.setenv("TRACKER_DATABASE_URL", db_url)

    result = runner.invoke(app, ["init"])

    assert result.exit_code == 0, result.output
    assert db_path.exists()
    assert current_revision(db_url) == _head_revision()
    engine = get_engine(db_url)
    try:
        tables = set(inspect(engine).get_table_names())
    finally:
        engine.dispose()
    assert {"alembic_version", "tracker_meta"} <= tables


@pytest.mark.ac("TR-1.AC2")
def test_tr1_ac2_init_idempotent_without_data_loss(
    db_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("TRACKER_DATABASE_URL", db_url)
    assert runner.invoke(app, ["init"]).exit_code == 0

    engine = get_engine(db_url)
    try:
        with engine.begin() as conn:
            conn.execute(text("INSERT INTO tracker_meta (key, value) VALUES ('probe', 'keep-me')"))
    finally:
        engine.dispose()

    second = runner.invoke(app, ["init"])
    assert second.exit_code == 0, second.output

    engine = get_engine(db_url)
    try:
        with engine.connect() as conn:
            value = conn.execute(
                text("SELECT value FROM tracker_meta WHERE key = 'probe'")
            ).scalar_one()
    finally:
        engine.dispose()
    assert value == "keep-me"
    assert current_revision(db_url) == _head_revision()


@pytest.mark.ac("TR-1.AC2")
def test_tr1_ac2_default_database_url_is_tracker_db_in_cwd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["init"])
    assert result.exit_code == 0, result.output
    assert (tmp_path / "tracker.db").exists()
    assert "sqlite:///./tracker.db" in result.output


@pytest.mark.ac("TR-1.AC2")
def test_tr1_ac2_init_db_returns_head_and_migrations_packaged(db_url: str) -> None:
    assert (MIGRATIONS_DIR / "env.py").exists()
    assert init_db(db_url) == _head_revision()
    assert init_db(db_url) == _head_revision()


@pytest.mark.ac("TR-1.AC2")
def test_tr1_ac2_current_revision_none_before_init(db_url: str) -> None:
    assert current_revision(db_url) is None


@pytest.mark.ac("TR-1.AC2")
@pytest.mark.parametrize("bad_url", ["not a url", "nosuchdialect://localhost/db"])
def test_tr1_ac2_init_invalid_database_url_prints_short_error(
    bad_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("TRACKER_DATABASE_URL", bad_url)
    result = runner.invoke(app, ["init"])
    assert result.exit_code == 1
    assert "TRACKER_DATABASE_URL" in result.output
    assert "Traceback" not in result.output
