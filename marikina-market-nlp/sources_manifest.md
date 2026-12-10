# Sources manifest

Where every dataset in `data/` came from. Fingerprints are SHA-256, taken on 2026-12-09.
The `data/` folder is git-ignored, so the files themselves are not in the repository.

## Used for training (`data/training_data.csv`)

Built by `scripts/data_preprocessing.py` from these two files.

The same script also builds the practice quiz, `data/tuning_data.csv` (section 6 Split): 15% of the stories in each type are held back for tuning the cutoffs. A story is one Chicago note, or the tl, en and taglish versions of one synthetic note (same `scenario_id`). A quiz story that is a near-copy (85% similar) of any other story's note is moved back to training. Before the split, any picked note that copies or nearly copies (85% similar) an exam note is left out, so the exam stays fixed and training works around it. The latest 2026-12-09 run (with the extra synthetic notes): 4,385 training notes (marikina 2,949, chicago 1,436), 682 quiz notes (marikina 472, chicago 210), 4 exam look-alikes left out, 91 look-alike notes moved to training, 0 problems. The first run of the day had 3,274 training and 488 quiz notes.

### Chicago inspections: `data/violation.csv`

- Source: Kaggle, https://www.kaggle.com/datasets/chicago/chicago-food-inspections (City of Chicago food inspections).
- Used columns: `inspector_comment` (the note) and `point_id` (the Chicago violation number, turned into our types by `config/code_map.csv`).
- Fingerprint: `ff049e635684d65828fc65b8e4825042ce6f53b373068f2f6428800bbf4a099c`

### Synthetic Marikina notes: `data/synthetic/synthetic_train.csv`

- Source: the **train, validation and test splits** of `marikina_synthetic_dataset_v2`, from `description-model/New Training Model/marikina_synthetic_dataset_v2-20261206T065941Z-1-001.zip`: 4,020 notes, 1,340 stories, all 29 types. `train_fit.jsonl` is left out because all 2,340 of its notes repeat the train split.
- Until 2026-12-09 only the train split was used (2,412 notes, still the first rows of the file). The validation and test splits were added after the first training run flagged almost nothing. Before adding them we checked that they share no stories with the train split and that none is an exact copy of an exam note.
- Fingerprint of the CSV: `7b013bc28084176bb0b9076596f0ff0c7feb63356b3f0e1b28b9d817528387b5`
- Converted to CSV with the columns `description`, `expected_codes`, `expected_decision`, `language` and `scenario_id`. `scenario_id` was added on 2026-12-09 so the quiz split keeps the three language versions of a note together.
- Zip fingerprint: `b27451058952b28ab31d40420420fda93b4b1d2a22d193042f1b07ebf021d5aa`

## The exam (`data/unseen_test.csv`)

- Fingerprint: `709bae5c1a40cd5af6d18b065e447c50dd17670ffb54e188ac8920f49d37e2f2`
- 301 notes: marikina 241, chicago 60; en 168, tl 75, taglish 58; 40 CLEAN, 41 UNSURE.
- Checked by section 8 of `scripts/data_preprocessing.py` on 2026-12-09: 0 problems, no copies or near-copies of training or quiz notes.

It was built once by hand (no script), from three parts in `data/unseen/`:

1. **Old locked test notes**, `test-notes.csv`: 200 notes (160 with problems, 40 clean), copied unchanged from `mmt-unseen-data-test/description-model/unseen-data-test/test-notes.csv` (locked in commit f3991b5). Fingerprint of both: `fde627a6a17ee19499d21c00ab3968658e1a576182de613ae13b2bbc2461be43`.
   Converted as: category = `expected_codes`, or `CLEAN` when `expected_decision` is `clear`; market = `marikina`; language `fil` becomes `tl`.
2. **Chicago notes**, `chicago_notes.csv`: 60 notes, 10 per type (DressCode, Lighting Facilities, Market Rules, Permit & Licensing, Sanitation, Utilities), taken from `data/unused_notes.csv` (Chicago notes the training pick left out) and read by hand. Removed: notes saying the problem was already fixed, notes that only fit restaurants or schools, unclear notes, and Chicago "certified food manager" notes. 9 notes were swapped on 2026-12-09 because they were near-copies of training notes.
3. **Unsure notes**, `unsure_notes.csv`: 41 rumors and guesses written by the team (tl 22, taglish 11, en 8), category `UNSURE`, market `marikina`. A stall name was replaced with `[stall]`.

## Downloaded but not used yet

### For later tries, in `data/extra/`

- Minneapolis: `minneapolis_food_inspections.csv`, from https://services.arcgis.com/afSMGVsC7QlRK1kZ/ArcGIS/rest/services/Food_Inspections/FeatureServer
- Louisville: `louisville_inspection_violations.csv`, from https://catalog.data.gov/dataset/louisville-metro-ky-environmental-health-bulk-data-inspection-violations
- Durham: `durham_food_inspection_violations_2017.xlsx`, ArcGIS item `39666133667249739fd87fabaae0a8cb`

### Other

- `data/Food_Service_Establishment__Last_Inspection.csv`: New York State food service inspections. Exact download page not recorded. Not used.
