"""Command-line interface: ``shona-nlp analyze "text"``."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from shona_nlp.pipeline import Pipeline


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="shona-nlp",
        description="Sentiment analysis for Shona and mixed Shona-English text.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    analyze = commands.add_parser("analyze", help="analyze a piece of text and print JSON")
    analyze.add_argument("text", nargs="*", help="the text; read from standard input if omitted")
    commands.add_parser("version", help="print the code and data versions")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command-line tool and return its exit code."""
    args = _parser().parse_args(argv)
    pipeline = Pipeline.default()
    if args.command == "version":
        payload = {
            "model_version": pipeline.model_version,
            "data_version": pipeline.data_version,
        }
    else:
        text = " ".join(args.text) if args.text else sys.stdin.read()
        payload = pipeline.analyze(text).to_dict()
    json.dump(payload, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
