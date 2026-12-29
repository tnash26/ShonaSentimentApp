"""Scoring rules."""

from __future__ import annotations

import pytest

from shona_nlp.lexicon import Lexicon, LexiconEntry
from shona_nlp.sentiment import LexiconScorer, Match


def lexicon() -> Lexicon:
    return Lexicon(
        [
            LexiconEntry("kufara", "sn", 0.7, "active", "", "test"),
            LexiconEntry("kurwadziwa", "sn", -0.7, "active", "", "test"),
            LexiconEntry("happy", "en", 0.6, "active", "", "test"),
            LexiconEntry("bad", "en", -0.6, "active", "", "test"),
            LexiconEntry("some", "en", 0.0, "active", "", "test"),
            LexiconEntry("kunamata", "sn", 0.8, "held", "polarity_conflict", "test"),
        ]
    )


@pytest.fixture
def scorer() -> LexiconScorer:
    return LexiconScorer(lexicon())


def test_positive_word(scorer: LexiconScorer) -> None:
    result = scorer.score(["kufara"])
    assert (result.label, result.score, result.coverage) == ("positive", 0.7, 1.0)


def test_negative_word_lowers_the_score(scorer: LexiconScorer) -> None:
    # Regression for the sign bug: the original code turned this into +4.
    result = scorer.score(["kurwadziwa"])
    assert result.label == "negative"
    assert result.score == -0.7


def test_score_is_the_mean_of_matched_terms(scorer: LexiconScorer) -> None:
    result = scorer.score(["kufara", "happy", "kurwadziwa"])
    assert result.score == pytest.approx(0.2)
    assert result.label == "positive"


def test_score_does_not_grow_with_length(scorer: LexiconScorer) -> None:
    assert scorer.score(["kufara"] * 50).score == scorer.score(["kufara"]).score


def test_balanced_terms_are_neutral(scorer: LexiconScorer) -> None:
    result = scorer.score(["kufara", "kurwadziwa"])
    assert (result.label, result.score) == ("neutral", 0.0)


def test_unrecognized_text_is_unknown_not_neutral(scorer: LexiconScorer) -> None:
    result = scorer.score(["ndinotenda", "nebasa"])
    assert (result.label, result.score, result.coverage) == ("unknown", 0.0, 0.0)
    assert result.matches == ()


def test_no_tokens(scorer: LexiconScorer) -> None:
    result = scorer.score([])
    assert (result.label, result.token_count, result.coverage) == ("unknown", 0, 0.0)


def test_coverage_is_share_of_tokens_scored(scorer: LexiconScorer) -> None:
    assert scorer.score(["i", "am", "happy", "today"]).coverage == 0.25


def test_mixed_language_matches_record_their_language(scorer: LexiconScorer) -> None:
    result = scorer.score(["kufara", "bad"])
    assert [(match.text, match.language) for match in result.matches] == [
        ("kufara", "sn"),
        ("bad", "en"),
    ]


def test_held_terms_are_reported_but_not_scored(scorer: LexiconScorer) -> None:
    result = scorer.score(["kunamata", "kufara"])
    assert result.score == 0.7
    assert [(term.text, term.reason) for term in result.held] == [("kunamata", "polarity_conflict")]
    assert result.coverage == 0.5


def test_threshold_decides_the_neutral_band() -> None:
    wide = LexiconScorer(lexicon(), threshold=0.8)
    assert wide.score(["kufara"]).label == "neutral"
    with pytest.raises(ValueError, match="negative"):
        LexiconScorer(lexicon(), threshold=-0.1)


def test_zero_scored_term_counts_as_matched(scorer: LexiconScorer) -> None:
    result = scorer.score(["some"])
    assert (result.label, result.coverage) == ("neutral", 1.0)
    assert result.matches[0].polarity == "neutral"


def test_match_polarity() -> None:
    assert Match("a", "sn", 0.1).polarity == "positive"
    assert Match("a", "sn", -0.1).polarity == "negative"
