# ShonaSentimentApp

Sentiment analysis for Shona and mixed Shona-English text. It ships as a Python library (`shona_nlp`), a
command-line tool, and a small HTTP API.

This is version 1.1: a clean, tested baseline. It looks up each word in a sentiment lexicon and averages the scores.
It does not yet understand conjugated verbs, negation, intensifiers or phrases, so it recognizes only a small share
of words in ordinary Shona text. Treat a result with low `coverage` as "not understood", not as neutral.
`docs/roadmap.md` lists what comes next.

## Quick start

You need [uv](https://docs.astral.sh/uv/). It installs Python 3.12 for you.

```
uv sync --all-extras
uv run shona-nlp analyze "Ndafara zvikuru nebasa renyu"
```

```json
{
  "input": "Ndafara zvikuru nebasa renyu",
  "sentiment": { "label": "positive", "score": 0.4, "method": "lexicon" },
  "matched_expressions": [
    { "text": "zvikuru", "language": "sn", "polarity": "positive", "score": 0.4 }
  ],
  "held_expressions": [],
  "token_count": 4,
  "coverage": 0.25,
  "model_version": "1.1.0",
  "data_version": "0f144bb73388"
}
```

From Python:

```python
from shona_nlp import analyze

result = analyze("Kurwadziwa zvikuru")
print(result.sentiment.label, result.sentiment.score)
```

## Reading a result

| Field | Meaning |
| --- | --- |
| `sentiment.label` | `positive`, `negative`, `neutral`, or `unknown`. `unknown` means no word was recognized. `neutral` means recognized words balanced out. |
| `sentiment.score` | Mean score of the recognized words, from −1 to 1. It does not grow with the length of the text. |
| `matched_expressions` | The words that were scored. |
| `held_expressions` | Words found in the lexicon but kept out of scoring until a Shona speaker reviews them. |
| `coverage` | Share of words that were scored. |
| `data_version` | Identifies the lexicon build that produced the result. |

## HTTP API

```
SHONA_API_KEYS=choose-a-long-random-key uv run uvicorn api.main:app
```

| Route | Purpose |
| --- | --- |
| `POST /v1/analyze` | Body `{"text": "..."}`. Needs the header `X-API-Key`. |
| `GET /healthz` | Liveness check. No key needed. |
| `GET /version` | Code and data versions. No key needed. |
| `GET /docs` | Interactive documentation. |

Settings come from environment variables:

| Variable | Default | Purpose |
| --- | --- | --- |
| `SHONA_API_KEYS` | none | Comma-separated keys. With none set, `/v1/analyze` refuses every request. |
| `SHONA_MAX_TEXT_CHARS` | `5000` | Longest text accepted. |
| `SHONA_DOCS_ENABLED` | `1` | Set to `0` to switch off `/docs`. |
| `SHONA_LOG_LEVEL` | `INFO` | Log level. |

The API logs one JSON line per request. It never logs the text or the key. A request body larger than the
longest allowed text could need (about 61 KB at the default) is refused with a 413 before it is read.

## Docker

```
docker build -t shona-sentiment-api .
docker run --rm -p 8000:8000 -e SHONA_API_KEYS=choose-a-long-random-key shona-sentiment-api
```

`deploy/docker-compose.yml` is the stack for a Docker host behind Nginx Proxy Manager. See `docs/architecture.md`,
section 5.

## Data

- `data/raw/` holds the original files, byte for byte. They are never edited. See `data/raw/README.md`.
- `scripts/build_processed.py` builds everything the library loads, into `src/shona_nlp/data/`.
- `data/review/queue.csv` lists 199 entries that need a Shona speaker's decision. Until they are reviewed, words
  listed as both positive and negative, and a block of 49 unreviewed negative entries, are held out of scoring.
- `data/evaluation/hit400_sentences.csv` holds 73 labelled sentences. `uv run python scripts/evaluate.py` measures
  the library against them.

No Shona word, translation, tag or score is changed without a recorded decision.

## Development

```
uv run pytest --cov                              # tests and coverage
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run python scripts/build_processed.py --check # generated data matches the originals
```

## Documentation

| Document | Contents |
| --- | --- |
| `docs/audit.md` | Audit of the original code, its bugs and the recorded baseline. |
| `docs/dataset.md` | Data quality report. |
| `docs/prior-work.md` | Comparison with the earlier HIT400 project, and a first measurement. |
| `docs/architecture.md` | Design, API, hosting and testing strategy. |
| `docs/roadmap.md` | Stages and acceptance criteria. |

## Licence

The code is under the MIT licence (see `LICENSE`). The data files have their own origins, some still to be
confirmed; see `data/raw/README.md` before reusing them.
