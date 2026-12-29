# Proposed architecture

Status: version 1.1 is built (package, command-line tool, minimal API, Docker files, CI workflow). Morphology,
phrase matching, negation, intensifiers, language detection, dictionary lookup and speech are still proposals.
Nothing is deployed.

## 1. Shape of the system

```
text ──► normalise ──► detect language ──► tokenise ──► match phrases ──► analyse words ──► score ──► result
                                                                              │
                                              dictionary + lexicons (read once at start)

audio ──► speech service (optional, separate) ──► text ──► same pipeline
```

One Python package, `shona_nlp`, holds the pipeline. A thin FastAPI app and a command-line tool both call it.
Speech recognition is a separate, optional service that turns audio into text and hands it to the same pipeline.

## 2. Repository layout

```
data/
  raw/            original files, byte-for-byte, never edited
  review/         human decisions about flagged entries
  evaluation/     manually labelled sentences
src/shona_nlp/
  preprocessing.py       Unicode and case normalisation, punctuation
  language_detection.py  per-token Shona / English / unknown
  tokenizer.py           words, and longest-match phrases
  morphology.py          strip prefixes and suffixes to find a stem
  dictionary.py          Shona-English lookup, part-of-speech tags
  lexicon.py             load and validate sentiment lexicons
  sentiment.py           negation, intensifiers, scoring, label
  pipeline.py            wires the stages together
  speech.py              the interface a speech service must meet
  resources.py           finds data files wherever the package is installed
  data/                  generated from data/raw by a script; what the library loads
  cli.py
api/
  main.py  routes.py  schemas.py  auth.py
tests/
scripts/
  build_processed.py     raw -> processed, applying review decisions
  evaluate.py            metrics on the evaluation set
deploy/
  docker-compose.yml     the stack Portainer deploys
docs/
Dockerfile  pyproject.toml  uv.lock  CLAUDE.md  README.md
.github/workflows/ci.yml
```

This follows the layout in the brief, with four additions: `lexicon.py` and `pipeline.py` (so `sentiment.py` does
not also have to load files and run the whole flow), `data/review/`, and `deploy/`.

## 3. Decisions and reasons

**The original data files are never edited.** They move to `data/raw/` unchanged. A test compares their SHA-256
hashes with the values recorded at commit `e7c7d91`, so any accidental edit fails CI. Everything the app loads comes
from `src/shona_nlp/data/`, which a script rebuilds from raw. The generated files sit inside the package so that an
installed copy and the Docker image carry them.

**Corrections live in a review file, separate from the data.** `data/review/decisions.csv` has one row per flagged
entry: file, key, issue, decision, who decided, date. The build script applies only rows that have a decision.
This keeps every change to a Shona word, tag or score visible, attributed and reversible. Until an entry is
reviewed:

- Exact duplicate dictionary rows are dropped in the processed copy (no information is lost).
- The 16 words found in both sentiment lexicons are excluded from scoring.
- The 49-entry capitalised negative block is excluded from scoring. It cannot match today either, so this keeps
  current behaviour.
- Zero-score entries are kept but have no effect.
- Everything else is loaded as it is.

**One processed lexicon format.** A single table with columns `term`, `language`, `score`, `status`, `issue`,
`raw_term`, `raw_score` and `source_file`. Scores are on one scale from −1 to 1: Shona scores come unchanged from
the original 0–1 files, and English scores (−5 to 5) are divided by five. The bucketed 0–4 files stay in raw as a
record but are not loaded, apart from the one word that exists only there.

**Each stage is a small class behind an interface.** `Tokenizer`, `MorphAnalyzer`, `LanguageDetector`, `Scorer` and
`Transcriber` are typing `Protocol`s. The pipeline receives them as arguments. This is the part of SOLID that pays
for itself here: a rule-based scorer can later be swapped for, or combined with, a trained classifier without
touching the API. It is not applied further than that.

**No work at import time.** Data loads once when the pipeline object is built, with no printing and no prompts.
This is what makes the package usable from a server and from tests.

**The core needs only the standard library.** pandas and nltk are dropped from the runtime. Start-up falls from
about 7 seconds to well under one, and the Docker image stays small. pandas remains a development dependency for
notebooks and the data report.

**Scoring is normalised and reports coverage.** The result carries a label, a score between −1 and 1, the matched
terms, and the share of tokens recognised. Low coverage is reported as low confidence instead of a confident
"neutral".

**Rules for negation, intensifiers and morphology start as data files that a speaker reviews.** The code supplies
the mechanism (a negator flips the next sentiment term; an intensifier scales it; a verb is reduced to a stem by
stripping known prefixes). The lists themselves — which prefixes, which particles, which adverbs — go in
`src/shona_nlp/data/rules/` and through the same review process as the lexicons. Candidate lists will be proposed and
marked unreviewed.

**Part-of-speech tags are mapped, not rewritten.** A mapping table converts the 19 raw tags to one scheme
(Universal POS). The raw tag stays alongside the mapped one.

**Translation is word-level only.** The API's `translation` field returns dictionary glosses for recognised words.
Sentence translation needs a translation model and is out of scope until one is chosen. The field is `null` when
there is nothing honest to return.

**Speech is optional and separate.** `speech.py` defines the interface: audio in, text and timing out. The
implementation that wraps `KhayaAI/w2v-bert-sna` lives behind an optional install extra and runs as its own
container, because it needs PyTorch and several gigabytes of model weights that the text API should not carry.
The model transcribes Shona speech; it does not classify sentiment or produce speech.

*Second candidate, noted 29 December 2026.* Teleagents published a set of open speech models for Zimbabwe on the
same day: `Teleagents/inzwa-asr-0.6b` (speech to text for Shona, Ndebele and English, about 605 million
parameters, built on `facebook/w2v-bert-2.0`) and `Teleagents/taura-tts-0.6b` (text to speech), with a test set
`Teleagents/zimbabwe-speech-bench` and benchmark code at `github.com/manasseh-zw/zimbabwe-speech-bench`. Because
the speech stage sits behind an interface, either model can be used without touching the text pipeline. Three
things to settle before choosing:

- **Licence.** Both model cards state CC BY-NC 4.0, which does not permit commercial use. If this service is used
  commercially, the publisher's permission is needed first. The licence of `KhayaAI/w2v-bert-sna` has not been
  checked yet either.
- **Figures.** The publisher reports a Shona word error rate of 17.70% for the model above on its own test set.
  That is the publisher's figure, not a measurement made in this project, and its pages do not compare against
  `KhayaAI/w2v-bert-sna`. The pages also disagree on the size of the test set (49 hours in the article, 12.25
  hours on the dataset card) and do not say whether test clips were kept out of training. Before choosing, run both
  candidates on the same audio here; the benchmark code and test set make that possible.
- **Scope.** None of this covers sentiment, text classification or translation. It affects the speech stage only.

## 4. API

| Route | Purpose |
| --- | --- |
| `POST /v1/analyze` | Body: `{"text": "..."}`. Returns the analysis. |
| `GET /healthz` | Liveness check for Docker and the proxy. No auth. |
| `GET /version` | Package, data and model versions. |

- Requests and responses are Pydantic models. Text length is capped.
- Clients send an API key in the `X-API-Key` header. Keys come from an environment variable set in Portainer, never from the repository.
- Logs are structured JSON, one line per request, with a request ID, timing and coverage. Request text is not logged by default, because customer messages may hold personal data.
- Interactive docs at `/docs` can be switched off by an environment variable.

Response shape in version 1.1:

```json
{
  "input": "...",
  "sentiment": { "label": "positive", "score": 0.4, "method": "lexicon" },
  "matched_expressions": [ { "text": "...", "language": "sn", "polarity": "positive", "score": 0.4 } ],
  "held_expressions": [ { "text": "...", "reason": "polarity_conflict" } ],
  "token_count": 4,
  "coverage": 0.25,
  "model_version": "1.1.0",
  "data_version": "0f144bb73388"
}
```

`label` is `unknown` when no word was recognized, which is kept apart from `neutral`. The fields `language`,
`translation`, `negations` and `intensifiers` from the brief's example are added when the stages that fill them exist.

## 5. Hosting

The target is the existing Docker host that Portainer manages, behind Nginx Proxy Manager.

```
internet ──► Nginx Proxy Manager (TLS) ──► shona-sentiment-api:8000   on network shared_default
```

- **Image.** Multi-stage `Dockerfile` on `python:3.12-slim`, dependencies installed from `uv.lock`, runs as a non-root user, with a health check on `/healthz`.
- **Stack.** `deploy/docker-compose.yml` joins the external network `shared_default` and gives the service a fixed
  alias, `shona-sentiment-api`. The proxy points at the alias, so a redeploy that renames the container does not
  cause a 502.
- **No published host port.** Only the proxy can reach the container.
- **Deployment.** A Portainer GitOps stack tracks the repository, so a merge redeploys it.
- **Proxy host.** One new proxy host in Nginx Proxy Manager: the chosen hostname, forwarding to
  `http://shona-sentiment-api:8000`, with a Let's Encrypt certificate and forced HTTPS. Set the proxy's
  request body limit for this host to 64 KB (`client_max_body_size 64k;`); the API refuses larger bodies itself
  with a 413, and the proxy limit stops them a step earlier.
- **Checks after deploy.** `/healthz` returns 200 over HTTPS; one `POST /v1/analyze` with a key returns a result;
  one without a key returns 401.

Needed from the owner before this can be done:

1. The hostname to use, and a DNS record for it pointing at the host.
2. Whether the API is public with a key, or also limited by an access list in the proxy.
3. Access for the session: on 29 December 2026 neither the proxy's admin page nor Portainer answered from the machine this work was done on.
4. Agreement to create a stack and a proxy host, and to push the branch to GitHub so Portainer can pull it.

## 6. Testing strategy

| Layer | What it checks | Tool |
| --- | --- | --- |
| Data integrity | Raw file hashes are unchanged. Processed files match their schema: no empty keys, scores in range, tags in the allowed set, no term in both polarities. | pytest |
| Unit | Each module alone: normalisation, tokenising, phrase matching, stem finding, negation scope, intensifier scaling, score normalisation. | pytest |
| Property | Normalising twice equals normalising once; tokenising never loses or invents characters. | hypothesis |
| Regression | The 14 baseline inputs in `audit.md`. Each expected value is either the old output or a documented, intended difference (for example `kurwadziwa` becomes negative). | pytest |
| Integration | The whole pipeline on mixed Shona-English text; the API through FastAPI's test client, including auth failures, empty input and oversized input. | pytest, httpx |
| Container | The image builds, starts, and passes its health check. | CI job |
| Evaluation | Accuracy, precision, recall, macro F1 and dictionary coverage on the labelled set. Reported, with a floor that CI enforces once a first figure exists. | `scripts/evaluate.py` |
| Performance | Median and 95th-percentile latency of `/v1/analyze`. | pytest-benchmark |

Quality gates in CI: Ruff lint and format, mypy in strict mode on `src/`, tests on Python 3.12, line coverage of at
least 90% on `src/shona_nlp`, Docker build.

### The evaluation set

Accuracy cannot be claimed until this exists, and it has to come from people.

- Real sentences: customer messages, reviews, social posts, with personal details removed.
- A first target of 300 sentences, roughly balanced across positive, negative and neutral, including mixed Shona-English.
- Two Shona speakers label each sentence independently; agreement is measured and disagreements settled by discussion.
- Stored in `data/evaluation/` with the source and the labellers recorded.
- Never used to tune rules directly: a separate development split is kept for that.

Speech metrics (word and character error rate) apply only once the speech service exists and need their own
transcribed audio.
