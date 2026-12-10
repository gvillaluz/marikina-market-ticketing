# Recommended Actions Training Pipeline & Manual Data Cleaning Guide (`recommendation_model`)

> **Note (2026-12-11):** the old model folder `description-model/` mentioned throughout this guide was removed. The connector it mentions now lives in `marikina-market-nlp/connector/`.

This guide explains how to build the multi-market dataset, clean every row manually, and write the replacement `recommendation_model` model inside `marikina-market-nlp/` for the **Recommended Actions** feature — without breaking the database, API, website, or mobile app.

---

## 1. Why the Old `frozen-final-v4` Model Failed

Checking the delivered code and sample data in `description-model/` showed three concrete reasons `frozen-final-v4` misses real-style inspection notes:

1. **Marikina-only synthetic notes with textbook rules pasted at the end:**
   Because Marikina Public Market's historical records do not store written inspection descriptions, the old training set was generated from Marikina's Market Code alone and pasted the ordinance rule right after a semicolon (`;`) — for example:
   `"nagbebenta ang tindero nang naka-sando; kailangang may manggas ang damit ng tindero habang nagtitinda; bawal ang sando"`.
   The classifier learned to wait for that textbook rule sentence instead of reading the actual observation. When tested on short, realistic field notes without rulebook text, it missed most of them.
2. **Uncertain notes were left out of Stage 1 and patched with a second model + word lists:**
   `scripts/setfit_v2.py` blocked `NONE`/uncertain rows from Stage 1 training (`ValueError("abstention rows cannot be used for fitting")`) and trained on whole multi-sentence paragraphs. To stop false alarms afterward, `v4` stacked a second verifier model (`global_verifier_cutoff = 0.99999976`) plus six fixed word-matching patches (`targeted_v4.py`). Whenever a real note was short or phrased naturally, the verifier rejected it.
3. **Extra CSV variables made outside datasets unusable:**
   Old templates asked for 7 to 9 columns (`ticket_id`, `record_id`, `group_id`, `evidence_quote`, `evidence_state`, `rule`, `what_went_wrong`, `how_observed`). Real outside inspection datasets only give you a written description, leaving those extra fields blank — even though `classify(descriptions)` never reads any of them at prediction time.

---

## 2. System Boundaries That Must Not Change

When you inspect and write the code manually in `marikina-market-nlp/`, keep these production boundaries fixed so nothing in the rest of the system breaks:

- **Input stays written `description` only:** `description-model/connector/run.py` reads `SELECT id, market_section_id, type, description, issued_at FROM tickets` over the last 30 days. Ticked ordinances on a ticket are ignored.
- **Same Python function signature for the daily job:** `load_model(model_dir)` in `description-model/connector/run.py` returns `(model_version, classify, taxonomy)` where `classify(descriptions: list[str]) -> list[set[str]]` returns one set of exact category codes (or an empty `set()`) per description.
- **Same 29 Violation Categories, weights, and action sentences:** Every `code`, `severity` weight (`1` to `3`), and `action_template_en` in `description-model/New Training Model/config/taxonomy.csv` stays unchanged.
- **Same 30-day section scoring rules (`description-model/connector/recommendations.py`):**
  - A category needs at least **2 records** (`MINIMUM_RECORDS = 2`) in the same market section within 30 days to generate a Recommended Action card.
  - Warnings count at **half weight** (`0.5 * category weight`); Tickets count at **full weight** (`1.0 * category weight`).
  - **Section Risk Level:** `High` (`score >= 14`), `Moderate` (`8 <= score < 14`), `Low` (`score < 8`). *(Separate from a ticket's 1–5 Market Code Severity Level.)*
  - **Pattern Confidence:** `High` (`>= 8` records in that section), `Moderate` (`5–7`), `Low` (`<= 4`).
- **No database, API, web, or mobile changes:** PostgreSQL tables (`recommendation_runs`, `recommendation_findings`, `section_recommendations`), `marikina-market-api/`, `marikina-market-web/`, and `marikina-market-mobile/` stay untouched.
- **Same locked Python 3.12 CPU packages:** Run on the existing CPU package set (`torch 2.7.1+cpu`, `transformers 4.57.6`, `sentence-transformers 4.1.0`, `scikit-learn 1.9.1`, `numpy 2.5.4`, `psycopg 3.2.10`) with `intfloat/multilingual-e5-small`. Do not add new packages without explicit approval.
- **Keep `frozen-final-v4/` untouched:** Never edit or overwrite `description-model/New Training Model/evaluation/frozen-final-v4/`. You need it intact to run a fair head-to-head comparison against `recommendation_model`.

---

## 3. Recommended Folder Layout Inside `marikina-market-nlp/`

Organize your manual work inside `marikina-market-nlp/` like this:

```text
marikina-market-nlp/
├── training-pipeline.md          # This blueprint and manual cleaning guide
├── config/
│   └── taxonomy.csv              # Exact copy of the 29 categories, weights, and actions
├── data/                         # MUST BE GIT-IGNORED before placing CSVs here
│   ├── sources_manifest.md       # Citations, links, licenses, and Cross-Market Rule Table
│   ├── training_data.csv         # ~1,500 manually cleaned 4-column training rows
│   ├── unseen_test.csv           # Sealed ~120–200 never-seen 4-column test rows
│   └── unseen_synthetic_backup.csv # Optional backup synthetic test notes (kept separate)
├── src/
│   ├── splitter.py               # Cuts multi-sentence notes into short one-topic clauses
│   ├── unit_checker.py           # Exact number & unit comparison for WeightMeasures
│   ├── classifier.py             # Single multilingual-e5-small 29-label model
│   └── predict.py                # Runs splitter + unit_checker + classifier -> list[set[str]]
├── scripts/
│   ├── validate_dataset.py       # Checks 4 columns, 29 category spellings, and leakage
│   ├── train_recommendation_model.py        # Trains recommendation_model and tunes per-category cutoffs
│   └── evaluate_unseen.py        # Compares frozen-final-v4 vs. recommendation_model on unseen_test.csv
└── models/                       # MUST BE GIT-IGNORED before saving trained weights
    └── recommendation-model/                # Saved weights, thresholds.json, and SHA-256 manifest.json
```

> **Important Git safety check before creating `data/` or `models/`:**
> Right now `.gitignore` at the repo root only ignores `/description-model/New Training Model/`. Before saving any CSV datasets or trained model weights inside `marikina-market-nlp/`, add `/marikina-market-nlp/data/` and `/marikina-market-nlp/models/` to `.gitignore` so large model weights and your sealed test set are never pushed to the public GitHub repository.

---

## 4. How `recommendation_model` Works End-to-End (Live Feeding vs. Manual CSV)

You do **not** need a second verifier model or word-patch rules when training and live prediction match each other at the **clause (one-topic piece)** level:

1. **Step 1 — Automatic Sentence Cutter (`src/splitter.py`):**
   In the live system, an enforcer might type two violations in one ticket note separated by `;`, `.`, `/`, numbered items `(1) (2)`, a new line, or words like `"tapos"`, `"bukod dito"`, or `"in addition"`.
   `splitter.py` (reusing the boundary logic in `description-model/New Training Model/candidates/evidence35/src/incidents.py`) automatically cuts a long note into short one-topic pieces before feeding them to the model — while keeping paired weight measurements together in one piece.
2. **Step 2 — Deterministic Weight & Unit Checker (`src/unit_checker.py`):**
   Text models are bad at mental math. `unit_checker.py` (reusing `reweigh.py` and `description_evidence.py`) converts compatible units (`1 kg = 1000 g`, `1 L = 1000 mL`, `1 m = 100 cm`) and compares what was sold/declared against what was actually measured on a working reference scale:
   - `"1 kg declared, 850 g on timbangan bayan"` -> `850 < 1000` -> flags `WeightMeasures`.
   - `"1 kg declared, 1000 g on timbangan bayan"` -> `1000 == 1000` -> **blocks** any false `WeightMeasures` flag.
   - `"timbangan bayan was broken"` or `"tare weight not checked"` -> abstains (no violation proved).
3. **Step 3 — One Multilingual Clause Classifier (`src/classifier.py`):**
   Fine-tunes `intfloat/multilingual-e5-small` directly on your cleaned short rows with **29 independent yes/no outputs** (one per category, trained with `BCEWithLogitsLoss`, which already includes clean and uncertain `NONE` rows as all 29 outputs turned `0`).
   - Reads English, Filipino, and Taglish automatically from `description` alone.
   - Checks each category's score `0.0–1.0` against its tuned validation threshold. If none cross their threshold, the clause produces `{}` (no finding).
4. **Step 4 — Ticket Rollup (`src/predict.py`):**
   Combines (unions) the category codes found across all pieces of one ticket so each category is counted at most once per ticket, returning `list[set[str]]` to `connector/run.py`.

---

## 5. The 4-Column CSV Rules (`description`, `category`, `market`, `language`)

Both `training_data.csv` and `unseen_test.csv` use the **exact same 4 columns** (UTF-8 CSV with header row). There are zero optional columns and zero blank cells.

| Column | What to put in it | Read by the model at runtime? |
| --- | --- | --- |
| `description` | One short, natural inspection observation (no pasted ordinance rule text, no real person/shop names — use `[stall]`). | **Yes — the only input read by `classify()`** |
| `category` | Exact category code(s) from Section 8 below, or `NONE` in training (`CLEAN` / `UNSURE` in unseen test). | **Target answer** during training/testing |
| `market` | Short source tag showing which city market's rules or outside inspection dataset the row came from (e.g., `marikina`, `quezon_city`, `external_sanitation`, `external_market`). | **No** — used to audit and prove multi-market balance to your panelist |
| `language` | `en`, `tl`, or `taglish`. | **No** — used to audit language balance |

### Allowed values in `category`

- **Single violation (most rows):** One exact code from the 29 categories — for example, `Sanitation` or `DressCode`.
- **Two violations in one inseparable short phrase (~10–15% of positive rows):** Join the exact codes with `|` and no extra spaces — for example, `Vendor Identification|DressCode` for `"walang suot na ID at naka-sando habang nagtitinda"`. *(If the note has `;` or `.` separating two topics, split it into two separate rows instead!)*
- **No violation proved:**
  - In **`training_data.csv`**, write **`NONE`** whenever no violation should be flagged (confirmed clean stall, rumor/guess, request to check, or a normal activity where nothing wrong is stated).
  - In **`unseen_test.csv`**, split no-violation rows into **`CLEAN`** (stall inspected and confirmed compliant) and **`UNSURE`** (rumor, guess, `"baka..."`, `"pakicheck..."`, or incomplete note). Both require the model to output `{}` (nothing flagged), while letting your test report show clean-stall false alarms separately from uncertain notes.

### Target dataset sizes

1. **`training_data.csv` (~1,500 rows total):**
   - **~40–50 varied rows per category** across all 29 categories (~1,250 positive rows, including ~10–15% natural two-category `CategoryA|CategoryB` short phrases).
   - **~250 `NONE` rows** (~70 clean inspection notes, ~90 guesses/rumors/check-requests, and ~90 normal market activities where no breach is stated, such as `"may kumakanta sa puwesto"` without saying approval is missing, or `"1 kg binili, 1000 g sa timbangan bayan"`).
2. **`unseen_test.csv` (~120–200 rows, sealed BEFORE training):**
   - At least **3–5 fresh, never-seen rows per category**, plus **~20 `CLEAN`** rows and **~25 `UNSURE`** rows, covering at least 2 markets and covering `en`, `tl`, and `taglish` — including short 2–5 word notes and tricky weight/unit pairs (`1 kg` vs `1000 g` and `1 kg` vs `870 g`).
   - **Golden rule:** Lock `unseen_test.csv` before training. Never copy, translate, or lightly reword a row from `training_data.csv` into `unseen_test.csv`.

### Sample CSV snippet (`training_data.csv`)

```csv
description,category,market,language
walang nakapaskil na business permit sa puwesto,Permit & Licensing,quezon_city,tl
raw chicken stored uncovered beside ready-to-eat food at [stall],Sanitation,external_sanitation,en
paninda nakausli na sa gitna ng daanan ng mamimili,Obstruction,marikina,tl
nagtitinda sa [stall] nang walang ID at naka-sando lang,Vendor Identification|DressCode,marikina,taglish
baka madaya yung timbangan sa [stall] pakicheck mamaya,NONE,quezon_city,taglish
routine check completed at [stall] with permits displayed and aisle clear,NONE,external_market,en
```

---

## 6. Multi-Market Dataset Guide (Satisfying Your Panelist's Requirement)

At consultation, your panelist explained three key points:
1. Outside datasets with fewer variables are fine — we adjusted the CSV so only `description` is needed from them.
2. Your dataset must cover **at least 2 markets** (for example, **Marikina** and **Quezon City**, plus any real outside inspection datasets) so it is not biased to Marikina Market alone.
3. Where real written market notes are unavailable, **filling rows with synthetic/human-written notes is allowed as long as they are grounded in the other market's rules too** — and backed by a rule comparison showing that common market violations apply across public markets.

Follow these three steps to build and defend that dataset cleanly:

### Step A — How to pull rows from outside real inspection datasets

Public datasets from food/sanitation inspections, public market enforcement logs, or business-permit inspections usually have columns like `FacilityName`, `InspectionDate`, `RuleCode`, `InspectorComments`, `Score`.

1. **Copy only the written observation column** (for example, `InspectorComments` or `ViolationDescription`) into `description`. Ignore all their extra columns.
2. **Keep only rows that truly match one of the 29 market categories** (such as `Sanitation`, `Permit & Licensing`, `Obstruction`, `WeightMeasures`, `Stall Construction`, `Utilities`, `Lighting & Energy`, `Lighting Facilities`, `Price Monitoring`) or represent a genuine clean market/stall check (`NONE` / `CLEAN`).
3. **Delete non-market laws completely:** If an outside dataset has rows about hotel swimming pools, school cafeterias' nutrition labels, elevator certificates, or hospital waste, **delete those rows**. Never label non-market violations as `NONE`, or you will accidentally teach the model to ignore real violations.
4. **Strip foreign law codes and real names:** Delete prefixes like `"NYC Health Code §81.09:"` or `"Ord. 2019-44 Sec. 4:"`, and replace real store names, owner names, plate numbers, or phone numbers with `[stall]`.
5. **Fill columns 2–4:** Write the exact Marikina `category` code, set `market` (e.g., `external_sanitation`), and set `language` (`en`).
6. **Cite every outside dataset in `marikina-market-nlp/data/sources_manifest.md`:** Record the dataset title, source organization/link, license (public domain / open data), date downloaded, and how many rows you extracted.

### Step B — Build your Cross-Market Rule Comparison Table ("At Least 2 Markets")

Download at least one other Philippine city's official Market Code / public market & permit ordinance (your panelist specifically suggested **Quezon City's Market Code / permit & violation rules** alongside **Marikina's Market Code, Ordinance 011 Series 2014**).

In `marikina-market-nlp/data/sources_manifest.md` (and in your thesis manuscript), fill out a comparison table like this to prove that the violation categories are shared across public markets:

| Violation Category (`taxonomy.csv`) | Marikina Market Code (Ord. 011, s. 2014) | Market #2 (e.g., Quezon City Market / Permit Rules) | Outside Inspection Dataset Used? | Why It Generalizes Across Markets |
| --- | --- | --- | --- | --- |
| `Permit & Licensing` | Selling or operating without valid Mayor's / business permit | Operating a market stall without current city business/mayor's permit | Yes (permit logs) | Every LGU public market requires an active permit matching the stall's scope |
| `Obstruction` | Merchandise, boxes, or tables extending into aisles or exits | Blocking public market walkways, passages, or public ways | Yes | Aisle and walkway clearance is enforced in all public markets |
| `Sanitation` | Unsanitary stall, uncovered food, pests, improper waste disposal | Sanitary permit & food-hygiene violations in market stalls | Yes (sanitation logs) | Standard food-safety and stall-cleanliness duties across markets |
| `WeightMeasures` | Uncalibrated, tampered, or short-weighing scales | Defective, unsealed, or short-weighing market scales | Optional + unit math | Regulated across Philippine public markets (Timbangan ng Bayan standard) |
| *(Continue for the remaining categories)* | ... | *(Note matching rule, or note if Marikina-specific)* | ... | ... |

*(If a small handful of the 29 categories are specific to Marikina's Market Code while 20+ categories match Quezon City / other LGU market codes directly, state that honestly in the table — your panelist explicitly noted `"Permit, mostly applicable sa all. Blocking... applicable din yan sa all. Pag parehas ng rules, mas maganda."`)*

### Step C — How to write/fill rows from Market #2's rules WITHOUT repeating `v4`'s mistake

When you write rows based on Quezon City's (or another market's) rules to fill categories that lack real written logs:

- **NEVER paste the ordinance rule into `description`:**
  - **Wrong (`v4` trap):** `"may mga kahon sa aisle ng stall; ipinagbabawal sa Quezon City Market Code ang pagharang sa daanan ng mamimili"`
  - **Right (`recommendation_model` style):** `"nakaharang sa daanan yung mga kahon ng prutas mula sa [stall]"`
- **Vary length and phrasing naturally across rows for the same category:**
  - Include **short 2–5 word notes** (`"expired na mayor's permit"`, `"madumi at mabaho yung kanal ng puwesto"`, `"sira ang ilaw sa stall"`).
  - Include **plain 1-sentence notes** in Filipino (`tl`), Taglish (`taglish`), and English (`en`).
  - Tag `market` accurately (`quezon_city` for notes written from QC's market rules, `marikina` for notes written from Marikina's rules).

---

## 7. Step-by-Step Before-and-After Manual Cleaning Guide

When cleaning rows in Excel, Google Sheets, or VS Code before saving `training_data.csv`, apply these 8 concrete patterns:

| Case | Raw / Uncleaned Row ("Before") | Cleaned Row(s) in `training_data.csv` ("After": `description`, `category`, `market`, `language`) | Why |
| --- | --- | --- | --- |
| **1. Strip old `v4` rulebook tails** | `"walang suot na ID ang tindero; kailangang nakasuot palagi ng opisyal na market ID habang nagtitinda"` | `walang suot na ID ang tindero`, `Vendor Identification`, `marikina`, `tl` | Deletes everything from `;` onward where the textbook rule was pasted. |
| **2. Clean outside dataset log + remove names & foreign section codes** | `"Sec. 44-12 Breach: Maria's Meat Shop left raw pork uncovered on warm counter with flies."` | `left raw pork uncovered on warm counter with flies at [stall]`, `Sanitation`, `external_sanitation`, `en` | Strips foreign code `Sec. 44-12`, replaces shop name with `[stall]`, maps to `Sanitation`. |
| **3. Delete non-market rows from outside datasets** | `"Hotel swimming pool pH level measured below state minimum."` | *(Delete row completely — do NOT add to CSV)* | Not a public market situation. Putting it under `NONE` would confuse the model. |
| **4. Split multi-sentence notes into 1-topic rows** | `"Expired ang sanitary permit ng tindahan; nakaharang din ang mga sako ng bigas sa aisle."` | **Row 1:** `expired ang sanitary permit ng [stall]`, `Permit & Licensing`, `quezon_city`, `taglish`<br>**Row 2:** `nakaharang ang mga sako ng bigas sa aisle`, `Obstruction`, `quezon_city`, `taglish` | Live `splitter.py` cuts at `;` and `.`, so each training row should hold one topic. |
| **5. Keep inseparable 2-violation short phrases with `\|`** | `"nagtitinda nang walang ID at naka-tsinelas lang"` | `nagtitinda nang walang ID at naka-tsinelas lang`, `Vendor Identification\|DressCode`, `marikina`, `tl` | No punctuation cut point; teaches the classifier multi-label output on tight phrases. |
| **6. Keep short 2–4 word direct observations** | `"sobrang dumi ng puwesto"` | `sobrang dumi ng puwesto`, `Sanitation`, `quezon_city`, `tl` | Directly states an observed violation — label the real category, **not** `NONE`. |
| **7. Label guesses, rumors, and check-requests as `NONE`** | `"sabi ng katabing tindera baka daya daw ang timbangan sa [stall], pakicheck"` | `sabi ng katabing tindera baka daya daw ang timbangan sa [stall], pakicheck`, `NONE`, `marikina`, `taglish` | Rumor + check-request, not a confirmed violation. *(Use `UNSURE` if in `unseen_test.csv`.)* |
| **8. Normal activity with no breach stated vs. breach stated** | **A:** `"may kumakanta sa puwesto"`<br>**B:** `"nagpa-live band sa puwesto nang walang approval ng market office"` | **A:** `may kumakanta sa puwesto`, `NONE`, `marikina`, `tl`<br>**B:** `nagpa-live band sa puwesto nang walang approval ng market office`, `Entertainment Activities`, `marikina`, `taglish` | Singing alone violates nothing; holding an unapproved event violates `Entertainment Activities`. |

### Quick manual cleaning checklist before saving

- [ ] Every row has all **4 columns** filled (`description`, `category`, `market`, `language`) — no blank cells.
- [ ] If a `description` contains a comma `,`, wrap that `description` in double quotes `"..."` (Excel and Google Sheets do this automatically when exporting CSV).
- [ ] No `description` contains a pasted rulebook sentence (`"kailangang..."`, `"ipinagbabawal ng ordinansa..."`, `"vendors are required by section..."`).
- [ ] No real vendor names, shop names, phone numbers, or plate numbers remain (replaced with `[stall]`).
- [ ] Every `category` matches the exact spelling and capitalization in Section 8 below (watch out for **`WeightMeasures`** and **`DressCode`**, which have **no space**).

---

## 8. Complete 29-Category Quick-Reference Table (`taxonomy.csv`)

Type the **Exact `category` Code** column character-for-character when labeling your CSV.

> **Watch the spelling on two codes:** **`WeightMeasures`** (no space, no `&`) and **`DressCode`** (no space). Every other multi-word code has spaces, and four codes use ` & ` (`Permit & Licensing`, `Lighting & Energy`, `Signage & Streamers`, `Market Fees & Surcharges`).

| # | Exact `category` Code | Weight | Plain Meaning | Short Example That Counts | When to Mark `NONE` Instead (Common Trap) |
| --- | --- | --- | --- | --- | --- |
| 1 | `Vendor Identification` | 2 | Person actively selling has no official vendor ID, expired/borrowed ID, or refuses to wear/display it. | `"nagtitinda nang walang suot na vendor ID"` | Shopper or bystander has no ID; porter ID issue (use `Porter Regulation`). |
| 2 | `Permit & Licensing` | 3 | Missing, expired, or mismatched Mayor's/business/sanitary permit or selling outside permitted scope. | `"expired na ang mayor's permit ng [stall]"` | Inspector only writes `"pakicheck kung may permit"` without checking. |
| 3 | `Sanitation` | 3 | Dirty stall, spoiled/uncovered food, pests, unhygienic food handling, trash or foul waste left at stall. | `"sobrang dumi ng puwesto at nilalangaw ang karne"` | Wet floor during normal scheduled washing with no hygiene breach stated. |
| 4 | `WeightMeasures` | 3 | Short-weighing/short-measuring customer goods, or broken, tampered, unsealed, or unregistered scale. | `"1 kg ang binayaran pero 860 g lang sa timbangan bayan"` | `1 kg` sold and `1000 g` measured (`NONE`), or `"baka madaya ang timbangan"` (`NONE`). |
| 5 | `Lighting & Energy` | 3 | Unsafe electrical wiring, illegal jumper/tapping of power, banned high-wattage appliance, or colored trick lights over meat/fish. | `"gumagamit ng mapulang ilaw sa ibabaw ng tinda nilang karne"` | Assigned stall bulb simply burned out (use `Lighting Facilities`). |
| 6 | `Stall Occupancy` | 2 | Person occupying or operating the stall is not the authorized awardee, abandoned stall, or unauthorized dummy operator. | `"ibang tao ang nagpapatakbo ng [stall] at wala ang awardee"` | Unpaid monthly rent or illegal sublease fee dispute (check `Stall Rental` if lease/rent breach). |
| 7 | `Stall Management` | 2 | Failure in daily stall upkeep/safety duties, such as missing required fire extinguisher, leaving stall improperly secured, or sleeping inside stall against rules. | `"walang fire extinguisher sa loob ng [stall]"` | Physical structural renovation/extension built without plan approval (use `Stall Construction`). |
| 8 | `Stall Construction` | 3 | Building extensions, partitions, counters, mezzanines, or structural alterations without approved plans. | `"nagdagdag ng konkretong extension ang [stall] nang walang pahintulot"` | Moveable boxes or crates blocking the walkway (use `Obstruction`). |
| 9 | `Utilities` | 3 | Illegal water connection, tampered water meter, or clogging/misusing market drainage and shared water lines. | `"nagkabit ng illegal na tubo ng tubig ang [stall]"` | Electrical wiring or lighting restriction breach (use `Lighting & Energy`). |
| 10 | `Stall Rental` | 2 | Overdue/unpaid stall rent, unauthorized subleasing or selling/transferring lease rights. | `"pinapaupahan ng awardee sa ibang tindero ang [stall] nang walang paalam"` | Ledger was never checked (`"di pa nacheck kung bayad sa upa"` -> `NONE`). |
| 11 | `Illegal Vendor` | 2 | Ambulant/sidewalk/hawker selling inside or around the market without an assigned stall or authorization to sell there. | `"naglatag at nagtitinda sa gilid ng entrance nang walang puwesto"` | Assigned stallholder extending goods slightly into the aisle (use `Obstruction`). |
| 12 | `Public Order` | 3 | Fighting, brawling, gambling, loud disruptive commotion, or dangerous disorder inside the market. | `"nagsusuntukan at nagsisigawan ang dalawang tindero sa harap ng mamimili"` | Rude/deceptive treatment of one shopper without a public brawl (use `Market Conduct`). |
| 13 | `Liquor` | 2 | Selling, serving, or drinking alcoholic beverages where prohibited or without required liquor authorization. | `"umiinom ng alak sa loob ng [stall] habang bukas ang palengke"` | Selling vinegar or non-alcoholic bottled drinks (`NONE`). |
| 14 | `Market Conduct` | 2 | Harassing, insulting, coercing, deceiving, or mistreating customers or fellow vendors. | `"minura at pinilit ng tindero sa [stall] ang mamimili na bumili"` | Overcharging above posted price tag alone (use `Price Monitoring`). |
| 15 | `Obstruction` | 3 | Displays, tables, sacks, crates, or hangers blocking or narrowing pedestrian aisles, walkways, stairs, or emergency exits. | `"nakaharang sa gitna ng daanan ang mga timba ng isda ng [stall]"` | Delivery truck parked in a vehicle lane outside (use `Traffic`). |
| 16 | `DressCode` | 1 | Vendor selling while wearing prohibited attire (such as sando/sleeveless, shirtless, slippers where banned) or missing required apron/hairnet/attire. | `"nagtitinda nang walang pang-itaas sa [stall]"` | Shopper wearing sando/slippers (`NONE` — dress rules apply to vendors/staff). |
| 17 | `Bladed Instruments` | 3 | Carrying, brandishing, or leaving butcher knives/bolos/cleavers unsecured outside allowed meat/fish prep rules. | `"naglalakad sa pasilyo na may nakasukbit na itak nang walang takip"` | Butcher properly slicing meat on the chopping block inside the meat stall (`NONE`). |
| 18 | `Traffic` | 3 | Delivery truck or vendor vehicle parked in no-parking zone, loading outside allowed hours, or blocking vehicle lanes. | `"nakaparada ang delivery van ng [stall] sa no-loading zone"` | Boxes stacked inside a pedestrian market aisle (use `Obstruction`). |
| 19 | `Porter Regulation` | 2 | Unregistered porter (*kargador*), missing porter ID/uniform, or overcharging beyond posted porter rates. | `"bumubuhat bilang kargador nang walang rehistro at porter ID"` | Regular stall seller missing vendor ID (use `Vendor Identification`). |
| 20 | `Promotions` | 1 | Running raffles, freebies, or sales gimmicks without market office approval or violating approved promo terms. | `"nagpapa-raffle promo ang [stall] nang walang permit sa market office"` | Hanging an unapproved tarpaulin banner only (use `Signage & Streamers`). |
| 21 | `Advertising` | 1 | Distributing flyers/leaflets, loud hailer ads, or unapproved commercial advertisements violating content or distribution rules. | `"namimigay ng flyers sa pasilyo nang walang approval ng market office"` | Oversized stall signboard installed over the aisle (use `Signage & Streamers`). |
| 22 | `Signage & Streamers` | 2 | Unapproved, oversized, misplaced, or expired stall signboards, tarpaulins, or streamers. | `"nagkabit ng malaking tarpaulin streamer sa harap ng [stall] nang walang permit"` | Missing price tags on goods (use `Price Monitoring`). |
| 23 | `Entertainment Activities` | 2 | Holding live music, karaoke/videoke events, shows, or contests without market approval or past allowed conditions. | `"naglagay ng videoke at malakas na tugtugan sa [stall] nang walang pahintulot"` | Quietly humming or listening to an ordinary radio with no breach stated (`NONE`). |
| 24 | `Lighting Facilities` | 2 | Failed, broken, or unmaintained light fixture that the stallholder is explicitly responsible for maintaining. | `"pundi at sira pa rin ang nakatalagang ilaw ng [stall] na dapat nilang ayusin"` | Whole market power outage from Meralco or main transformer (`NONE`). |
| 25 | `Market Rules` | 1 | Breaching general market operating rules (such as operating past market hours, keeping pets/animals in stalls, or misusing common areas) not covered by a specialized category. | `"nagbukas at nagtinda pa rin ang [stall] lampas sa takdang oras ng pagsasara"` | If a more specific category fits (like `Sanitation` or `Obstruction`), use that specific category instead. |
| 26 | `Price Monitoring` | 2 | Missing required price tags, charging higher than the posted price tag or price ceiling, or misleading unit pricing. | `"walang nakalagay na price tag sa mga panindang gulay sa [stall]"` | Normal price haggling where posted price tags are present and honored (`NONE`). |
| 27 | `Market Fees & Surcharges` | 1 | Unpaid, late, or underpaid market entrance fees, cash tickets (*arkabala*), utility fees, or assessed surcharges (other than base stall lease rent). | `"tumangging magbayad ng arawang arkabala cash ticket ang tindero"` | Monthly stall lease rent arrears (use `Stall Rental`). |
| 28 | `Resisting Authority` | 3 | Blocking, threatening, refusing entry to, or interfering with market inspectors/enforcers, or impersonating market staff. | `"tinulak at hinarangan ng may-ari ng [stall] ang inspector habang nag-iinspeksiyon"` | Politely asking the inspector a question about the rule (`NONE`). |
| 29 | `General Penalties` | 3 | Continuing to open and sell while under an active suspension, padlock, or closure penalty order. | `"binuksan ulit at nagtinda ang [stall] kahit may aktibong closure order"` | First-time ordinary violation with no active suspension/closure order in force. |

---

## 9. Gated Implementation Roadmap (Future Steps — Require Separate Approval)

Per `CLAUDE.md`, each coding, training, evaluation, or integration step below is a separate task. Whether you write the scripts manually or ask for assistance on a step, validate them in this order:

### Gate 1 — `.gitignore` Update & Dataset Validator (`scripts/validate_dataset.py`)
- Add `/marikina-market-nlp/data/` and `/marikina-market-nlp/models/` to `.gitignore`, and copy `taxonomy.csv` into `marikina-market-nlp/config/taxonomy.csv`.
- Write and run `validate_dataset.py` on `training_data.csv` and `unseen_test.csv` to verify:
  1. Every row has non-empty `description`, `category`, `market`, and `language` (`en`, `tl`, `taglish`).
  2. Every category code matches one of the 29 exact codes in `taxonomy.csv` (or `NONE` in training; `CLEAN` / `UNSURE` in unseen test).
  3. No leftover rulebook sentences (`"; kailangang"`, `"; bawal"`, `"vendors must"`) or obvious personal phone/email patterns remain.
  4. Zero exact or near-duplicate overlap between `training_data.csv` and `unseen_test.csv`, plus a printed breakdown of rows per category, per `market` (confirming at least 2 markets), and per `language`.

### Gate 2 — `recommendation_model` Training & Threshold Tuning (`src/` + `scripts/train_recommendation_model.py`)
- Implement `splitter.py`, `unit_checker.py`, `classifier.py` (`intfloat/multilingual-e5-small` + 29-label classification head), and `predict.py`.
- Split `training_data.csv` into training (~85%) and validation (~15%) using **text-similarity grouping** so near-paraphrases stay on the same side of the split. *(Do not touch `unseen_test.csv` during training or threshold tuning.)*
- Save trained weights, tuned per-category probability cutoffs (`thresholds.json`), and SHA-256 dataset/model fingerprints (`manifest.json`) under `marikina-market-nlp/models/recommendation-model/`.

### Gate 3 — Head-to-Head Unseen Test Against `frozen-final-v4` (`scripts/evaluate_unseen.py`)
- Run both `frozen-final-v4` (untouched) and `recommendation_model` once against the sealed `unseen_test.csv`.
- **4 graduation checks required before replacing `v4`:**
  1. **Real-note recall across markets and languages:** `recommendation_model` clearly beats `frozen-final-v4` on short 2–5 word notes and realistic notes across markets (`marikina`, `quezon_city`, `external_*`) and across `en`, `tl`, and `taglish`.
  2. **High precision & low false alarms:** Overall precision stays high (`>= 90–95%`) with near-zero false alarms on `CLEAN` and `UNSURE` notes.
  3. **Exact weight/unit math:** Passes all paired measurement checks (`1 kg` vs `850 g` = `WeightMeasures`; `1 kg` vs `1000 g` = `{}`; broken reference scale = `{}`).
  4. **Deployment fit:** Runs cleanly on the existing Python 3.12 CPU package versions within the daily Azure job's memory and runtime limits.

### Gate 4 — Connector Swap & Disposable Local E2E Check (`description-model/connector/run.py`)
- Only after Gate 3 passes and is approved: update `load_model()` in `description-model/connector/run.py` to load `recommendation_model` (verify `manifest.json` fingerprints and return `(version, classify, taxonomy)`).
- Verify end-to-end strictly against the confirmed user-provisioned disposable `marikina_market_e2e` database (never touching production or operational data and never running migrations).
