"""Wire the processing stages together."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from shona_nlp._version import __version__
from shona_nlp.lexicon import Lexicon
from shona_nlp.resources import LEXICON_FILE, data_file, load_manifest
from shona_nlp.sentiment import LexiconScorer, Scorer, SentimentResult
from shona_nlp.tokenizer import tokenize

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class Analysis:
    """The full result for one input text."""

    input: str
    sentiment: SentimentResult
    model_version: str
    data_version: str

    def to_dict(self) -> dict[str, Any]:
        """Return the result in the shape the API and CLI publish."""
        result = self.sentiment
        return {
            "input": self.input,
            "sentiment": {
                "label": result.label,
                "score": result.score,
                "method": result.method,
            },
            "matched_expressions": [
                {
                    "text": match.text,
                    "language": match.language,
                    "polarity": match.polarity,
                    "score": match.score,
                }
                for match in result.matches
            ],
            "held_expressions": [
                {"text": term.text, "reason": term.reason} for term in result.held
            ],
            "token_count": result.token_count,
            "coverage": result.coverage,
            "model_version": self.model_version,
            "data_version": self.data_version,
        }


class Pipeline:
    """Tokenize text and score it.

    The stages are passed in, so a different tokenizer or scorer can be used
    without changing callers.
    """

    def __init__(
        self,
        scorer: Scorer,
        tokenizer: Callable[[str], list[str]] = tokenize,
        data_version: str = "custom",
    ) -> None:
        self._scorer = scorer
        self._tokenize = tokenizer
        self._data_version = data_version
        self._model_version = __version__

    @classmethod
    def default(cls) -> Pipeline:
        """Build a pipeline from the data files packaged with the library."""
        lexicon = Lexicon.from_csv(data_file(LEXICON_FILE))
        data_version = str(load_manifest()["data_version"])
        logger.debug(
            "lexicon loaded: %d active terms, %d held, data version %s",
            len(lexicon),
            lexicon.held_count,
            data_version,
        )
        return cls(LexiconScorer(lexicon), data_version=data_version)

    @property
    def model_version(self) -> str:
        """Version of the code that produced a result."""
        return self._model_version

    @property
    def data_version(self) -> str:
        """Version of the lexicon data that produced a result."""
        return self._data_version

    def analyze(self, text: str) -> Analysis:
        """Return the sentiment analysis of ``text``."""
        return Analysis(
            input=text,
            sentiment=self._scorer.score(self._tokenize(text)),
            model_version=self._model_version,
            data_version=self._data_version,
        )
