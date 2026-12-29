# Repository audit

Audited 29 December 2026 at commit `e7c7d91` (branch `main`), plus the separate `master` branch.
Nothing in the repository was changed to produce this audit. Analysis scripts ran from a temporary folder.

## 1. What is in the repository

| File | Size | What it is |
| --- | --- | --- |
| `finalApp.py` | 346 lines | The command-line app. Lines 1–206 are an older version kept inside a string, so they never run. The live code is lines 208–345. |
| `__init__.py` | 346 lines | A near-copy of `finalApp.py` with file paths changed to `./ShonaSentimentApp/...` so the Flask app on `master` can import it. |
| `ShonaToEnglishTranslation.csv` | 1,473 rows | Shona word, part-of-speech tag, English gloss. |
| `englishSentimentDictionary.txt` | 2,477 entries | English word and score from −5 to +5. A code comment calls it the AFINN lexicon. |
| `shona_sentiment_pos.json` | 232 entries | Positive Shona terms scored 0–1. No code reads this file. |
| `shona_sentiment_pos_5.json` | 233 entries | The same terms (plus `shasha`) rescored 0–4. |
| `shona_sentiment_neg_5.json` | 126 entries | Negative Shona terms scored 0 to −4. |
| `__pycache__/__init__.cpython-39.pyc` | — | Compiled file committed by mistake. |
| `README.md` | 1 line | Title only. |
| `LICENSE` | — | MIT, copyright 2023 tnash26. |
| `.gitignore` | 1 line | `myenv/*` |

There are no tests, no dependency file, no CI, and no documentation.

### The `master` branch is a different app

`master` shares no history with `main`. It holds a Flask web app (`app.py`, two templates) that imports this
repository as a package. Three problems stop it from running:

- It references this repository as a submodule pinned to commit `8091aa0`, but there is no `.gitmodules` file, so a
  clone does not fetch it. At that commit the repository has no `__init__.py`.
- Importing the package runs `input()` twice, so the web server fails at start with `EOFError` when there is no terminal (confirmed).
- Both templates are cut off mid-script. `animateScore` is defined but never called, and `</script>`, `</body>` and
  `</html>` are missing. The template also shows the raw score followed by `%`, and treats a score of 0 as "no result".

It also runs with `debug=True`, which must not be exposed on a public host.

## 2. How the current app works

1. On start it loads the CSV with pandas, filters it by tag, and prints the first rows. The filtered table is never used again.
2. It loads the two Shona lexicons and the English lexicon and prints all three in full (about 44,600 characters).
3. It asks for text, discards the answer, then asks again.
4. It lowercases the text, strips punctuation, and splits on spaces.
5. For each token it adds a score: English lexicon first, then Shona positive, then Shona negative.
6. It prints the total as an integer. There is no positive/negative/neutral label.

The Shona-English dictionary plays no part in the score. Stop-word removal, the alternative scoring function, and the
`nltk` and `csv` imports are all unused in the live code.

## 3. Bugs

| # | Where | Bug | Effect |
| --- | --- | --- | --- |
| B1 | `finalApp.py:333`, `__init__.py:333` | Negative scores are subtracted (`score -= neg[token]`), but the stored values are already negative. | Every negative Shona word **raises** the score. `kurwadziwa` (stored −4) scores +4. The app cannot produce a negative score from Shona text. |
| B2 | `__init__.py:323–331` | Uses three separate `if` checks where `finalApp.py` uses `elif`. | A word in both Shona lexicons is counted twice. `kunamata` scores +8 in the package and +4 in the CLI. |
| B3 | `shona_sentiment_neg_5.json` | 49 of 126 keys are capitalised, but input is lowercased before lookup. | Those 49 entries can never match. |
| B4 | tokenizer | Splits on spaces, so only single words are looked up. | All 72 multi-word lexicon entries (56 positive, 16 negative) can never match. |
| B5 | `finalApp.py:306`, `:339` | Two `input()` calls at module level; the first answer is thrown away. | Confusing prompt; makes the module impossible to import in a server. |
| B6 | all file opens | Relative paths. | Fails with `FileNotFoundError` unless run from the repository folder (confirmed). |
| B7 | `finalApp.py:226–247` | Files opened without `encoding=`. | Uses the Windows code page by default. `naïve` in the English lexicon is read wrongly on Windows. |
| B8 | stop-word list | 18 of 71 entries are padded with spaces (`' iwe '`); 19 are repeats. | Padded entries never match. The list is unused today, so no live effect. |
| B9 | dead code, line 168 | Splits CSV lines on every comma. | Would crash on the 3 rows whose gloss contains a comma. Not live. |
| B10 | dead code, lines 199–201 | Compares a VADER compound score (range −1 to 1) with ±5. | Would always return "neutral". Not live. |
| B11 | `finalApp.py:1–206` | Older version stored in a normal string containing `\w`. | `SyntaxWarning: invalid escape sequence` on Python 3.12+. |

Net effect of B1, B3 and B4 together: of 126 negative entries, 45 can match at all, and every one of those adds
to the score.

## 4. Limits of the method

These are design limits, separate from the bugs above.

- **No morphology.** Shona verbs carry subject, tense and negation inside one word. The lexicons hold mostly
  infinitives (`ku-` forms: 185 of 233 positive keys, 71 of 126 negative keys) and the dictionary holds bare stems
  (`-bata`). Real text holds conjugated forms, which match neither. In the baseline, `Ndafara` was not recognised.
- **No negation.** `I am not happy` scores the same as `I am happy` (+3). `handina kufara` scores +4.
- **No intensifiers.** Words such as `zvikuru` are scored as ordinary positive words instead of scaling their neighbour.
- **No phrases.** See B4.
- **Unbounded sum.** The score grows with text length, so scores from texts of different lengths cannot be compared and there is no natural threshold for a label.
- **English is checked first.** Any token spelled like an English lexicon word takes the English score. No current entries collide, but nothing prevents it.
- **No measure of coverage.** The app does not report how many words it recognised, so a score of 0 can mean "neutral" or "understood nothing".
- **No evaluation data.** There is no labelled test set, so accuracy is unknown.

## 5. Dependencies and performance

- No `requirements.txt` or `pyproject.toml`. The committed `.pyc` shows it was last run on Python 3.9, which is past end of life.
- `pandas` is imported only to load a CSV that is never used. `nltk` is imported and never used. The scoring needs only the standard library.
- Start-up takes 6.4–10.4 seconds on this machine, almost all of it importing pandas and nltk.
- Lookups are dictionary lookups, so scoring itself is fast. The dead code reloads every file for each word; that pattern should not be carried forward.

## 6. Provenance and licensing

The repository records no source for any data file. Each needs the owner's confirmation before public or commercial use.

| File | What the evidence suggests | Action |
| --- | --- | --- |
| `englishSentimentDictionary.txt` | 2,477 entries, tab-separated, scores −5 to +5, and the code comment names AFINN. This matches AFINN-111 by Finn Årup Nielsen, which is published under the Open Database License (ODbL) 1.0. | Confirm the source. ODbL needs attribution and share-alike for the database, which the MIT licence file alone does not cover. |
| `ShonaToEnglishTranslation.csv` | Tone markings such as `(HL)` and kinship glosses suggest it was compiled from a published dictionary or word list. | Owner to name the source and its licence. |
| `shona_sentiment_*.json` | Several patterns suggest machine generation rather than curation (see `dataset.md`, section 3). | Owner to confirm how they were made. Treat as unreviewed until a Shona speaker checks them. |

The commit history shows three contributors (tnash26, Gift Ruwende, willhitman). The licence names only tnash26.
Agree on ownership before reuse in a commercial product.

## 7. Baseline

Recorded by running the unmodified `finalApp.py` on Python 3.12 with pandas and nltk installed.
"Stored" is the lexicon value for the word; "Output" is what the app printed.

| Input | Output | Note |
| --- | --- | --- |
| `Ndafara zvikuru nebasa renyu` | 2 | Only `zvikuru` matched. `ndafara` was missed. |
| `kufara` | 4 | Stored +4. |
| `kurwadziwa` | 4 | Stored −4. Sign bug B1. |
| `Njara` / `njara` | 0 | Stored as `Njara` (−2). Never matches, B3. |
| `kutenda zvakanaka` | 7 | Two single words (4 + 3). The phrase entry itself (4) was not used, B4. |
| `I am happy` | 3 | English lexicon. |
| `I am not happy` | 3 | No negation handling. |
| `handina kufara` | 4 | No negation handling. |
| `kunamata` | 4 | In both lexicons (+4 and −4). Positive wins in the CLI. |
| `kuparadza` | 4 | Listed as positive. Flagged for review in `dataset.md`. |
| `sadza` | 0 | Stored as `Sadza` (−2). Never matches, B3. |
| (empty) | 0 | |
| `ndinotenda` | 0 | Conjugated form not recognised. |

Also confirmed:

- Running from another folder fails with `FileNotFoundError`.
- Importing the package without a terminal fails with `EOFError`.
- Importing the package with a terminal and calling `calculate_shona_sentiment_score('kufara kunamata')` returns 12 (B2).

This table records behaviour only. The repository has no labelled data. A first measurement against 73 labelled
sentences from the earlier project folder is in `prior-work.md`.
