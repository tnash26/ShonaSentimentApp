"""Sentiment analysis for Shona and mixed Shona-English text.

Importing this package does no work: data is loaded the first time
:func:`analyze` is called, or when a :class:`Pipeline` is built.
"""

from __future__ import annotations

from functools import lru_cache

from shona_nlp._version import __version__
from shona_nlp.pipeline import Analysis, Pipeline

__all__ = ["Analysis", "Pipeline", "__version__", "analyze"]


@lru_cache(maxsize=1)
def _default_pipeline() -> Pipeline:
    return Pipeline.default()


def analyze(text: str) -> Analysis:
    """Analyze ``text`` with the packaged lexicon."""
    return _default_pipeline().analyze(text)
