"""Measure the pipeline against a labelled sentence file.

Usage: ``python scripts/evaluate.py [path/to/sentences.csv]``

The file needs ``text`` and ``label`` columns. A prediction of ``unknown`` or
``neutral`` for a sentence labelled positive or negative counts as wrong.
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from shona_nlp import Pipeline

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FILE = ROOT / "data" / "evaluation" / "hit400_sentences.csv"


def evaluate(path: Path = DEFAULT_FILE, pipeline: Pipeline | None = None) -> dict[str, Any]:
    """Return accuracy, per-class precision and recall, macro F1 and coverage."""
    pipeline = pipeline or Pipeline.default()
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))

    pairs: Counter[tuple[str, str]] = Counter()
    tokens = matched = sentences_with_match = 0
    for row in rows:
        result = pipeline.analyze(row["text"]).sentiment
        pairs[(row["label"], result.label)] += 1
        tokens += result.token_count
        matched += len(result.matches)
        sentences_with_match += bool(result.matches)

    classes = sorted({gold for gold, _ in pairs})
    per_class: dict[str, dict[str, float]] = {}
    for name in classes:
        true_positive = pairs[(name, name)]
        predicted = sum(count for (_, guess), count in pairs.items() if guess == name)
        actual = sum(count for (gold, _), count in pairs.items() if gold == name)
        precision = true_positive / predicted if predicted else 0.0
        recall = true_positive / actual if actual else 0.0
        total = precision + recall
        per_class[name] = {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(2 * precision * recall / total, 4) if total else 0.0,
        }

    correct = sum(count for (gold, guess), count in pairs.items() if gold == guess)
    return {
        "file": path.name,
        "sentences": len(rows),
        "labels": dict(sorted(Counter(row["label"] for row in rows).items())),
        "predictions": dict(sorted(Counter(guess for _, guess in pairs.elements()).items())),
        "correct": correct,
        "accuracy": round(correct / len(rows), 4) if rows else 0.0,
        "macro_f1": round(sum(c["f1"] for c in per_class.values()) / len(per_class), 4)
        if per_class
        else 0.0,
        "per_class": per_class,
        "sentences_with_a_recognized_word": sentences_with_match,
        "word_coverage": round(matched / tokens, 4) if tokens else 0.0,
        "words": tokens,
        "words_recognized": matched,
        "model_version": pipeline.model_version,
        "data_version": pipeline.data_version,
    }


def main(argv: list[str] | None = None) -> int:
    """Print the evaluation as JSON."""
    args = sys.argv[1:] if argv is None else argv
    report = evaluate(Path(args[0]) if args else DEFAULT_FILE)
    json.dump(report, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
