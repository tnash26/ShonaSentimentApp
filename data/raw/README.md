# Original data

These files are kept exactly as they were received. **Do not edit them.** A test compares each file's SHA-256 hash
with a recorded value and fails if a single byte changes. Line-ending conversion is switched off for this folder in
`.gitattributes`.

To change how an entry is used, record a decision in `data/review/` and rebuild with
`uv run python scripts/build_processed.py`.

| File | From | Notes |
| --- | --- | --- |
| `ShonaToEnglishTranslation.csv` | Repository, commit `e7c7d91` | Shona-English dictionary. Source not recorded. |
| `englishSentimentDictionary.txt` | Repository, commit `e7c7d91` | English word scores, −5 to 5. Appears to be AFINN-111 (Finn Årup Nielsen, Open Database License 1.0). Not yet confirmed. |
| `shona_sentiment_pos.json` | Repository, commit `e7c7d91` | Positive Shona terms, 0–1. |
| `shona_sentiment_pos_5.json` | Repository, commit `e7c7d91` | The same terms bucketed to 0–4, plus `shasha`. |
| `shona_sentiment_neg_5.json` | Repository, commit `e7c7d91` | Negative Shona terms bucketed to −4–0. |
| `hit400/shona_sentiment_dict_pos.json` | Earlier HIT400 project folder | Identical to `shona_sentiment_pos.json`. |
| `hit400/shona_sentiment_dict_neg.json` | Earlier HIT400 project folder | Negative Shona terms on the original −0.9 to −0.1 scale. The source of the bucketed file above. |
| `hit400/shona_text_with_sentiment_labels.csv` | Earlier HIT400 project folder | 73 sentences labelled positive or negative by the project author. |
| `legacy_stopwords.json` | Extracted from the original `finalApp.py` | The stop-word list exactly as written in the code, including padded and repeated entries. Not used. |

The library scores Shona text from the two `hit400` lexicon files, because they hold the original, finer-grained
scores. The bucketed `_5` files are kept as a record.

The provenance and licence of the dictionary and the English lexicon are still to be confirmed by the project owner.
See `docs/audit.md`, section 6.
