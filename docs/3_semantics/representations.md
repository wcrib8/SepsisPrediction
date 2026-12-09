# Representations and translation losses (Deliverable 4)

Both are built from the same clean table (`data/interim/sepsis_2019_clean.csv`, 1,552,210 patient-hours, 40,336 patients).
Rebuild: `python run_all.py --only sqlite` and `python run_all.py --only windows`.

## Representation 1: relational (SQLite) in `src/build_sqlite.py`
`data/processed/sepsis.db` is about 530 MB. It is gitignored, so rebuild it locally.

| Table | Grain | Key | Rows |
|---|---|---|---|
| `patient` | one ICU stay | `patient_key` | 40,336 |
| `hour` | one patient-hour | `row_id`; UNIQUE(`patient_key`, `icu_hour`); FK → patient | 1,552,210 |
| `variable` | one measured quantity | `variable` | 34 (8 vitals, 26 labs) with documented vs assumed unit |
| `observation` | one recorded value | (`row_id`, `variable`); FK → hour, variable | one row per non-blank cell |

Static facts (age, gender, icu_unit, hosp_admit_time) live once in `patient`. The audit confirmed they never vary within a patient.
`patient.onset_hour` = first label hour + 6 is derived here, not stored in the source.

**Join tests:** all 8 pass on the real data (`results/sqlite_join_checks.json`). They check that hour rows equal the clean rows, there are no orphan hours or observations, observation rows equal the non-blank cells, `sepsis_ever` equals the max label, hours per patient match, and rebuilding the wide table for 5 random patients reproduces the clean table exactly. Toy-data versions and two controlled failures (an orphan hour and a duplicate patient-hour are rejected) are in `tests/test_join.py`.

**Example queries** (`results/sqlite_example_queries.md`):
- Sepsis rate by hospital and ICU unit. Hospital A: MICU 10.8%, SICU 4.1%. Hospital B: MICU 5.6%, SICU 6.1%.
- Most-measured labs. Glucose is present in 17.1% of hours, potassium 9.3%, hematocrit 8.9%.
- Hours of history before the first label. 426 septic patients have 0 hours, 307 have 1–5, 636 have 6–23, and 1,563 have 24 or more.
- Lab values per patient-day. Septic patients have 42.8 and non-septic 31.0, which supports "missingness is informative".

## Representation 2: feature-window table in `src/build_windows.py`
`data/processed/windows.parquet` is about 86 MB and gitignored. It has 1,552,210 rows × 148 columns and stays one row per patient-hour.
Feature families, all computed only from hours at or before the scored hour:
- `<var>`: last known value (forward-filled within the patient)
- `<var>_measured`: 1 if actually recorded this hour
- `<var>_hours_since`: hours since last measured (blank = never yet)
- `<vital>_mean6/min6/max6`: rolling 6-hour statistics. `<vital>_diff1`: change from the previous hour
- `shock_index` (HR/SBP), `pulse_pressure` (SBP−DBP), `gender_male`, `icu_unit_*` one-hot columns
The no-look-ahead check is `tests/test_no_leakage.py::test_features_do_not_look_ahead`.

## What each representation loses
Measured on the real data (`results/windows_translation_losses.md`, after cleaning v3):

| Variable | Measured this hour | Carried forward | Still blank | Median / p90 age of carried value |
|---|---|---|---|---|
| heart_rate | 90.1% | 7.6% | 2.3% | 1 h / 4 h |
| temperature | 33.8% | 58.7% | 7.4% | 2 h / 5 h |
| glucose | 17.1% | 68.3% | 14.6% | 4 h / 15 h |
| white_blood_cell_count | 6.4% | 71.1% | 22.5% | 8 h / 19 h |
| creatinine | 6.1% | 72.5% | 21.4% | 7 h / 19 h |
| lactate | 2.7% | 27.1% | 70.2% | 12 h / 38 h |

| Loss | Where | Why it matters / how it's made visible |
|---|---|---|
| Forward-fill presents old values as current (e.g., 71% of WBC cells are carried forward, typically 8 h old) | windows | `_measured` and `_hours_since` columns keep the age visible |
| "Not measured" becomes the absence of a row | relational | Must be rebuilt with a LEFT JOIN. The wide-rebuild join test proves it can be |
| Rolling stats drop the shape of the trajectory | windows | Two different trends can have the same 6-hour mean |
| Exact timing within an hour | both (the source is hourly binned) | Events inside an hour cannot be ordered |
| Age capped at 100 for ≥ 90 (392 patients) | source | The oldest patients can't be told apart |
| Unit1/Unit2 both blank → `unknown` (39.4% of rows) | cleaning | Unit is unknown for most of hospital A (9,522 patients) |
| Documented units wrong for lactate, magnesium, FiO2 | dictionary | Assumed units are recorded in `variable.unit_assumed` and `data_dictionary.csv` |
| Implausible values are set to blank | both | 451 values blanked by `PLAUSIBLE_RANGES` (395 FiO2, 50 respiration, 6 temperature). A true extreme reading inside a wrong unit would be lost too (`results/plausibility_blanked.csv`) |
