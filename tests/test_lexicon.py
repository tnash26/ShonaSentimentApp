"""Lexicon loading and validation."""

from __future__ import annotations

from pathlib import Path

import pytest

from shona_nlp.lexicon import FIELDS, Lexicon, LexiconEntry, LexiconError
from shona_nlp.resources import LEXICON_FILE, data_file

HEADER = ",".join(FIELDS)


def entry(term: str, score: float, status: str = "active", issue: str = "") -> LexiconEntry:
    return LexiconEntry(term, "sn", score, status, issue, "test")


def write(tmp_path: Path, *lines: str) -> Path:
    path = tmp_path / "lexicon.csv"
    path.write_text("\n".join((HEADER, *lines)) + "\n", encoding="utf-8")
    return path


def test_packaged_lexicon_loads() -> None:
    lexicon = Lexicon.from_csv(data_file(LEXICON_FILE))
    assert len(lexicon) == 2755
    kufara = lexicon.lookup("kufara")
    assert kufara is not None
    assert kufara.score == 0.7
    assert kufara.language == "sn"


def test_non_ascii_term_survives_loading() -> None:
    # The original code opened this file with the platform encoding and misread it on Windows.
    lexicon = Lexicon.from_csv(data_file(LEXICON_FILE))
    naive = lexicon.lookup("na\u00efve")
    assert naive is not None
    assert naive.score == -0.4


def test_held_terms_are_not_returned_by_lookup() -> None:
    lexicon = Lexicon([entry("kunamata", 0.8, "held", "polarity_conflict")])
    assert lexicon.lookup("kunamata") is None
    assert lexicon.held_reason("kunamata") == "polarity_conflict"
    assert len(lexicon) == 0
    assert lexicon.held_count == 1


def test_held_reasons_are_merged_without_repeats() -> None:
    lexicon = Lexicon(
        [
            entry("kana", -0.1, "held", "capitalised_block"),
            entry("kana", 0.1, "held", "polarity_conflict"),
            entry("kana", 0.2, "held", "polarity_conflict"),
        ]
    )
    assert lexicon.held_reason("kana") == "capitalised_block;polarity_conflict"


def test_active_entry_wins_over_a_held_one_for_the_same_term() -> None:
    lexicon = Lexicon([entry("maitiro", 0.4), entry("maitiro", -0.4, "held", "capitalised_block")])
    assert lexicon.lookup("maitiro") is not None
    assert lexicon.held_reason("maitiro") is None


def test_unknown_term() -> None:
    lexicon = Lexicon([entry("kufara", 0.7)])
    assert lexicon.lookup("ndinotenda") is None
    assert lexicon.held_reason("ndinotenda") is None


@pytest.mark.parametrize(
    ("bad", "message"),
    [
        (entry("", 0.5), "empty term"),
        (entry("Kufara", 0.5), "not normalized"),
        (entry("kufara", 1.5), "outside -1..1"),
        (entry("kufara", 0.5, "pending"), "unknown status"),
        (entry("kufara", 0.5, "held"), "held without a reason"),
    ],
)
def test_invalid_entries_are_rejected(bad: LexiconEntry, message: str) -> None:
    with pytest.raises(LexiconError, match=message):
        Lexicon([bad])


def test_two_active_scores_for_one_term_are_rejected() -> None:
    with pytest.raises(LexiconError, match="active more than once"):
        Lexicon([entry("kufara", 0.7), entry("kufara", -0.7)])


def test_from_csv_rejects_unexpected_columns(tmp_path: Path) -> None:
    path = tmp_path / "lexicon.csv"
    path.write_text("word,score\nkufara,0.7\n", encoding="utf-8")
    with pytest.raises(LexiconError, match="unexpected columns"):
        Lexicon.from_csv(path)


def test_from_csv_reports_the_line_of_a_bad_score(tmp_path: Path) -> None:
    path = write(
        tmp_path, "kufara,sn,0.7,active,,kufara,0.7,x", "kutenda,sn,high,active,,kutenda,high,x"
    )
    with pytest.raises(LexiconError, match="line 3"):
        Lexicon.from_csv(path)


def test_from_csv_reads_a_file_on_disk(tmp_path: Path) -> None:
    path = write(tmp_path, "kufara,sn,0.7,active,,kufara,0.7,x")
    assert Lexicon.from_csv(path).lookup("kufara") == LexiconEntry(
        "kufara", "sn", 0.7, "active", "", "x"
    )
