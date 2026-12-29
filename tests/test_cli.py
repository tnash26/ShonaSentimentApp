"""Command-line tool."""

from __future__ import annotations

import io
import json

import pytest

from shona_nlp.cli import main


def test_analyze_prints_json(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["analyze", "kufara", "zvikuru"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["input"] == "kufara zvikuru"
    assert payload["sentiment"]["label"] == "positive"
    assert payload["coverage"] == 1.0


def test_analyze_reads_standard_input(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO("kurwadziwa\n"))
    assert main(["analyze"]) == 0
    assert json.loads(capsys.readouterr().out)["sentiment"]["label"] == "negative"


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["version"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["model_version"] == "1.1.0"
    assert len(payload["data_version"]) == 12


def test_a_command_is_required() -> None:
    with pytest.raises(SystemExit):
        main([])
