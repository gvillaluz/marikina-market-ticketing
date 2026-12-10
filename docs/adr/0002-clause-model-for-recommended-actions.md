---
status: accepted
---

# Replace the two-stage v4 Recommended Actions model with one clause model trained on multi-market notes

Marikina Public Market's existing records do not include written inspection descriptions, so the delivered `frozen-final-v4` model was trained on self-made synthetic notes taken only from Marikina's Market Code, with the textbook rule pasted after a semicolon (`;`). Because `v4` also excluded uncertain notes from its first classifier, it bolted on a second verifier model and six fixed word rules, causing it to miss short, realistic field notes when the rulebook sentence was absent. At thesis consultation, the panel required the dataset to cover at least two public markets (such as Marikina and Quezon City market and permit rules) alongside external inspection descriptions so it is not biased to Marikina alone, and confirmed that the dataset columns can be trimmed to only the fields available.

We decided (2026-12-08) to build the replacement pipeline in `marikina-market-nlp/` using a manually cleaned 4-column CSV (`description`, `category`, `market`, `language`) and one multilingual clause classifier (`clause_v5`, fine-tuned from `intfloat/multilingual-e5-small`) paired with the automatic clause splitter and deterministic weight/unit checker.

Rules:

- Every training and test `description` is a short, natural inspection observation with no ordinance rulebook sentence pasted onto it.
- The dataset combines external real inspection descriptions mapped to the 29 categories with natural inspector-style notes grounded in at least two cities' public market rules, backed by a Cross-Market Rule Comparison Table showing where those rules share the same common violation categories.
- Only `description` is read by the model at prediction time (`classify(descriptions) -> list[set[str]]`); `market` and `language` live in the CSV only to check and defend multi-market and English/Filipino/Taglish balance.
- Clean inspections, rumours, guesses, check-requests and normal activities with no breach stated are trained directly as `NONE` (all 29 category outputs off), removing the separate verifier model and the six word-patch rules.
- Multi-sentence notes are cut into short one-topic clauses before classification and combined per record afterward; declared-versus-actual measurements (`kg`/`g`, `L`/`mL`, `m`/`cm`) continue to be checked by deterministic unit arithmetic.
- Input stays the written `description` on warnings and tickets only. All 29 Violation Categories, their 1–3 category weights, their 29 English action texts, the 30-day section rollup rules, the PostgreSQL tables, the API, the website and the locked Python 3.12 CPU package list stay unchanged.

## Considered Options

- **Keep `frozen-final-v4` and add more word-patch rules**: rejected, fixed word lists cannot cover casual English, Filipino and Taglish phrasing across 29 categories and hide underlying classifier misses.
- **Generate more Marikina-only synthetic notes with rulebook text attached**: rejected, fails the panel's multi-market requirement and repeats the shortcut that caused `v4` to miss short field notes.
- **Keep the 7-to-9-column dataset files (`ticket_id`, `evidence_quote`, `rule`, `what_went_wrong`, etc.)**: rejected, external datasets only provide inspection descriptions, leaving extra columns blank and unused at prediction time.
- **Let the neural classifier handle weight and unit comparisons on its own**: rejected, small text encoders cannot reliably convert units and compare numbers such as `1 kg` sold versus `850 g` actual (`WeightMeasures`) against `1 kg` sold versus `1000 g` actual (no violation).

## Consequences

- `description-model/New Training Model/evaluation/frozen-final-v4/` remains untouched so `clause_v5` can be compared head-to-head against `v4` on a sealed, never-seen test set (`unseen_test.csv`) before updating `load_model()` in `description-model/connector/run.py`.
- Model weights and raw or unseen CSV files inside `marikina-market-nlp/` must be added to `.gitignore` before datasets or checkpoints are saved locally so large files and test data are never pushed to the public repository; dataset provenance is recorded through SHA-256 fingerprints and source citations.
