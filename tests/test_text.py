"""Normalization and tokenization."""

from __future__ import annotations

import re

from hypothesis import given
from hypothesis import strategies as st

from shona_nlp.preprocessing import normalize
from shona_nlp.tokenizer import tokenize

_WORD_CHARACTERS = re.compile(r"[^\W_]")


def test_normalize_lowercases_and_collapses_whitespace() -> None:
    assert normalize("  Ndafara \t ZVIKURU\n") == "ndafara zvikuru"


def test_normalize_composes_accents() -> None:
    assert normalize("nai\u0308ve") == "na\u00efve"


@given(st.text())
def test_normalize_is_idempotent(text: str) -> None:
    once = normalize(text)
    assert normalize(once) == once


def test_tokenize_drops_punctuation_between_words() -> None:
    assert tokenize("Kufara, kutenda! (zvakanaka)") == ["kufara", "kutenda", "zvakanaka"]


def test_tokenize_does_not_glue_words_across_punctuation() -> None:
    # The original code deleted punctuation, turning "kufara,kutenda" into one unknown word.
    assert tokenize("kufara,kutenda") == ["kufara", "kutenda"]


def test_tokenize_keeps_inner_apostrophes_and_hyphens() -> None:
    assert tokenize("N\u2019anga self-confident -bata 'here'") == [
        "n'anga",
        "self-confident",
        "bata",
        "here",
    ]


def test_tokenize_empty_text() -> None:
    assert tokenize("") == []
    assert tokenize(" \n ?! ") == []


@given(st.text())
def test_tokenize_keeps_every_letter_and_digit_in_order(text: str) -> None:
    kept = "".join(_WORD_CHARACTERS.findall("".join(tokenize(text))))
    assert kept == "".join(_WORD_CHARACTERS.findall(normalize(text)))


@given(st.text())
def test_tokens_are_already_normalized(text: str) -> None:
    for token in tokenize(text):
        assert token == normalize(token)
        assert tokenize(token) == [token]
