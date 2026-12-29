"""Runtime settings, read from environment variables."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass

DEFAULT_MAX_TEXT_CHARS = 5000


@dataclass(frozen=True, slots=True)
class Settings:
    """Configuration for one running API process.

    ``api_keys`` comes from ``SHONA_API_KEYS`` (comma-separated). With no keys
    configured every call to a protected route is refused.
    """

    api_keys: frozenset[str] = frozenset()
    max_text_chars: int = DEFAULT_MAX_TEXT_CHARS
    docs_enabled: bool = True
    log_level: str = "INFO"

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> Settings:
        """Build settings from ``env`` (defaults to the process environment)."""
        env = os.environ if env is None else env
        keys = frozenset(key.strip() for key in env.get("SHONA_API_KEYS", "").split(","))
        return cls(
            api_keys=keys - {""},
            max_text_chars=int(env.get("SHONA_MAX_TEXT_CHARS", DEFAULT_MAX_TEXT_CHARS)),
            docs_enabled=env.get("SHONA_DOCS_ENABLED", "1").lower() not in {"0", "false", "no"},
            log_level=env.get("SHONA_LOG_LEVEL", "INFO").upper(),
        )
