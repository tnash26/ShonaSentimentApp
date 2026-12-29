"""Build every generated data file from the originals in ``data/raw``.

Nothing in ``data/raw`` is ever written. The outputs are:

* ``src/shona_nlp/data/lexicon.csv``     sentiment terms the library loads
* ``src/shona_nlp/data/dictionary.csv``  Shona-English dictionary, exact duplicates removed
* ``src/shona_nlp/data/manifest.json``   hashes, counts and the data version
* ``data/review/queue.csv``              entries waiting for a Shona speaker's decision
* ``data/evaluation/hit400_sentences.csv``  the labelled sentences, tidied

Run ``python scripts/build_processed.py`` to rebuild, or add ``--check`` to
confirm the files on disk are up to date without changing them.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from shona_nlp.lexicon import ACTIVE, FIELDS, HELD
from shona_nlp.preprocessing import normalize

ROOT = Path(__file__).resolve().parents[1]
RAW = "data/raw"

DICTIONARY = f"{RAW}/ShonaToEnglishTranslation.csv"
ENGLISH = f"{RAW}/englishSentimentDictionary.txt"
POS_5 = f"{RAW}/shona_sentiment_pos_5.json"
NEG_5 = f"{RAW}/shona_sentiment_neg_5.json"
POS = f"{RAW}/hit400/shona_sentiment_dict_pos.json"
NEG = f"{RAW}/hit400/shona_sentiment_dict_neg.json"
SENTENCES = f"{RAW}/hit400/shona_text_with_sentiment_labels.csv"
STOPWORDS = f"{RAW}/legacy_stopwords.json"
RAW_FILES = (
    DICTIONARY,
    ENGLISH,
    f"{RAW}/shona_sentiment_pos.json",
    POS_5,
    NEG_5,
    POS,
    NEG,
    SENTENCES,
    STOPWORDS,
)

OUT_LEXICON = "src/shona_nlp/data/lexicon.csv"
OUT_DICTIONARY = "src/shona_nlp/data/dictionary.csv"
OUT_MANIFEST = "src/shona_nlp/data/manifest.json"
OUT_QUEUE = "data/review/queue.csv"
OUT_SENTENCES = "data/evaluation/hit400_sentences.csv"

# The English lexicon scores words from -5 to 5; the Shona 0-4 files were
# bucketed from the 0-1 originals in steps of about 0.2. Dividing by five puts
# both on the -1..1 scale of the original Shona files.
INTEGER_SCALE = 5

TEMPLATE_ENDINGS = (" zvakanaka", " kunashe", " kwemombe", " kumwe", " kuzadzikira", " kwete")
NOT_IN_SHONA_SPELLING = frozenset("lqx")

QUEUE_FIELDS = ("file", "key", "issue", "detail", "decision", "decided_by", "decided_on")
SENTENCE_FIELDS = ("id", "text", "label", "label_raw", "source")
LABEL_FIXES = {"positve": "positive"}


@dataclass(slots=True)
class Row:
    """One lexicon row before it is written."""

    term: str
    language: str
    score: float
    raw_term: str
    raw_score: str
    source_file: str
    status: str = ACTIVE
    issue: str = ""

    def flag(self, issue: str, *, hold: bool = False) -> None:
        self.issue = f"{self.issue};{issue}" if self.issue else issue
        if hold:
            self.status = HELD


def _read(root: Path, relative: str) -> bytes:
    return (root / relative).read_bytes()


def _json_pairs(root: Path, relative: str) -> list[tuple[str, float]]:
    pairs: list[tuple[str, float]] = json.loads(
        _read(root, relative).decode("utf-8"), object_pairs_hook=list
    )
    return pairs


def _name(relative: str) -> str:
    return relative.removeprefix(f"{RAW}/")


def _csv_bytes(fields: tuple[str, ...], rows: list[dict[str, str]]) -> bytes:
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8")


def _queue_row(file: str, key: str, issue: str, detail: str = "") -> dict[str, str]:
    return {
        "file": file,
        "key": key,
        "issue": issue,
        "detail": detail,
        "decision": "",
        "decided_by": "",
        "decided_on": "",
    }


def build_lexicon(root: Path) -> tuple[list[Row], list[dict[str, str]]]:
    """Return the lexicon rows and the review-queue rows they give rise to."""
    queue: list[dict[str, str]] = []

    english: list[Row] = []
    for line in _read(root, ENGLISH).decode("utf-8").splitlines():
        word, raw_score = line.split("\t")
        english.append(
            Row(
                term=normalize(word),
                language="en",
                score=int(raw_score) / INTEGER_SCALE,
                raw_term=word,
                raw_score=raw_score,
                source_file=_name(ENGLISH),
            )
        )

    positive = [
        Row(normalize(key), "sn", float(value), key, repr(value), _name(POS))
        for key, value in _json_pairs(root, POS)
    ]
    known = {row.term for row in positive}
    for key, value in _json_pairs(root, POS_5):
        if normalize(key) not in known:
            row = Row(normalize(key), "sn", value / INTEGER_SCALE, key, repr(value), _name(POS_5))
            row.flag("only_in_0_to_4_file")
            positive.append(row)
            queue.append(
                _queue_row(_name(POS_5), key, "only_in_0_to_4_file", f"score {value} of 4")
            )

    negative = [
        Row(normalize(key), "sn", float(value), key, repr(value), _name(NEG))
        for key, value in _json_pairs(root, NEG)
    ]

    for row in negative:
        if row.raw_term != row.raw_term.lower():
            row.flag("capitalised_block", hold=True)
            letters = sorted(NOT_IN_SHONA_SPELLING & set(row.term))
            detail = f"score {row.raw_score}"
            if letters:
                detail += f"; contains {', '.join(letters)}"
            queue.append(_queue_row(row.source_file, row.raw_term, "capitalised_block", detail))

    positive_terms = {row.term: row for row in positive}
    for row in negative:
        other = positive_terms.get(row.term)
        if other is None or row.status == HELD:
            continue
        row.flag("polarity_conflict", hold=True)
        other.flag("polarity_conflict", hold=True)
        queue.append(
            _queue_row(
                "shona lexicons",
                row.term,
                "polarity_conflict",
                f"positive {other.raw_score}; negative {row.raw_score}",
            )
        )

    for row in positive:
        if row.term.endswith(TEMPLATE_ENDINGS):
            row.flag("templated_phrase")
            queue.append(
                _queue_row(
                    row.source_file, row.raw_term, "templated_phrase", f"score {row.raw_score}"
                )
            )

    rows = english + positive + negative
    active = Counter(row.term for row in rows if row.status == ACTIVE)
    for row in rows:
        if row.status == ACTIVE and active[row.term] > 1:
            row.flag("duplicate_term", hold=True)
            queue.append(_queue_row(row.source_file, row.raw_term, "duplicate_term"))
    return rows, queue


def bucketed_zero_queue(root: Path) -> list[dict[str, str]]:
    """List entries whose score became 0 when the 0-1 scale was bucketed."""
    originals = {
        POS_5: dict(_json_pairs(root, POS)),
        NEG_5: dict(_json_pairs(root, NEG)),
    }
    queue = []
    for relative, original in originals.items():
        for key, value in _json_pairs(root, relative):
            if value == 0:
                queue.append(
                    _queue_row(
                        _name(relative),
                        key,
                        "zero_score",
                        f"original score {original.get(key, 'unknown')}",
                    )
                )
    return queue


def build_dictionary(root: Path) -> tuple[list[dict[str, str]], list[dict[str, str]], int]:
    """Return de-duplicated dictionary rows, review-queue rows and the raw row count."""
    text = _read(root, DICTIONARY).decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text, newline=""))
    queue: list[dict[str, str]] = []
    rows: list[dict[str, str]] = []
    seen: set[tuple[str, str, str]] = set()
    tags: dict[str, list[str]] = {}
    raw_count = 0
    for line, raw in enumerate(reader, start=2):
        raw_count += 1
        key = (raw["shona"], raw["part_of_speech_tag"], raw["english"])
        if key in seen:
            continue
        seen.add(key)
        rows.append(dict(raw))
        seen_tags = tags.setdefault(raw["shona"], [])
        if raw["part_of_speech_tag"] not in seen_tags:
            seen_tags.append(raw["part_of_speech_tag"])
        if not raw["shona"].strip():
            queue.append(
                _queue_row(
                    _name(DICTIONARY),
                    f"line {line}",
                    "missing_headword",
                    f"{raw['part_of_speech_tag']}: {raw['english']}",
                )
            )
        elif NOT_IN_SHONA_SPELLING & set(raw["shona"].lower()):
            queue.append(
                _queue_row(
                    _name(DICTIONARY), raw["shona"], "letter_not_in_shona_spelling", raw["english"]
                )
            )
    for headword, found in tags.items():
        if len(found) > 1:
            queue.append(
                _queue_row(
                    _name(DICTIONARY),
                    headword or "(no headword)",
                    "conflicting_tags",
                    ", ".join(found),
                )
            )
    return rows, queue, raw_count


def stopword_queue(root: Path) -> list[dict[str, str]]:
    """List the legacy stop words, noting how each was written in the old code."""
    words: list[str] = json.loads(_read(root, STOPWORDS).decode("utf-8"))
    counts = Counter(word.strip() for word in words)
    padded = {word.strip() for word in words if word != word.strip()}
    queue = []
    for word, count in counts.items():
        notes = []
        if word in padded:
            notes.append("written with padding spaces")
        if count > 1:
            notes.append(f"listed {count} times")
        queue.append(_queue_row(_name(STOPWORDS), word, "stopword_unreviewed", "; ".join(notes)))
    return queue


def build_sentences(root: Path) -> list[dict[str, str]]:
    """Return the labelled sentences with whitespace trimmed and label spelling fixed."""
    text = _read(root, SENTENCES).decode("utf-8-sig")
    rows = []
    for number, raw in enumerate(csv.DictReader(io.StringIO(text, newline="")), start=1):
        label_raw = raw["label"]
        rows.append(
            {
                "id": str(number),
                "text": " ".join(raw["text"].split()),
                "label": LABEL_FIXES.get(label_raw, label_raw),
                "label_raw": label_raw,
                "source": _name(SENTENCES),
            }
        )
    return rows


def build(root: Path = ROOT) -> dict[str, bytes]:
    """Return every generated file as a mapping of relative path to content."""
    lexicon, lexicon_queue = build_lexicon(root)
    dictionary, dictionary_queue, dictionary_raw_count = build_dictionary(root)
    sentences = build_sentences(root)
    queue = lexicon_queue + bucketed_zero_queue(root) + dictionary_queue + stopword_queue(root)

    lexicon_bytes = _csv_bytes(
        FIELDS,
        [
            {
                "term": row.term,
                "language": row.language,
                "score": repr(row.score),
                "status": row.status,
                "issue": row.issue,
                "raw_term": row.raw_term,
                "raw_score": row.raw_score,
                "source_file": row.source_file,
            }
            for row in lexicon
        ],
    )
    manifest = {
        "data_version": hashlib.sha256(lexicon_bytes).hexdigest()[:12],
        "raw_sha256": {
            relative: hashlib.sha256(_read(root, relative)).hexdigest() for relative in RAW_FILES
        },
        "counts": {
            "lexicon_rows": len(lexicon),
            "lexicon_active": sum(row.status == ACTIVE for row in lexicon),
            "lexicon_held": sum(row.status == HELD for row in lexicon),
            "dictionary_rows_raw": dictionary_raw_count,
            "dictionary_rows": len(dictionary),
            "review_queue": len(queue),
            "review_queue_by_issue": dict(sorted(Counter(row["issue"] for row in queue).items())),
            "evaluation_sentences": len(sentences),
        },
    }
    return {
        OUT_LEXICON: lexicon_bytes,
        OUT_DICTIONARY: _csv_bytes(("shona", "part_of_speech_tag", "english"), dictionary),
        OUT_MANIFEST: (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8"),
        OUT_QUEUE: _csv_bytes(QUEUE_FIELDS, queue),
        OUT_SENTENCES: _csv_bytes(SENTENCE_FIELDS, sentences),
    }


def main(argv: list[str] | None = None) -> int:
    """Write the generated files, or with ``--check`` report whether they are current."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("--check", action="store_true", help="fail if a file is out of date")
    args = parser.parse_args(argv)

    stale = []
    for relative, content in build(ROOT).items():
        path = ROOT / relative
        if args.check:
            if not path.exists() or path.read_bytes() != content:
                stale.append(relative)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        print(f"wrote {relative} ({len(content):,} bytes)")
    if stale:
        print("out of date: " + ", ".join(stale), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
