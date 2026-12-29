"""HTTP routes."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request

from api.auth import require_api_key
from api.schemas import AnalyzeRequest, AnalyzeResponse, Health, Version
from shona_nlp import Pipeline

router = APIRouter()
UNPROCESSABLE = 422


def get_pipeline(request: Request) -> Pipeline:
    """Return the pipeline built when the app started."""
    pipeline: Pipeline = request.app.state.pipeline
    return pipeline


@router.get("/healthz", response_model=Health, tags=["service"])
def healthz() -> dict[str, str]:
    """Report that the service is running."""
    return {"status": "ok"}


@router.get("/version", response_model=Version, tags=["service"])
def version(pipeline: Annotated[Pipeline, Depends(get_pipeline)]) -> dict[str, str]:
    """Report the code and data versions."""
    return {"model_version": pipeline.model_version, "data_version": pipeline.data_version}


@router.post(
    "/v1/analyze",
    response_model=AnalyzeResponse,
    dependencies=[Depends(require_api_key)],
    tags=["analysis"],
)
def analyze(
    body: AnalyzeRequest,
    request: Request,
    pipeline: Annotated[Pipeline, Depends(get_pipeline)],
) -> dict[str, Any]:
    """Return the sentiment of a piece of text."""
    limit: int = request.app.state.settings.max_text_chars
    if not body.text.strip():
        raise HTTPException(status_code=UNPROCESSABLE, detail="Text must not be empty.")
    if len(body.text) > limit:
        raise HTTPException(
            status_code=UNPROCESSABLE, detail=f"Text is longer than {limit} characters."
        )
    result = pipeline.analyze(body.text).to_dict()
    # Recorded for the request log. The text itself is never logged.
    request.state.analysis = {
        "label": result["sentiment"]["label"],
        "token_count": result["token_count"],
        "coverage": result["coverage"],
    }
    return result
