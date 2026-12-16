"""Configuration loaded from environment variables.

Every variable listed in ``SUPPORTED_ENV_VARS`` must be documented in ``.env.example``
(a test enforces this).
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass

DEFAULT_ENV = "development"
DEFAULT_DATABASE_URL = "sqlite:///./tracker.db"
# Documented development default. Never valid when TRACKER_ENV=production.
DEV_SECRET_KEY = "dev-insecure-secret-key-change-me"  # noqa: S105

SUPPORTED_ENV_VARS: tuple[str, ...] = (
    "TRACKER_ENV",
    "TRACKER_DATABASE_URL",
    "TRACKER_SECRET_KEY",
    "ANTHROPIC_API_KEY",
)


class ConfigError(Exception):
    """Raised when the configuration is not safe or not valid."""


@dataclass(frozen=True)
class Settings:
    env: str = DEFAULT_ENV
    database_url: str = DEFAULT_DATABASE_URL
    secret_key: str | None = None
    anthropic_api_key: str | None = None

    @property
    def is_production(self) -> bool:
        return self.env.strip().lower() == "production"

    @property
    def ai_provider(self) -> str:
        """``claude`` when an Anthropic API key is configured, otherwise the offline ``mock``."""
        return "claude" if self.anthropic_api_key else "mock"

    @property
    def effective_secret_key(self) -> str:
        return self.secret_key or DEV_SECRET_KEY


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None


def load_settings(environ: Mapping[str, str] | None = None) -> Settings:
    """Build settings from ``environ`` (defaults to ``os.environ``)."""
    env = os.environ if environ is None else environ
    return Settings(
        env=_clean(env.get("TRACKER_ENV")) or DEFAULT_ENV,
        database_url=_clean(env.get("TRACKER_DATABASE_URL")) or DEFAULT_DATABASE_URL,
        secret_key=_clean(env.get("TRACKER_SECRET_KEY")),
        anthropic_api_key=_clean(env.get("ANTHROPIC_API_KEY")),
    )


def check_production_settings(settings: Settings) -> None:
    """Refuse unsafe production configuration.

    Raises ``ConfigError`` naming ``TRACKER_SECRET_KEY`` when ``TRACKER_ENV=production``
    and the secret key is unset or equal to the documented development default.
    """
    if not settings.is_production:
        return
    if settings.secret_key is None:
        raise ConfigError(
            "TRACKER_SECRET_KEY is not set. It is required when TRACKER_ENV=production."
        )
    if settings.secret_key == DEV_SECRET_KEY:
        raise ConfigError(
            "TRACKER_SECRET_KEY is set to the development default. "
            "Set a unique random value when TRACKER_ENV=production."
        )
