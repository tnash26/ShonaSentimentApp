"""Refuse oversized request bodies before they are read into memory."""

from __future__ import annotations

from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

TOO_LARGE = 413
# One character of text can take 12 bytes in JSON (an escaped surrogate pair).
BYTES_PER_CHAR = 12
ENVELOPE_BYTES = 1024


def max_body_bytes(max_text_chars: int) -> int:
    """Largest request body that could hold a text of ``max_text_chars``."""
    return max_text_chars * BYTES_PER_CHAR + ENVELOPE_BYTES


class BodyLimitMiddleware:
    """Reject a request whose body is larger than ``max_bytes`` with 413.

    The declared ``Content-Length`` is checked first, so an honest oversized
    request is refused without reading it. Bytes are also counted as they
    arrive, which stops a chunked body, or one that understates its length.
    This runs before authentication and before the JSON is parsed, so it
    bounds what an unauthenticated caller can make the service hold.
    """

    def __init__(self, app: ASGIApp, max_bytes: int) -> None:
        self._app = app
        self._max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return

        declared = dict(scope["headers"]).get(b"content-length")
        if declared is not None and self._declares_too_much(declared):
            response = JSONResponse({"detail": self._detail()}, status_code=TOO_LARGE)
            await response(scope, receive, send)
            return

        received = 0

        async def counting_receive() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self._max_bytes:
                    # FastAPI re-raises this from its body reader as a 413 response.
                    raise HTTPException(status_code=TOO_LARGE, detail=self._detail())
            return message

        await self._app(scope, counting_receive, send)

    def _declares_too_much(self, declared: bytes) -> bool:
        try:
            return int(declared) > self._max_bytes
        except ValueError:
            return True

    def _detail(self) -> str:
        return f"Request body is larger than {self._max_bytes} bytes."
