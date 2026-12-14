"""Application entry point: builds the FastAPI app, loads settings and the model at startup.

Run locally:
    uvicorn app.main:app --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import router
from app.config import Settings, load_settings
from app.model_loader import ModelLoadError, load_model

logger = logging.getLogger("uvicorn.error")


def create_app(settings: Settings | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        # An invalid PRIORITY_THRESHOLD raises ConfigError here and stops startup.
        resolved = settings if settings is not None else load_settings()
        app.state.settings = resolved
        try:
            app.state.model = load_model(resolved.model_path)
            logger.info(
                "Istidrak ready | model_version=%s | priority_threshold=%s",
                app.state.model.version,
                resolved.priority_threshold,
            )
        except ModelLoadError as exc:
            app.state.model = None
            logger.warning("Istidrak started WITHOUT a model: %s", exc)
        yield

    app = FastAPI(
        title="Istidrak | استدراك",
        description="Triage recommendations for delayed and failed delivery reports.",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.include_router(router)
    return app


app = create_app()
