"""Split text into word tokens."""

from __future__ import annotations

import re

from shona_nlp.preprocessing import normalize

# A token is a run of letters or digits. An apostrophe or hyphen is kept only
# between two such runs, so "n'anga" and "self-confident" stay whole while
# surrounding punctuation is dropped.
_TOKEN = re.compile(r"[^\W_]+(?:['-][^\W_]+)*")
_APOSTROPHES = str.maketrans({"\u2019": "'", "\u2018": "'", "\u02bc": "'"})


def tokenize(text: str) -> list[str]:
    """Return the normalized word tokens of ``text``, in order."""
    return _TOKEN.findall(normalize(text).translate(_APOSTROPHES))
