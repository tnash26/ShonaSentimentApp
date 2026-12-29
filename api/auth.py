"""API-key check for protected routes."""

from __future__ import annotations

import secrets
from typing import Annotated

from fastapi import Header, HTTPException, Request, status

from api.settings import Settings


def require_api_key(
    request: Request,
    x_api_key: Annotated[str | None, Header()] = None,
) -> None:
    """Refuse the request unless ``X-API-Key`` matches a configured key."""
    settings: Settings = request.app.state.settings
    supplied = (x_api_key or "").encode()
    # Compare against every key so timing does not reveal which one matched.
    matched = [secrets.compare_digest(supplied, key.encode()) for key in settings.api_keys]
    if not any(matched):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid API key.",
            headers={"WWW-Authenticate": "ApiKey"},
        )
