# Earlier project work compared with the repository

Compared on 29 December 2026. "Old work" is the folder `HIT400Code` (24 files) plus the September 2022 project
proposal. "Repository" is `tnash26/ShonaSentimentApp` at commit `e7c7d91`. Neither was changed.

A second PDF in the old folder, `HIT 2001.docx.pdf`, documents a different project (Elumoh, a food-ordering site
from 2019–2020) and is not part of this comparison.

## 1. Summary

The repository is a cut-down, later version of the old work. It kept the dictionary and the lexicons, added an
English lexicon, and dropped everything else. Three things in the old folder matter for the plan and are missing
from the repository:

1. **73 hand-labelled Shona sentences.** The only evaluation data that exists.
2. **The original lexicon scores** on a finer scale, including the only copy of the original negative scores.
3. **A contraction list**, an early attempt at handling Shona word forms.

The machine-learning code in the old folder (Naive Bayes, a CNN, an LSTM) never ran as written and left no trained
model.

## 2. File by file

| Old work | Repository | Relationship |
| --- | --- | --- |
| `ShonaUnicode.csv` (1,474 rows) | `ShonaToEnglishTranslation.csv` (1,473 rows) | Same data. The repository renamed the columns, removed one blank row, and corrected five tags (`V` and `VBB` to `VB`). The 240 duplicate rows and the two rows with no headword are already in the old file. |
| `shona_sentiment_dict_pos.json` | `shona_sentiment_pos.json` | Byte-for-byte identical. |
| — | `shona_sentiment_pos_5.json` | New in the repository: the positive scores bucketed to 0–4, plus one added word (`shasha`). |
| `shona_sentiment_dict_neg.json` (scores −0.9 to −0.1) | `shona_sentiment_neg_5.json` (scores −4 to 0) | Same 126 keys. The repository bucketed the scores: −0.9, −0.8 and −0.7 became −4; −0.6 became −3; −0.5, −0.4 and −0.3 became −2; −0.2 became −1; −0.1 became 0. The original scores are not in the repository. |
| `shona_sentiment_dict_pos.py`, `PosBackUp.py` | — | The hand-edited source of the positive lexicon: 317 lines, 236 distinct words. 49 words are listed more than once, 40 of them with different scores. |
| `shona_sentiment_dict_neg.py`, `NegBackUp.py` | — | The source of the negative lexicon: 285 lines, 131 distinct words, 66 listed more than once. |
| `pos_sentiments.txt`, `neg_sentiments.txt` | — | Text exports of the JSON files. |
| `shona_text_with_sentiment_labels.csv` and its creator script | — | 73 labelled sentences. See section 4. |
| `shona_contraction_dict.json`, `shona_dict.py`, `shona_dict_contractions.py` | — | 53 word-form mappings. See section 5. |
| `shona_dataset.csv` | — | The dictionary again with the gloss in a column named `sentiment`, plus six placeholder rows. No use. |
| `Algorithm.py` | `finalApp.py`, `__init__.py` | See section 3. |
| `scrapekwayedza.py`, `10000.py` | — | Fetches one article from the Kwayedza newspaper site. `output.csv` and `errors.log` are empty. |
| `CodeExplanation.txt` | — | A pasted chat reply describing the LSTM steps. |
| `preprocessed_shona_sentiment.csv` | — | Empty. |
| — | `englishSentimentDictionary.txt` | New in the repository. Not in the old work. |
| — | Flask app on `master` | New in the repository. |

## 3. Code

`Algorithm.py` holds seven attempts. Six are commented out; the seventh is live.

| # | Approach | State |
| --- | --- | --- |
| 1–3 | Add up lexicon scores per word, with a stop-word list | Would have run in version 3. **Negative scores are added correctly here.** |
| 4 | TF-IDF and Naive Bayes | Needs `positive.txt` and `negative.txt`, which are not in the folder. |
| 5 | Merge lexicon with part-of-speech tags | Treats scores as dictionaries; would fail. |
| 6 | CNN with GloVe word vectors | Needs a GloVe file that is not in the folder. GloVe is trained on English. |
| 7 (live) | LSTM on the 73 sentences | Stops with `ValueError` at `int(label)`, because labels are the words `positive` and `negative`. No model file was ever saved. |

Attempt 7 has two further faults that would have spoiled training even past that error. It reads the dictionary
with the columns misnamed, so Shona words would be replaced by part-of-speech tags instead of English. And it
replaces text by substring, including the two rows with an empty headword, which inserts text between every
character.

What this shows about the repository:

- **The sign bug is new.** The old lexicon scorer added negative values. The repository subtracts them, which turns
  them positive (bug B1 in `audit.md`).
- **The English lexicon was added after the old work**, to score mixed-language text.
- **The repository went back to attempt 3.** All machine-learning code was left behind.
- **The stop-word list changed.** The old list included `kwete` ("no"), `chokwadi`, `kwakanaka` and `kufambidzana`.
  The repository list drops them and adds padded entries. Removing `kwete` was sound: a negation word should not be
  discarded before scoring.

## 4. The labelled sentences

`shona_text_with_sentiment_labels.csv`: 73 sentences, 37 negative and 36 positive. Three positive labels are
misspelled `positve`. 23 sentences have stray spaces. There is no neutral class. The sentences were written for the
project by one person; they are not collected from real customer text.

This is small and single-annotator, but it is real labelled data, and it allows a first measurement.

### Result of scoring these 73 sentences with the lexicons

Measured with a re-implementation of the repository's scoring that reproduces all 14 recorded baseline outputs.
A sentence is predicted positive if its score is above 0, negative if below 0, and undecided at 0.

| | Repository as it is | Repository with the sign fixed | Old 0–1 lexicons |
| --- | --- | --- | --- |
| Sentences with at least one recognised word | 12 of 73 | 12 of 73 | 12 of 73 |
| Words recognised | 13 of 231 | 13 of 231 | 13 of 231 |
| Sentences given a label | 10 | 10 | 12 |
| Correct | 7 | 7 | 9 |
| Accuracy over all 73 | 9.6% | 9.6% | 12.3% |
| Negative sentences labelled negative | 0 of 37 | 0 of 37 | 0 of 37 |

Always answering "negative" would score 50.7%.

Reading the result:

- **Coverage is the problem, not the scores.** The lexicons recognise about 1 word in 18. Fixing the sign bug
  changes nothing here, because no negative lexicon entry matched a single word in any sentence.
- Every recognised word came from the positive lexicon, so the three negative sentences that got a label were
  labelled positive.
- The old 0–1 scores decide two more sentences than the 0–4 buckets, because bucketing turned small scores into 0.
- This supports the roadmap order: word-form handling and lexicon review will move accuracy far more than any
  change to the scoring arithmetic.

This is a measurement on 73 author-written sentences. It is not an accuracy claim for real-world text.

## 5. The contraction list

53 entries mapping one word form to another. 38 map a word to itself and do nothing. The other 15 need a Shona
speaker's check: several appear to map to a different word instead of a fuller form of the same one (for example
`ndiri` to `ndini`, `ndakapinda` to `ndakapinza`). It is useful as a list of conjugated forms to test the stem
finder against; it should not be loaded as rules until reviewed.

## 6. Against the 2022 proposal

| Proposal objective | Old work | Repository |
| --- | --- | --- |
| A machine-learning model in an NLP pipeline for Shona | Attempted three ways; none ran | None |
| Positive, negative or neutral, at 60–80% accuracy | Binary labels only; never measured | A raw number, no label; 9.6% on the 73 sentences |
| A web portal as the user's workspace | None | Flask app on `master`; does not start |
| Dashboard: overall sentiment, over time, by rating, by topic | None | None |
| Cloud hosting | None | None |
| Remove racial, cultural and tribal bias; handle offensive words | Not addressed | Not addressed. The negative lexicon scores `Xhosa` and `Lobengula` as negative. |

The proposal's ethics commitment is a direct reason to hold the 49-entry capitalised block out of scoring until it
is reviewed.

## 7. What this changes in the plan

1. **Bring three old files into `data/raw/`**, unchanged: the two 0–1 lexicon JSON files and the labelled
   sentences. The 0–1 negative file is the true original; the 0–4 file is a lossy copy of it.
2. **Use the 0–1 scores as the source** for the processed lexicon. This also explains the ten zero-score entries:
   they were −0.1 or 0.01–0.1 before bucketing.
3. **Review the repeated words in the `.py` sources.** The JSON files kept the first score listed for each word
   and silently dropped later ones. Four positive and five negative words exist only in the `.py` files:
   `kugadzirwa`, `kuponesa kwakanaka`, `mukoma`, `zvinokonzera`; `Ini`, `kudzikamisa`, `kupindira`, `kutengesa`,
   `unopenga`.
4. **Start the evaluation set from the 73 sentences**, with the spelling of three labels corrected in the processed
   copy only. It still needs a neutral class, real customer text and a second labeller before v1.4.
5. **Add a coverage target to v1.3.** The measured starting point is 13 of 231 words.
6. **Provenance is still open.** The old folder does not record where the dictionary came from. The lexicons were
   built by hand in the `.py` files, which settles that they are the project's own work, though the capitalised
   block still looks generated.
7. **The Kwayedza scraper** should not be used to build a corpus without checking the site's terms and the
   publisher's permission.
