"""Load and validate the processed sentiment lexicon."""

from __future__ import annotations

import csv
import io
from collections.abc import Iterable
from dataclasses import dataclass
from importlib.resources.abc import Traversable
from pathlib import Path

from shona_nlp.preprocessing import normalize

FIELDS = (
    "term",
    "language",
    "score",
    "status",
    "issue",
    "raw_term",
    "raw_score",
    "source_file",
)
ACTIVE = "active"
HELD = "held"


class LexiconError(ValueError):
    """Raised when the lexicon file breaks one of its rules."""


@dataclass(frozen=True, slots=True)
class LexiconEntry:
    """One scored term.

    ``score`` is on a common scale from -1 (most negative) to 1 (most positive).
    ``status`` is ``active`` for terms used in scoring and ``held`` for terms
    kept out of scoring until a reviewer decides on them.
    """

    term: str
    language: str
    score: float
    status: str
    issue: str
    source_file: str


class Lexicon:
    """Sentiment terms keyed by their normalized form."""

    def __init__(self, entries: Iterable[LexiconEntry]) -> None:
        self._active: dict[str, LexiconEntry] = {}
        self._held: dict[str, str] = {}
        for entry in entries:
            _validate(entry)
            if entry.status == ACTIVE:
                if entry.term in self._active:
                    raise LexiconError(f"term {entry.term!r} is active more than once")
                self._active[entry.term] = entry
            else:
                known = self._held.get(entry.term)
                if known is None:
                    self._held[entry.term] = entry.issue
                elif entry.issue not in known.split(";"):
                    self._held[entry.term] = f"{known};{entry.issue}"

    @classmethod
    def from_csv(cls, source: Path | Traversable) -> Lexicon:
        """Read a lexicon from the CSV written by the build script."""
        text = source.read_text(encoding="utf-8")
        reader = csv.DictReader(io.StringIO(text, newline=""))
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise LexiconError(f"unexpected columns: {reader.fieldnames}")
        entries = []
        for line, row in enumerate(reader, start=2):
            try:
                score = float(row["score"])
            except ValueError as exc:
                raise LexiconError(f"line {line}: score {row['score']!r} is not a number") from exc
            entries.append(
                LexiconEntry(
                    term=row["term"],
                    language=row["language"],
                    score=score,
                    status=row["status"],
                    issue=row["issue"],
                    source_file=row["source_file"],
                )
            )
        return cls(entries)

    def lookup(self, term: str) -> LexiconEntry | None:
        """Return the active entry for a normalized term, if there is one."""
        return self._active.get(term)

    def held_reason(self, term: str) -> str | None:
        """Return why a term is held out of scoring, or ``None`` if it is not."""
        if term in self._active:
            return None
        return self._held.get(term)

    def __len__(self) -> int:
        return len(self._active)

    @property
    def held_count(self) -> int:
        """Number of distinct terms held out of scoring."""
        return len(self._held)


def _validate(entry: LexiconEntry) -> None:
    if not entry.term:
        raise LexiconError("empty term")
    if entry.term != normalize(entry.term):
        raise LexiconError(f"term {entry.term!r} is not normalized")
    if not -1.0 <= entry.score <= 1.0:
        raise LexiconError(f"term {entry.term!r}: score {entry.score} is outside -1..1")
    if entry.status not in (ACTIVE, HELD):
        raise LexiconError(f"term {entry.term!r}: unknown status {entry.status!r}")
    if entry.status == HELD and not entry.issue:
        raise LexiconError(f"term {entry.term!r}: held without a reason")
