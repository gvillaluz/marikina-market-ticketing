# Handoff: Gate 2, Step 3b (train the model + classify)

**Closed:** built and used; the training it set up produced run 3, which the daily job has used since 2026-12-10 (PR #180). Moved here from `marikina-market-nlp/` on 2026-12-11; the text below is unchanged.

Date: 2026-12-09. Branch: `training-pipeline`. Nothing is committed.
Blueprint: `training-pipeline.md` (Gate 2). Read the root `CLAUDE.md` rules first.

**Status: approved and BUILT 2026-12-09; waiting for the user to run the training.**
- Cutoff decision: **0.5 for every type**, written in `classify`. No `thresholds.json` for now. If the quiz report shows a weak type, a different cutoff gets added later, still before the final exam (Gate 3).
- `scripts/train_model.py` and `classify` are written. There are 4 new tests in `tests/test_predict.py`, skipped until `models/recommendation-model/` exists.
- A dry run with a tiny fake model in a scratch folder went through train, save, fingerprints and the quiz table. Each of the 4 tests failed at least once when `classify` was broken on purpose.
- Still open: the user runs `python scripts/train_model.py` from `marikina-market-nlp/`, then the tests. The "both problems found" test can only pass with the real trained model.
- **First training run (2026-12-09) failed:** the model flagged nothing. Its loss was 0.124, close to the 0.152 of always answering "no", its top score was 0.36, and it picked "Market Rules" for 264 of 488 quiz notes.
- Fixes approved and built:
  1. `train_model.py` weights each type's missed "yes" by its no/yes count (`pos_weight`). It stops if a type has no training notes.
  2. `synthetic_train.csv` now includes the old dataset's validation and test splits: 4,020 notes, up from 2,412.
  3. `data_preprocessing.py` leaves out any picked note that looks like an exam note. This was needed because the new pick included 4 copies or near-copies of Chicago exam notes.
- Data rerun: 4,385 training notes and 682 quiz notes, 0 problems. 61 tests: the data tests pass, and each of the 4 new filter tests failed under a deliberate break.
- Next: the user retrains. Then Claude reruns the 1-minute ranking check on the quiz. The loss numbers are now weighted, so they can't be compared with the first run.

## Where things stand

- Gate 1 passed on 2026-12-09.
- Gate 2 Step 1 is done. `scripts/predict.py` has `cut_note` and `check_weights`, with 14 tests in `tests/test_predict.py`.
- Gate 2 Step 2 is done. The user installed `requirements.txt` into `.venv`: Python 3.12.10, torch 2.7.1+cpu, transformers 4.57.6, scikit-learn 1.9.1. There is no `accelerate`, so training must use a plain torch loop, not `Trainer`.
- Gate 2 Step 3a is done. `scripts/data_preprocessing.py` section 6 builds the practice quiz:
  - It takes 15% of the stories in each type. A story is one Chicago note, or the three language versions of one synthetic note, linked by `scenario_id`.
  - It moves look-alike stories back to training.
  - 51 tests pass, and 8 of 8 deliberate breaks were caught.
- Results of the real run:

  | File | Notes |
  |---|---|
  | `data/training_data.csv` | 3,274 (only 123 are NONE) |
  | `data/tuning_data.csv` | 488: marikina 273, chicago 215 |

  - Look-alike notes moved to training: 71.
  - Check result: 0 problems.
  - The exam fingerprint is still `709bae5c…`.
- Thin spots in the quiz:
  - NONE has only 19 quiz notes.
  - General Penalties and Illegal Vendor have only 3 quiz notes each.
  - The two-type (combo) categories have no quiz notes.

## Plan

### A. New script `scripts/train_model.py`

Write it top to bottom with no functions, in the user's style (see "Rules" below). **The user runs it; Claude does not.**

1. Read `data/training_data.csv`, `data/tuning_data.csv` and the 29 types in `config/taxonomy.csv` (`code` column).
2. Give every note 29 yes/no answers, one per type. A category like `A|B` sets both types to yes. `NONE` sets all 29 to no.
3. Load `intfloat/multilingual-e5-small` as a 29-label model with `problem_type='multi_label_classification'`, which trains with BCEWithLogitsLoss. **The first run downloads about 470 MB from Hugging Face**, so tell the user before they run it.
4. Train with a plain torch loop:
   - 5 passes over the data, in batches of 16
   - a fixed seed, so a rerun gives the same result
   - CPU only
   - Rough time: 15–45 minutes.
5. Score the quiz notes with `classify` (cutoff 0.5). **Never open `data/unseen_test.csv`.**
6. Save into `models/recommendation-model/` (the folder is git-ignored):
   - the model and tokenizer, with `save_pretrained`
   - `manifest.json`: SHA-256 fingerprints of `training_data.csv`, `tuning_data.csv` and the weights file
7. Print each type's quiz precision and recall, so weak types show up before Gate 3.

### B. `classify(descriptions)` in `scripts/predict.py`

This is the third approved function, next to `cut_note` and `check_weights`. It must fit `load_model()` in `description-model/connector/run.py`, which needs `(version, classify, taxonomy)`, and it returns `list[set[str]]`.

1. Cut each note into pieces with `cut_note`.
2. Score every piece with the saved model. A type passes when its score is at least 0.5.
3. Combine the passing types of all pieces of one note, counting each type once.
4. `check_weights` has the final say on `WeightMeasures`:
   - `short`: add it.
   - `not short` or `unproven`: remove it.
   - `''`: leave the model's answer.

### Tests

Add these to `tests/test_predict.py`. They use the trained model, so they can only run after the user has trained it. Hand-derive every expected value.

| Note | Expected | Proves |
|---|---|---|
| `1 kg binili, 850 g sa timbangan bayan` | includes WeightMeasures | the weight check adds the type |
| `1 kg binili, 1000 g sa timbangan bayan` | no WeightMeasures | the weight check removes the type |
| broken reference scale (`sira ang timbangan bayan, 1 kg binili 850 g`) | no WeightMeasures | an unproven weight is never flagged |
| two topics joined by `;` | types from both pieces | combining the pieces works |

- Prove each test can fail by breaking `classify` on purpose, the same way as `breaks.py`: run with `python -B` and clear `__pycache__` first.
- `train_model.py` gets no automatic test, because a test run would need the 470 MB model. Its proof is the quiz report it prints and then Gate 3.

## Rules for this step

- Get plan approval before coding. Explain in plain, non-technical language. The user runs training themselves.
- Code style (memory `nlp-code-style`):
  - single quotes, numbers written inline, few comments
  - `import pandas as pd`
  - top to bottom, with the main work in `try` / `except Exception as e: print(e)`
  - no functions except the three approved ones in `predict.py`
  - beginner-readable, with no dead code
- Ask before adding any package.
- Never touch `data/unseen_test.csv` during training or tuning.
- Never edit `description-model/New Training Model/evaluation/frozen-final-v4/`.
- `data/` and `models/` are git-ignored. Do not commit or push unless asked.
- End with a report of the changes in each file and the manual steps for the user.

## Second training run (2026-12-09)

- With the training fix, the model learned. Loss fell from 1.15 to 0.25. The right type was the top score for 90% of quiz notes (first model: 41%), and the top score was 0.99.
- At the 0.5 cutoff it raised too many false alarms: precision 0.41, recall 0.96, 2.4 flags per note, 20 of 36 clean quiz notes flagged.
- **User chose cutoff 0.9 for every type, picked from the quiz.** `classify` now uses 0.9. Quiz at 0.9: precision 0.87, recall 0.86, 5 of 36 clean notes flagged.
  - Weak types: Advertising (precision 0.54), Entertainment Activities (0.67 / 0.67), Stall Occupancy (precision 0.67), Public Order (recall 0.62), Sanitation (recall 0.69).
- Test `test_types_from_every_piece_are_kept` now FAILS at 0.9: Obstruction scores 0.757 on "nakaharang ang mga sako sa aisle." It is kept as is (not weakened), as a real recall miss.
- Next (user wants to try it): soften the weights and retrain, then pick the cutoff again from the new quiz.

## Softening tries, round closed (2026-12-09)

- Two softer weights were trained and graded on the quiz only (exam not opened). Rule set beforehand: a new model must reach precision >= 0.90 and recall > 0.86 at one cutoff, with no cliff.
  - Square root of no/yes: best 0.6 = precision 0.82, recall 0.87, 1 of 36 clean flagged; top-1 89%. Lost (too many misses).
  - no/yes to the power 0.75: 0.85 = 0.895 / 0.867, 0.86 = 0.906 / 0.850, 7 of 36 clean flagged; top-1 92%. Lost narrowly, and it almost stopped finding Promotions (precision 0.17, recall 0.05).
- **Run 2 kept at cutoff 0.9.** `models/recommendation-model` is run 2 again (identical to `models/recommendation-model-run2/`, kept as the baseline for the next comparison). `train_model.py` is back to `pos_weight=no_counts / yes_counts`. Both softer models were deleted.
- Tests: 56 of 57 pass; `test_types_from_every_piece_are_kept` still fails (known Obstruction miss).
- Next: add the user's 71 real notes (`descriptions.xlsx`: news reports + market reviews) as a third source, retrain with run 2 settings, and compare against run 2 on the new quiz. Fix the "1 and 1/2 kilos" weight bug before Gate 3.

## Run 3: real notes added, kept (2026-12-10)

- 71 real Philippine notes (`descriptions.xlsx`: news reports and market reviews) became a third source, `data/extra/ph_market_notes.csv` (git-ignored). Labels were reviewed one by one against the 29 types. The builder keeps these notes outside the cap of 300 per type. Training has 4,450 notes (61 real); the quiz has 688 (10 real).
- Run 3 used the same settings as run 2; only the data changed. Loss fell from 1.1442 to 0.2359. On its own quiz at 0.9: precision 0.891, recall 0.882.
- Fair comparison: run 2's old split was rebuilt exactly (4,385 / 682) and every quiz note run 2 studied was removed, leaving 577 notes, scored at 0.9.
  - Run 3: precision 0.906, recall 0.879, 3 of 13 clean notes flagged.
  - Run 2: precision 0.868, recall 0.843, 5 of 13 clean notes flagged.
  - Real notes: run 3 had at least one right type on 9 of 10; run 2 on 4.
- The rule was set before the results. Run 3 met it, and **the user kept run 3**.
  - `models/recommendation-model` is run 3.
  - Backups: `models/recommendation-model-run3/` (identical copy) and `models/recommendation-model-run2/`, which can be deleted once the user agrees.
- Tests: 57 of 58 pass. `test_types_from_every_piece_are_kept` still fails: the known Obstruction miss, which stays unchanged.
- Results page for the research paper: https://claude.ai/artifact/H6dqDmyyaQVQEGMTeH2oSM (private).
- Next, each step needing approval:
  1. Fix the weight check reading "1 and 1/2 kilos" as 2 kg.
  2. Plan Gate 3, the one-time exam of run 3 against frozen-final-v4.

## Weight check reads fractions (2026-12-10)

- `check_weights` in `scripts/predict.py` used to read only the last number of a fraction. "1 and 1/2 kilos" came out as 2 kg, and "1/2 kilo" as 2 kg.
- It now reads all of these forms:
  - "1 and 1/2", "1 at 1/2" and "1 1/2", as 1.5
  - a fraction on its own, such as "1/2", as 0.5
  - The whole number counts only in front of a fraction, so notes without fractions behave exactly as before.
- Five new tests in `tests/test_predict.py`, with expected values worked out by hand:
  - All five failed before the fix.
  - Break check: removing the fraction division made 5 tests fail; removing the whole-number part made 3 fail.
- Tests: 62 of 63 pass. The only failure is the known Obstruction miss.
- Not covered yet: weights written in words ("kalahating kilo") or with the "½" symbol.
- The fix changed the weight result of 0 practice-quiz notes, so the quiz results are unchanged. The exam was not opened.
- The results page now shows the current model only (multilingual-e5-small), with no run 2 comparison. The user made the page public.
- Next: plan Gate 3 (needs approval).
