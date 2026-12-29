"""Turn tokens into a sentiment label and score."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal, Protocol

from shona_nlp.lexicon import Lexicon

Label = Literal["positive", "negative", "neutral", "unknown"]
Polarity = Literal["positive", "negative", "neutral"]


@dataclass(frozen=True, slots=True)
class Match:
    """A token that the lexicon scored."""

    text: str
    language: str
    score: float

    @property
    def polarity(self) -> Polarity:
        """Direction of this term's score."""
        if self.score > 0:
            return "positive"
        if self.score < 0:
            return "negative"
        return "neutral"


@dataclass(frozen=True, slots=True)
class HeldTerm:
    """A token found in the lexicon but kept out of scoring pending review."""

    text: str
    reason: str


@dataclass(frozen=True, slots=True)
class SentimentResult:
    """The outcome of scoring one text.

    ``score`` runs from -1 to 1 and does not grow with text length.
    ``coverage`` is the share of tokens that contributed to the score. A label
    of ``unknown`` means no token was recognized, which is different from a
    text whose recognized terms balance out to ``neutral``.
    """

    label: Label
    score: float
    method: str
    matches: tuple[Match, ...]
    held: tuple[HeldTerm, ...]
    token_count: int
    coverage: float


class Scorer(Protocol):
    """Anything that can score a sequence of tokens."""

    def score(self, tokens: Sequence[str]) -> SentimentResult:
        """Return the sentiment of ``tokens``."""
        ...


class LexiconScorer:
    """Score text as the mean score of the lexicon terms it contains.

    Each token is looked up on its own. Phrases, negation, intensifiers and
    word stems are not handled in this version.
    """

    method = "lexicon"

    def __init__(self, lexicon: Lexicon, threshold: float = 0.05) -> None:
        if threshold < 0:
            raise ValueError("threshold must not be negative")
        self._lexicon = lexicon
        self._threshold = threshold

    def score(self, tokens: Sequence[str]) -> SentimentResult:
        """Return the sentiment of ``tokens``."""
        matches: list[Match] = []
        held: list[HeldTerm] = []
        for token in tokens:
            entry = self._lexicon.lookup(token)
            if entry is not None:
                matches.append(Match(text=token, language=entry.language, score=entry.score))
                continue
            reason = self._lexicon.held_reason(token)
            if reason is not None:
                held.append(HeldTerm(text=token, reason=reason))

        if not matches:
            label: Label = "unknown"
            score = 0.0
        else:
            score = round(sum(match.score for match in matches) / len(matches), 4)
            if score >= self._threshold:
                label = "positive"
            elif score <= -self._threshold:
                label = "negative"
            else:
                label = "neutral"

        return SentimentResult(
            label=label,
            score=score,
            method=self.method,
            matches=tuple(matches),
            held=tuple(held),
            token_count=len(tokens),
            coverage=round(len(matches) / len(tokens), 4) if tokens else 0.0,
        )
