"""The evaluation script computes its metrics correctly."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts import evaluate


def test_metrics_on_a_small_known_file(tmp_path: Path) -> None:
    path = tmp_path / "sentences.csv"
    path.write_text(
        "text,label\n"
        "kufara,positive\n"  # recognized, right
        "kurwadziwa,positive\n"  # recognized, wrong
        "kurwadziwa zvakaipa,negative\n"  # recognized, right
        "ndinotenda,negative\n",  # not recognized
        encoding="utf-8",
    )
    report = evaluate.evaluate(path)
    assert report["sentences"] == 4
    assert report["correct"] == 2
    assert report["accuracy"] == 0.5
    assert report["predictions"] == {"negative": 2, "positive": 1, "unknown": 1}
    assert report["per_class"]["positive"] == {"precision": 1.0, "recall": 0.5, "f1": 0.6667}
    assert report["per_class"]["negative"] == {"precision": 0.5, "recall": 0.5, "f1": 0.5}
    assert report["macro_f1"] == 0.5834
    assert report["sentences_with_a_recognized_word"] == 3
    assert (report["words"], report["words_recognized"]) == (5, 3)
    assert report["word_coverage"] == 0.6


def test_default_file_is_the_hit400_set(capsys: pytest.CaptureFixture[str]) -> None:
    assert evaluate.main([]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["file"] == "hit400_sentences.csv"
    assert report["sentences"] == 73
    assert report["labels"] == {"negative": 37, "positive": 36}
