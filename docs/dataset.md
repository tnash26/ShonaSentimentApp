# Dataset quality report

Measured on the files at commit `e7c7d91`. No data file was changed.

Where this report says an entry "looks wrong", that is a flag for a Shona speaker to review. It is not a correction,
and no replacement word, translation or score is proposed here.

## 1. Shona-English dictionary (`ShonaToEnglishTranslation.csv`)

1,473 data rows. UTF-8 with a byte-order mark, Windows line endings. Every row parses to three fields.

| Check | Result |
| --- | --- |
| Exact duplicate rows | 240. They fall in runs: a block of entries appears, then repeats a few lines later (first repeat at line 243, last at line 1452). |
| Rows left after removing exact duplicates | 1,233 |
| Distinct headwords | 1,207 |
| Headwords with more than one tag | 18, for example `chena` (JJ, VB), `dema` (JJ, NN), `sei` (INT, PR). Some of these may be correct. |
| Missing headword | 2 rows: line 546 (`VB`, "sing (H)") and line 573 (`NN`, "tortoise (HH)"). Each follows a word with a different tone pattern, so the headword was probably meant to repeat the line above. For review. |
| Missing tag or gloss | None |
| Stray whitespace | None |
| Verb stems written with a leading hyphen | 294, such as `-bata`. The tokenizer strips punctuation, so these cannot match as written. |
| Capitalised headwords | 30: months, weekdays and proper nouns such as `Chikumi`, `Kristu`. |
| Multi-word headwords | 18, such as `chiremba wemazino`. |
| Headwords with alternatives in one cell | 3: `herikoputa/chikopokopo`, `shoko/soko`, `zam(u)`. |
| Headwords containing a letter not used in standard Shona spelling | 1: `flvha`. Probably a typing error. For review. |
| Glosses listing several meanings with `;` | 182 |
| Glosses carrying a tone note such as `(HL)` | 16. Tone is mixed into the English column. |
| Sort order | Not fully alphabetical. |

### Part-of-speech tags

Nineteen different tags from at least two tagging schemes are mixed together.

| Tag | Rows | Issue |
| --- | --- | --- |
| NN | 1,023 | |
| VB | 372 | |
| JJ / ADJ | 34 / 3 | Two tags for adjectives. |
| ADV / RB | 10 / 3 | Two tags for adverbs. |
| CD / NUM | 4 / 3 | Two tags for numbers. |
| CC / CONJ | 2 / 2 | Two tags for conjunctions. |
| PR, INT, IN, WP, MD, DT, NP | 4, 4, 2, 1, 1, 1, 1 | |
| `NN; VB` / `NN/VB` | 2 / 1 | Two tags in one cell, written two ways. |

The app's tag filter keeps 1,456 rows and drops the 17 tagged CC, WP, RB, PR, IN, MD, NP, `NN/VB` and `NN; VB`.
It keeps the second spelling of each pair (ADJ, CONJ, NUM) but drops RB and CC, which shows the filter and the data
were never reconciled.

## 2. English sentiment lexicon (`englishSentimentDictionary.txt`)

2,477 entries, no duplicates, no malformed lines.

| Check | Result |
| --- | --- |
| Score range | −5 to +5, all integers |
| Score distribution | 1,598 negative, 878 positive, 1 zero |
| Multi-word entries | 15. Unreachable with the current tokenizer. |
| Non-ASCII entries | 1 (`naïve`). Misread on Windows because the file is opened without an encoding. |

This file is in good condition. Its only open question is licensing (see `audit.md`, section 6).

## 3. Shona sentiment lexicons

| Check | `pos.json` | `pos_5.json` | `neg_5.json` |
| --- | --- | --- | --- |
| Entries | 232 | 233 | 126 |
| Duplicate keys | 0 | 0 | 0 |
| Score scale | 0.01 to 0.9 | 0 to 4 | −4 to 0 |
| Zero scores | 0 | 7 | 3 |
| Multi-word keys | 56 | 56 | 16 |
| Capitalised keys | 0 | 0 | 49 |
| Read by the code | No | Yes | Yes |

### Findings

1. **Sixteen words appear in both the positive and negative lexicon** with opposite scores:
   `hupenyu`, `kubvumirana`, `kuchema`, `kudzorera`, `kudzosera`, `kufarira`, `kugarisana`, `kumhanya`, `kunamata`,
   `kupedzisira`, `kupfimba`, `kupisa`, `kushaikwa`, `kushandiswa`, `kutenderera`, `kutungamirira`.
   Each needs one decision: positive, negative, neutral, or context-dependent.

2. **Ten entries have a score of 0**, so they do nothing: `kutsva`, `varombo`, `panorarama`, `mangwanani`, `mwana`,
   `takunda`, `mwari` (positive file) and `Zvinyadzi`, `Funga`, `Kana` (negative file).

3. **The two positive files disagree about scale.** `pos_5` is not `pos` multiplied by a constant: 0.5 maps to 2,
   0.6 to 3, 0.7 and 0.8 both to 4. Seven entries that have small positive scores in `pos.json` are 0 in `pos_5`.
   `shasha` exists only in `pos_5`. One of the two files should become the source and the other be retired.

4. **A block of the negative lexicon looks generated rather than curated.** The 49 capitalised keys sit together and
   run through the alphabet in order, one word per letter: B to Z, then U to Z, then A to T (`Banga`, `Chihure`,
   `Dzokera`, `Eheka`, `Fuka`, `Gumira`, `Hwerera`, `Jekiseni`, `Kugumha`, `Lunga`, … `Xhosa`, `Yimuphi`). Six contain L, Q or X, which standard Shona spelling does not use:
   `Lunga`, `Qokera`, `Xifuzo`, `Xhosa`, `Lobengula`, `Qhawe`. Several are names of a people, a historical person or
   a food (`Xhosa`, `Lobengula`, `Sadza`) carrying a negative score. Scoring a people's name as negative would be a
   serious fault in a customer-facing product. This block should stay out of scoring until reviewed.

5. **Fifty of the 56 positive phrases follow a template**: a verb followed by `zvakanaka`, `kunashe`, `kwemombe`,
   `kumwe`, `kuzadzikira` or `kwete` (for example `kufarira kwemombe`, `kubatsira kwete`). A Shona speaker should
   confirm these are real expressions with the stated sentiment.

6. **Some polarities look wrong on their face and need a speaker's check.** Examples: `kuparadza`, `kushaikwa` and
   `kuchema` are scored positive; `kugona`, `kunamata`, `kugarisana` and `hupenyu` are scored −4. The 16 conflicts in
   finding 1 overlap with this list.

7. **The lexicons and the dictionary barely overlap.** Of 177 single-word positive keys, 15 are dictionary headwords.
   Of 110 single-word negative keys, 1 is. The dictionary stores stems (`-fara`) and the lexicons store infinitives
   (`kufara`), so linking them needs the morphology work in the roadmap.

### What can match today

| | Positive | Negative |
| --- | --- | --- |
| Entries in file | 233 | 126 |
| Multi-word (cannot match) | 56 | 16 |
| Capitalised (cannot match) | 0 | 49 |
| Shadowed by the positive file | — | 16 |
| Reachable | 177 | 45 |
| Reachable with a non-zero score | 170 | 45, all scored with the wrong sign |

## 4. Stop-word list (in code)

71 entries, 52 distinct after trimming. 18 are padded with spaces and cannot match. None collide with a lexicon
entry. The list is unused. It should move to a data file and be reviewed before use; note that `kana` is in the
stop-word list and, as `Kana`, in the negative lexicon.

## 5. Review queue

These are the items that need a Shona speaker. Nothing will be changed in the original files; decisions are recorded
in a separate review file and applied only to the processed copies.

| Item | Count |
| --- | --- |
| Words in both sentiment lexicons | 16 |
| Capitalised negative block | 49 |
| Templated positive phrases | 50 |
| Zero-score entries | 10 |
| Dictionary rows with no headword | 2 |
| Dictionary headwords with conflicting tags | 18 |
| Dictionary headword `flvha` | 1 |
| Stop-word list | 52 |

## 6. Evaluation data

The repository holds none. The earlier project folder holds 73 hand-labelled sentences, described and measured in
`prior-work.md`. A dependable accuracy figure still needs a larger, manually labelled set of real Shona and mixed
Shona-English sentences. This cannot be generated by a model without defeating its purpose. See the testing
strategy in `architecture.md`.
