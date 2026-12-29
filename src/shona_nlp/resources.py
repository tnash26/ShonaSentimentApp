"""Locate the data files that ship inside the package.

Using ``importlib.resources`` means the files are found wherever the package
is installed, independent of the current working directory.
"""

from __future__ import annotations

import json
from importlib.resources import files
from importlib.resources.abc import Traversable
from typing import Any

LEXICON_FILE = "lexicon.csv"
MANIFEST_FILE = "manifest.json"


def data_file(name: str) -> Traversable:
    """Return a handle to a packaged data file."""
    return files("shona_nlp").joinpath("data", name)


def load_manifest() -> dict[str, Any]:
    """Return the build manifest written by ``scripts/build_processed.py``."""
    manifest: dict[str, Any] = json.loads(data_file(MANIFEST_FILE).read_text(encoding="utf-8"))
    return manifest
