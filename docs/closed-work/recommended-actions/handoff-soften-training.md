# Handoff: soften the training fix (Gate 2, option 2)

**Closed, not used:** tried on 2026-12-09 (square root, then power 0.75); both did worse on the quiz, so the change was undone and run 2's settings kept. Moved here from `marikina-market-nlp/` on 2026-12-11; the text below is unchanged.

Date: 2026-12-09. Branch: `training-pipeline`, main folder (the user rejected worktrees for this work). Nothing is committed.
Read the root `CLAUDE.md` first. Background: `training-pipeline.md` (Gate 2) and `handoff-step-3b.md` (the full story so far).

**Status:** the user wants to try this ("try both, option 1 first"). Option 1 is done. Before changing any code, explain this plan in plain language and get the user's OK.

## Where things stand

- `scripts/train_model.py` trains `intfloat/multilingual-e5-small` as a 29-type yes/no model with a plain torch loop:
  - 5 passes, 16 notes at a time, lr 5e-5, max_length 128, seed 1, CPU
  - Its loss weights each type's missed "yes" by `no_counts / yes_counts` (`pos_weight`). It stops if a type has 0 notes.
  - Section 6 prints a per-type quiz table using `classify`.
  - **The user runs training themselves. Claude never runs it.**
- `scripts/predict.py` `classify` cuts notes into pieces, scores each piece, and flags a type at **score >= 0.9**. Then `check_weights` overrides WeightMeasures.
- Data, already rebuilt and checked (0 problems against the exam):
  - `data/training_data.csv`: 4,385 notes
  - `data/tuning_data.csv` (the practice quiz): 682 notes
  - The exam `data/unseen_test.csv` is unchanged, sha `709bae5c…`. **Never open it during training or tuning.**
- Run 1 (no weights): flagged nothing.
- Run 2 (full weights, the current `models/recommendation-model/`):
  - The right type was the top score for 90% of quiz notes.
  - At 0.5: precision 0.41, recall 0.96, 20 of 36 clean notes flagged. The model became too eager to say yes.
  - The user then picked **0.9** from the quiz:

    | Cutoff | Precision | Recall | Clean notes flagged (of 36) |
    |---|---|---|---|
    | 0.5 | 0.41 | 0.96 | 20 |
    | 0.7 | 0.58 | 0.94 | 15 |
    | 0.8 | 0.70 | 0.92 | 12 |
    | **0.9** | **0.87** | **0.86** | **5** |
    | 0.95 | 0.96 | 0.30 | 0 |

  - Weak types at 0.9:
    - Advertising: precision 0.54
    - Entertainment Activities: 0.67 / 0.67
    - Stall Occupancy: precision 0.67
    - Public Order: recall 0.62
    - Sanitation: recall 0.69
- Tests: 57 run, and 1 fails on purpose. `test_types_from_every_piece_are_kept` fails at 0.9 because Obstruction scores 0.757 on "nakaharang ang mga sako sa aisle.". It is a real recall miss. **Do not weaken or change that test.**

## The plan

1. **Back up run 2:** copy `models/recommendation-model/` to `models/recommendation-model-run2/` (about 470 MB; `models/` is git-ignored). Retraining overwrites the original, and both models are needed for the comparison.
2. **One-line change in `train_model.py`:** use the square root of the weight, `pos_weight=torch.sqrt(no_counts / yes_counts)`. Update the comment above it to match. In this data, Market Rules goes from 11.45 to about 3.4 and Stall Rental from 50.2 to about 7.1.
3. **Dry run with a tiny fake model,** in a scratch folder, before the user spends 45 minutes:
   - Make a 1-layer `BertModel` with a small vocab and save it as `fake-base`.
   - Point a copy of the script at it, using about 3 notes per category.
   - Delete the scratch folder afterwards.
4. **The user retrains:** `python scripts/train_model.py` from `marikina-market-nlp/`, with the `data/` CSVs closed in Excel.
   - Loss values are not comparable with run 2, because the weights differ.
   - The loss should fall from pass 1 to pass 5.
5. **Measure on the quiz only,** with a read-only scratch script that is deleted afterwards. Measure both the new model and run 2:
   - top-1 accuracy
   - for cutoffs 0.5, 0.6, 0.7, 0.8, 0.9 and 0.95: precision, recall, flags per note, and clean (NONE) quiz notes flagged
   - the per-type table at the chosen cutoff (same code as section 6 of `train_model.py`)
6. **Pick the winner from the quiz, never from the exam.** Keep the new model if, at its best cutoff:
   - precision is >= 0.90 and recall is > 0.86 (run 2 at 0.9 had 0.87 / 0.86)
   - and the results change gradually between cutoffs (no cliff like run 2 between 0.9 and 0.95)

   Otherwise restore run 2 by copying `models/recommendation-model-run2/` back, and keep 0.9.

   Then:
   - set the winning cutoff in `classify` (`if score >= ...` and its comment)
   - rerun all tests
   - remove the folder that lost, after the user agrees
7. Report per file. Update `handoff-step-3b.md` and the memory `nlp-retrain-plan.md`.

## Done when

- The user has retrained, and both models have been measured on the quiz.
- The winner and its cutoff are chosen from the quiz and set in `classify`.
- All tests run, and the results are reported honestly. If the "both problems" test still fails, report it as a recall miss; do not fix it by changing the test note.

## Later (not part of this step)

- The user's ~75 real notes (Facebook posts from city offices and Google Maps reviews) become a new training source:
  - remove people's names
  - the team labels them; some (no meat inspection certificate, hot meat, yellow bulbs, contraband meat) need a decision on their type
  - record them in `sources_manifest.md`
- Bug in `check_weights`: "1 and 1/2 kilos" is read as 2 kg, so a short weight becomes 'not short'. This is a separate small task.
- Adding ordinance text as training notes was advised against, because it repeats the old rule-tail failure. Use ordinances only to help write or label notes.
- Gate 3 (the exam, once) and Gate 4 (the daily job). `manifest.json` has no `version` key yet, and `run.py` needs one at Gate 4.

## Rules

- Code style (memory `nlp-code-style`):
  - single quotes, inline numbers, few comments, beginner-readable
  - top to bottom with `try` / `except Exception as e: print(e)`
  - no functions except `cut_note`, `check_weights` and `classify` in `predict.py`
- Explain everything in plain, non-technical language. Get approval before each step, including steps that only run something.
- Ask before adding any package. Never touch `description-model/New Training Model/evaluation/frozen-final-v4/`.
- Do not commit or push unless asked.
- In bash, guard every `rm -rf` on a variable as `"${VAR:?}"`. The safety check blocks unguarded ones.
