"""Whole-pipeline behaviour, including the recorded baseline."""

from __future__ import annotations

import json
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

import pytest

import shona_nlp
from shona_nlp import Pipeline
from shona_nlp.sentiment import SentimentResult

# The 14 inputs recorded in docs/audit.md against the unmodified original app.
# "was" is what the original printed. Where the new label differs in kind from
# the old number, the reason is given.
BASELINE = [
    # (input, was, label now, score now, note)
    ("Ndafara zvikuru nebasa renyu", 2, "positive", 0.4, "same: only zvikuru is recognized"),
    ("kufara", 4, "positive", 0.7, "same"),
    ("kurwadziwa", 4, "negative", -0.7, "CHANGED: sign bug fixed"),
    ("Njara", 0, "unknown", 0.0, "same: capitalised block stays out of scoring"),
    ("njara", 0, "unknown", 0.0, "same"),
    ("kutenda zvakanaka", 7, "positive", 0.65, "same direction; mean, not sum"),
    ("I am happy", 3, "positive", 0.6, "same"),
    ("I am not happy", 3, "positive", 0.6, "same: negation is not handled yet"),
    ("handina kufara", 4, "positive", 0.7, "same: negation is not handled yet"),
    ("kunamata", 4, "unknown", 0.0, "CHANGED: held, listed as both positive and negative"),
    ("kuparadza", 4, "positive", 0.7, "same: polarity queued for review, not changed"),
    ("sadza", 0, "unknown", 0.0, "same"),
    ("", 0, "unknown", 0.0, "same"),
    ("ndinotenda", 0, "unknown", 0.0, "same: conjugated form not recognized yet"),
]


@pytest.fixture(scope="module")
def pipeline() -> Pipeline:
    return Pipeline.default()


@pytest.mark.parametrize(
    ("text", "was", "label", "score", "note"), BASELINE, ids=[repr(row[0]) for row in BASELINE]
)
def test_baseline_inputs(
    pipeline: Pipeline, text: str, was: int, label: str, score: float, note: str
) -> None:
    result = pipeline.analyze(text).sentiment
    assert (result.label, result.score) == (label, score), note
    if not note.startswith("CHANGED") and was != 0:
        assert result.score > 0, "an unchanged case must keep the direction it had"


def test_result_shape(pipeline: Pipeline) -> None:
    result = pipeline.analyze("Ndafara zvikuru, kunamata!").to_dict()
    assert result == {
        "input": "Ndafara zvikuru, kunamata!",
        "sentiment": {"label": "positive", "score": 0.4, "method": "lexicon"},
        "matched_expressions": [
            {"text": "zvikuru", "language": "sn", "polarity": "positive", "score": 0.4}
        ],
        "held_expressions": [{"text": "kunamata", "reason": "polarity_conflict"}],
        "token_count": 3,
        "coverage": 0.3333,
        "model_version": "1.1.0",
        "data_version": pipeline.data_version,
    }
    json.dumps(result)


def test_mixed_shona_and_english(pipeline: Pipeline) -> None:
    result = pipeline.analyze("Service yacho was terrible asi vashandi kufara").sentiment
    assert {(match.text, match.language) for match in result.matches} == {
        ("terrible", "en"),
        ("kufara", "sn"),
    }


def test_stages_can_be_replaced() -> None:
    class Fixed:
        def score(self, tokens: Sequence[str]) -> SentimentResult:
            return SentimentResult("neutral", 0.0, "fixed", (), (), len(tokens), 0.0)

    analysis = Pipeline(Fixed(), tokenizer=str.split).analyze("A  B")
    assert analysis.sentiment.method == "fixed"
    assert analysis.sentiment.token_count == 2
    assert analysis.data_version == "custom"


def test_module_level_analyze_uses_one_shared_pipeline() -> None:
    assert shona_nlp.analyze("kufara").sentiment.label == "positive"
    assert shona_nlp._default_pipeline() is shona_nlp._default_pipeline()


def test_import_is_quiet_fast_and_independent_of_working_directory(tmp_path: Path) -> None:
    code = (
        "import time; start = time.perf_counter(); import shona_nlp; "
        "elapsed = time.perf_counter() - start; "
        "label = shona_nlp.analyze('kurwadziwa').sentiment.label; "
        "print(elapsed, label)"
    )
    timings = []
    # Best of three: a single run measures how busy the machine is, not the import.
    for _ in range(3):
        done = subprocess.run(
            [sys.executable, "-c", code],
            cwd=tmp_path,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=True,
        )
        elapsed, label = done.stdout.split()
        assert done.stderr == ""
        assert label == "negative"
        timings.append(float(elapsed))
    assert min(timings) < 1.0
