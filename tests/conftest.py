from __future__ import annotations

import sys
from pathlib import Path

import pytest

from tracker.config import SUPPORTED_ENV_VARS

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))


@pytest.fixture(autouse=True)
def clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Tests never see the developer's real Tracker config or API keys."""
    for name in SUPPORTED_ENV_VARS:
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def db_url(tmp_path: Path) -> str:
    return f"sqlite:///{(tmp_path / 'data' / 'tracker.db').as_posix()}"


@pytest.fixture
def repo_root() -> Path:
    return ROOT
