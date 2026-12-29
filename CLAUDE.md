# Project notes for Claude Code

Shona sentiment analysis: a standard-library Python package (`src/shona_nlp`), a FastAPI wrapper (`api/`), and
data build scripts (`scripts/`). Python 3.12, managed with uv.

## Commands

```
uv sync --all-extras                               # install
uv run pytest --cov                                # tests; coverage on src/shona_nlp must stay at 90% or more
uv run ruff check . && uv run ruff format .        # lint and format
uv run mypy                                        # strict type check of src, api, scripts
uv run python scripts/build_processed.py           # rebuild generated data
uv run python scripts/build_processed.py --check   # confirm generated data is current
uv run python scripts/evaluate.py                  # metrics on the labelled sentences
uv run uvicorn api.main:app --reload               # run the API (set SHONA_API_KEYS first)
```

Run all of lint, mypy, the `--check` build and pytest before calling a change finished. CI runs the same.

## Data rules

These come from the project owner and are not negotiable.

- Never edit anything in `data/raw/`. A hash test fails if you do.
- Never change a Shona word, translation, part-of-speech tag or sentiment score on your own judgement. Flag it in
  `data/review/queue.csv` (through `scripts/build_processed.py`) for a Shona speaker to decide.
- Never invent Shona words, translations, example sentences presented as real, or evaluation labels.
- Never state an accuracy figure that was not produced by `scripts/evaluate.py` on labelled data, and say which
  data it was measured on.
- Files in `src/shona_nlp/data/`, `data/review/queue.csv` and `data/evaluation/` are generated. Change the build
  script, then rebuild; do not edit them by hand.

## Code conventions

- The core package imports only the standard library. Web dependencies belong to the `api` extra.
- Importing `shona_nlp` must do no work: no file reads, no printing, no prompts.
- Lexicon terms and input text both go through `preprocessing.normalize`. Keep it that way or lookups stop matching.
- Pipeline stages are passed in (`Pipeline(scorer, tokenizer)`), so new scorers can be added without changing callers.
- American spelling in identifiers (`analyze`, `tokenize`, `normalize`).
- The API must never log request text or API keys.

## Where things are

- `docs/roadmap.md` has the staged plan and acceptance criteria. v1.1 is built; v1.2 onward is not.
- `docs/audit.md` records how the original code behaved. `tests/test_pipeline.py` pins that baseline and marks each
  intended difference.
- `deploy/docker-compose.yml` is the production stack. Deployment is done by the owner's go-ahead only.
