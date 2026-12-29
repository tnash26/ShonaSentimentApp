"""Text normalization shared by the tokenizer and the lexicon loader.

Lexicon terms and input text must pass through the same function, otherwise a
term stored one way can never match text written another way.
"""

from __future__ import annotations

import unicodedata


def normalize(text: str) -> str:
    """Return ``text`` case-folded, NFC-normalized and with whitespace collapsed.

    The result is a fixed point: ``normalize(normalize(x)) == normalize(x)``.
    Case folding can produce a string that is no longer NFC, so the two steps
    repeat until nothing changes.
    """
    text = " ".join(text.split())
    previous = None
    while previous != text:
        previous = text
        text = unicodedata.normalize("NFC", text).casefold()
    return text
