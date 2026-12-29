"""The original data files must never change, and generated files must match them."""

from __future__ import annotations

import csv
import hashlib
import io
from collections import Counter
from pathlib import Path

import pytest

from scripts import build_processed
from shona_nlp.preprocessing import normalize

ROOT = Path(__file__).resolve().parents[1]

# SHA-256 of each original file. The five repository files are pinned to their
# content at commit e7c7d91; the three hit400 files to the copies taken from
# the earlier project folder on 2026-12-29. If one of these fails, an original
# was edited: restore it, and record the intended change in data/review instead.
RAW_SHA256 = {
    "data/raw/ShonaToEnglishTranslation.csv": "dec195be98e6bab144efcd3d5bddbb8824cf379c1e6e5c1e4130576ee126e103",
    "data/raw/englishSentimentDictionary.txt": "4703e14ed5ce7cb73591037cf21a202c0bdf8bdac06392808a1d5606ecf77a06",
    "data/raw/shona_sentiment_pos.json": "effa23da9c6809f85f935e1cd93d213c9292efecc4c40089c3fe9ac909dbdeaf",
    "data/raw/shona_sentiment_pos_5.json": "a6da3f89c5caebf75f82c5cb9d8abff4ba5f0cc58800f66095f99be78e43ed4b",
    "data/raw/shona_sentiment_neg_5.json": "30767450fee13b84c7ff8fe39319867f3433d46faa4c233a16abe880297cd3fd",
    "data/raw/hit400/shona_sentiment_dict_pos.json": "effa23da9c6809f85f935e1cd93d213c9292efecc4c40089c3fe9ac909dbdeaf",
    "data/raw/hit400/shona_sentiment_dict_neg.json": "58048576d10fbd5b5913db820446514a303486dd9e643ad2785469a52d91dbe3",
    "data/raw/hit400/shona_text_with_sentiment_labels.csv": "cb412064476df9db5ca5cbef20a54686982de69a04a476810fe188db98ade6ca",
    "data/raw/legacy_stopwords.json": "3ff65c2eb16552609489df9ccf5c175e9ec553405f725db4f641b6d3564d344a",
}


@pytest.fixture(scope="module")
def built() -> dict[str, bytes]:
    return build_processed.build(ROOT)


def _rows(content: bytes) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(content.decode("utf-8"), newline="")))


@pytest.mark.parametrize("relative", sorted(RAW_SHA256))
def test_raw_file_is_unchanged(relative: str) -> None:
    digest = hashlib.sha256((ROOT / relative).read_bytes()).hexdigest()
    assert digest == RAW_SHA256[relative]


def test_every_raw_file_is_pinned() -> None:
    on_disk = {
        path.relative_to(ROOT).as_posix()
        for path in (ROOT / "data" / "raw").rglob("*")
        if path.is_file() and path.name != "README.md"
    }
    assert on_disk == set(RAW_SHA256)
    assert set(build_processed.RAW_FILES) == set(RAW_SHA256)


def test_generated_files_are_up_to_date(built: dict[str, bytes]) -> None:
    stale = [name for name, content in built.items() if (ROOT / name).read_bytes() != content]
    assert not stale, "run: uv run python scripts/build_processed.py"


def test_check_mode_passes_when_files_are_current(capsys: pytest.CaptureFixture[str]) -> None:
    assert build_processed.main(["--check"]) == 0
    assert capsys.readouterr().err == ""


def test_lexicon_rows_obey_the_schema(built: dict[str, bytes]) -> None:
    rows = _rows(built[build_processed.OUT_LEXICON])
    assert rows
    for row in rows:
        assert row["term"] and row["term"] == normalize(row["term"])
        assert -1.0 <= float(row["score"]) <= 1.0
        assert row["language"] in {"en", "sn"}
        assert row["status"] in {"active", "held"}
        assert row["status"] == "active" or row["issue"]


def test_no_active_term_has_two_scores(built: dict[str, bytes]) -> None:
    rows = _rows(built[build_processed.OUT_LEXICON])
    active = Counter(row["term"] for row in rows if row["status"] == "active")
    assert [term for term, count in active.items() if count > 1] == []


def test_shona_scores_keep_their_original_sign(built: dict[str, bytes]) -> None:
    for row in _rows(built[build_processed.OUT_LEXICON]):
        if row["source_file"] == "hit400/shona_sentiment_dict_neg.json":
            assert float(row["score"]) < 0
        if row["source_file"] == "hit400/shona_sentiment_dict_pos.json":
            assert float(row["score"]) > 0


def test_interim_holds_are_applied(built: dict[str, bytes]) -> None:
    rows = _rows(built[build_processed.OUT_LEXICON])
    held = Counter(row["issue"] for row in rows if row["status"] == "held")
    assert held["capitalised_block"] == 49
    assert held["polarity_conflict"] == 32  # 16 words, one positive and one negative row each
    status = {(row["raw_term"], row["source_file"]): row["status"] for row in rows}
    assert status[("Xhosa", "hit400/shona_sentiment_dict_neg.json")] == "held"
    assert status[("Lobengula", "hit400/shona_sentiment_dict_neg.json")] == "held"
    assert status[("Sadza", "hit400/shona_sentiment_dict_neg.json")] == "held"


def test_dictionary_drops_only_exact_duplicates(built: dict[str, bytes]) -> None:
    raw = (ROOT / build_processed.DICTIONARY).read_text(encoding="utf-8-sig")
    original = [tuple(row.values()) for row in csv.DictReader(io.StringIO(raw, newline=""))]
    processed = [tuple(row.values()) for row in _rows(built[build_processed.OUT_DICTIONARY])]
    assert len(original) == 1473
    assert len(processed) == 1233
    assert processed == list(dict.fromkeys(original))


def test_review_queue_lists_every_flagged_entry_undecided(built: dict[str, bytes]) -> None:
    rows = _rows(built[build_processed.OUT_QUEUE])
    assert Counter(row["issue"] for row in rows) == {
        "polarity_conflict": 16,
        "capitalised_block": 49,
        "templated_phrase": 50,
        "zero_score": 10,
        "only_in_0_to_4_file": 1,
        "missing_headword": 2,
        "conflicting_tags": 18,
        "letter_not_in_shona_spelling": 1,
        "stopword_unreviewed": 52,
    }
    assert all(not (row["decision"] or row["decided_by"] or row["decided_on"]) for row in rows)


def test_evaluation_sentences_are_tidied_not_rewritten(built: dict[str, bytes]) -> None:
    rows = _rows(built[build_processed.OUT_SENTENCES])
    assert len(rows) == 73
    assert Counter(row["label"] for row in rows) == {"negative": 37, "positive": 36}
    assert sum(row["label"] != row["label_raw"] for row in rows) == 3
    raw = (ROOT / build_processed.SENTENCES).read_text(encoding="utf-8-sig")
    original = [row["text"] for row in csv.DictReader(io.StringIO(raw, newline=""))]
    assert [row["text"] for row in rows] == [" ".join(text.split()) for text in original]
