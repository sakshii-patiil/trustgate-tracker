"""FastAPI application factory."""

from __future__ import annotations

from fastapi import FastAPI

from tracker import __version__
from tracker.config import Settings, load_settings


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    app = FastAPI(title="Tracker", version=__version__)
    app.state.settings = settings

    @app.get("/healthz", summary="Liveness check", tags=["meta"])
    def healthz() -> dict[str, str]:
        return {
            "status": "ok",
            "version": __version__,
            "ai_provider": settings.ai_provider,
        }

    return app
