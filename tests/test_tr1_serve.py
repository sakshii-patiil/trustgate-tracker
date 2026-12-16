"""TR-1.AC3 and TR-1.AC4: serve, /healthz and the production secret guard."""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from tracker import __version__
from tracker.app import create_app
from tracker.cli import app as cli_app
from tracker.config import (
    DEV_SECRET_KEY,
    ConfigError,
    Settings,
    check_production_settings,
    load_settings,
)

runner = CliRunner()
SEMVER = re.compile(r"^\d+\.\d+\.\d+(?:[-+.][0-9A-Za-z.-]+)?$")


@pytest.fixture
def captured_run(monkeypatch: pytest.MonkeyPatch) -> dict:
    calls: dict = {}

    def fake_run(application, host: str, port: int) -> None:
        calls.update(app=application, host=host, port=port)

    import uvicorn

    monkeypatch.setattr(uvicorn, "run", fake_run)
    return calls


# --- TR-1.AC3 --------------------------------------------------------------


@pytest.mark.ac("TR-1.AC3")
def test_tr1_ac3_healthz_mock_provider_without_key() -> None:
    client = TestClient(create_app(load_settings({})))
    response = client.get("/healthz")
    assert response.status_code == 200
    body = response.json()
    assert body == {"status": "ok", "version": __version__, "ai_provider": "mock"}
    assert SEMVER.match(body["version"])


@pytest.mark.ac("TR-1.AC3")
def test_tr1_ac3_healthz_claude_provider_with_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "placeholder-not-a-real-key")
    client = TestClient(create_app())
    assert client.get("/healthz").json()["ai_provider"] == "claude"


@pytest.mark.ac("TR-1.AC3")
def test_tr1_ac3_blank_api_key_means_mock() -> None:
    assert load_settings({"ANTHROPIC_API_KEY": "   "}).ai_provider == "mock"


@pytest.mark.ac("TR-1.AC3")
def test_tr1_ac3_serve_defaults_to_localhost_8000(captured_run: dict) -> None:
    result = runner.invoke(cli_app, ["serve"])
    assert result.exit_code == 0, result.output
    assert captured_run["host"] == "127.0.0.1"
    assert captured_run["port"] == 8000
    client = TestClient(captured_run["app"])
    assert client.get("/healthz").status_code == 200


@pytest.mark.ac("TR-1.AC3")
def test_tr1_ac3_serve_host_and_port_overridable(captured_run: dict) -> None:
    result = runner.invoke(cli_app, ["serve", "--host", "0.0.0.0", "--port", "9123"])  # noqa: S104
    assert result.exit_code == 0, result.output
    assert captured_run["host"] == "0.0.0.0"  # noqa: S104
    assert captured_run["port"] == 9123


# --- TR-1.AC4 --------------------------------------------------------------


@pytest.mark.ac("TR-1.AC4")
def test_tr1_ac4_guard_rejects_missing_secret_in_production() -> None:
    with pytest.raises(ConfigError, match="TRACKER_SECRET_KEY"):
        check_production_settings(load_settings({"TRACKER_ENV": "production"}))


@pytest.mark.ac("TR-1.AC4")
def test_tr1_ac4_guard_rejects_dev_default_secret_in_production() -> None:
    settings = load_settings({"TRACKER_ENV": "Production", "TRACKER_SECRET_KEY": DEV_SECRET_KEY})
    with pytest.raises(ConfigError, match="TRACKER_SECRET_KEY"):
        check_production_settings(settings)


@pytest.mark.ac("TR-1.AC4")
def test_tr1_ac4_guard_accepts_unique_secret_in_production() -> None:
    check_production_settings(
        Settings(env="production", secret_key="a-unique-value-for-this-test-only")
    )


@pytest.mark.ac("TR-1.AC4")
def test_tr1_ac4_guard_allows_dev_default_outside_production() -> None:
    settings = load_settings({})
    check_production_settings(settings)
    assert settings.effective_secret_key == DEV_SECRET_KEY


@pytest.mark.ac("TR-1.AC4")
@pytest.mark.parametrize("secret", [None, DEV_SECRET_KEY])
def test_tr1_ac4_serve_exits_nonzero_naming_variable(
    secret: str | None, monkeypatch: pytest.MonkeyPatch, captured_run: dict
) -> None:
    monkeypatch.setenv("TRACKER_ENV", "production")
    if secret is not None:
        monkeypatch.setenv("TRACKER_SECRET_KEY", secret)
    result = runner.invoke(cli_app, ["serve"])
    assert result.exit_code != 0
    assert "TRACKER_SECRET_KEY" in result.output
    assert captured_run == {}, "server must not start"


@pytest.mark.ac("TR-1.AC4")
def test_tr1_ac4_serve_starts_in_production_with_unique_secret(
    monkeypatch: pytest.MonkeyPatch, captured_run: dict
) -> None:
    monkeypatch.setenv("TRACKER_ENV", "production")
    monkeypatch.setenv("TRACKER_SECRET_KEY", "a-unique-value-for-this-test-only")
    result = runner.invoke(cli_app, ["serve"])
    assert result.exit_code == 0, result.output
    assert captured_run["port"] == 8000
