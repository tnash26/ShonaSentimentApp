"""FastAPI application. Run with ``uvicorn api.main:app``."""

from __future__ import annotations

import re
import time
import uuid
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response

from api.limits import BodyLimitMiddleware, max_body_bytes
from api.log import configure
from api.routes import router
from api.settings import Settings
from shona_nlp import Pipeline

_SAFE_REQUEST_ID = re.compile(r"[A-Za-z0-9._-]{1,64}")


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the application. Tests pass their own settings."""
    settings = settings or Settings.from_env()
    logger = configure(settings.log_level)
    pipeline = Pipeline.default()

    app = FastAPI(
        title="Shona Sentiment API",
        version=pipeline.model_version,
        docs_url="/docs" if settings.docs_enabled else None,
        redoc_url=None,
        openapi_url="/openapi.json" if settings.docs_enabled else None,
    )
    app.state.settings = settings
    app.state.pipeline = pipeline
    app.include_router(router)
    # Added before the logging middleware so that refusals are still logged.
    app.add_middleware(BodyLimitMiddleware, max_bytes=max_body_bytes(settings.max_text_chars))

    if not settings.api_keys:
        logger.warning("no API keys configured; /v1/analyze will refuse every request")

    @app.middleware("http")
    async def log_request(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        supplied = request.headers.get("x-request-id", "")
        request_id = supplied if _SAFE_REQUEST_ID.fullmatch(supplied) else uuid.uuid4().hex
        started = time.perf_counter()
        response = await call_next(request)
        fields: dict[str, object] = {
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "status": response.status_code,
            "duration_ms": round((time.perf_counter() - started) * 1000, 2),
        }
        fields.update(getattr(request.state, "analysis", {}))
        logger.info("request", extra={"fields": fields})
        response.headers["X-Request-ID"] = request_id
        return response

    return app


app = create_app()
