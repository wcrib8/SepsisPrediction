# Ontology (Deliverable 4): Semantics and representation, 15 pts

This file defines the concepts the project reasons about, how they relate, and how each concept is identified, timed, and represented. Column-level detail is in `data_dictionary.csv` (44 clean-table columns) and `feature_dictionary.csv` (143 model features).

## 1. Concept diagram

```mermaid
erDiagram
    HOSPITAL ||--o{ PATIENT_STAY : "contributes"
    PATIENT_STAY ||--|{ PATIENT_HOUR : "is divided into"
    PATIENT_HOUR ||--o{ MEASUREMENT : "records"
    MEASUREMENT }o--|| VARIABLE : "is a value of"
    PATIENT_HOUR ||--|| SEPSIS_LABEL : "carries"
    PATIENT_STAY ||--o| SEPSIS_ONSET : "may have"
    PATIENT_HOUR ||--o{ RISK_SCORE : "is scored as"
    MODEL_VERSION ||--o{ RISK_SCORE : "produces"
    RISK_SCORE ||--o| ALERT : "may trigger"
    THRESHOLD ||--o{ ALERT : "decides"
```

## 2. Concepts

| Concept | Definition | Identifier | Key attributes | Source or derived | Where it lives |
|---|---|---|---|---|---|
| Hospital | One of the two contributing hospital systems | `hospital` (A or B) | — | Source (the folder the file came from) | `patient.hospital` |
| Patient stay | One de-identified patient's single ICU stay. The data cannot link several stays of the same person, so in this data one patient equals one stay | `patient_key` = patient_id + "_" + hospital | age, gender, icu_unit, hosp_admit_time, n_hours, sepsis_ever | Source, plus derived summary fields | `patient` table |
| Patient-hour | One hourly time step of a stay | `row_id` = patient_key + "_h" + icu_hour | icu_hour, sepsis_label | Source | `hour` table; one row in the clean CSV and the window table |
| Variable | A kind of measured quantity (34 total: 8 vitals, 26 labs) | `variable` name | kind (vital or lab), documented unit, assumed unit, valid range | Defined by this project from the PhysioNet docs and the audit | `variable` table; `data_dictionary.csv` |
| Measurement | One recorded value of one variable in one patient-hour | (`row_id`, `variable`) | value | Source | `observation` table (non-blank cells only) |
| Sepsis label | Whether this hour lies at or after 6 h before Sepsis-3 onset | `row_id` | 0 or 1 | Source, derived by PhysioNet from Sepsis-3 criteria, not chart review | `hour.sepsis_label` |
| Sepsis onset | The clinical onset time of a septic stay | `patient_key` | onset_hour = first label hour + 6 | Derived by this project | `patient.onset_hour` |
| Model version | One trained model with a frozen feature list | registry ID (for example M-002 = `lgbm_v1`) | features, training split, seed | Created by this project | `models/*.txt` + `.features.json`; `registry.csv` |
| Risk score | A model's estimated probability that this hour is sepsis-labeled | (`row_id`, model version) | score from 0 to 1 | Created by this project | computed in `src/evaluate.py` |
| Threshold | The cut-off that turns a score into an alert | model version | value (lgbm_v1: 0.023, chosen on validation patients to maximize utility) | Created by this project | `results/metrics.json` |
| Alert | A risk score at or above the threshold | (`row_id`, model version, threshold) | fired yes/no | Created by this project | evaluation and simulation |

## 3. Relationships and cardinality
- A hospital contributes many stays. Each stay belongs to exactly one hospital (A has 20,336 and B has 20,000).
- A stay has 8 to 336 hours (median 38). Hours are consecutive: no gaps were found, but the first hour is not always `icu_hour` 1.
- An hour has 0 to 34 measurements. A missing measurement is represented by the absence of a row, never by a zero.
- Each hour has exactly one label. Within a stay the label never goes from 1 back to 0, so a septic stay has exactly one onset.
- Risk scores and alerts are many per hour (one per model version and threshold). They are outputs of this project, never inputs.

## 4. Identity rules
- **Stay:** `patient_key`. The audit found no `patient_id` shared across hospitals, but the hospital is kept in the key so ids stay unique by construction.
- **Hour:** `row_id`, enforced unique in SQLite (UNIQUE on `patient_key`, `icu_hour`).
- **Measurement:** (`row_id`, `variable`) is the primary key, so there is at most one value per variable per hour.
- **Not identifiable:** real patients, hospitals' real names, calendar dates. These are de-identified by the source and never re-identified.

## 5. Time rules
- The clock is `icu_hour` (hours since ICU admission). There are no calendar timestamps.
- `hosp_admit_time` is the hours from hospital admission to ICU admission. It is usually negative. 0.55% of rows are positive, which is an open data-quality question.
- Measurements are binned to the hour. Order within an hour is unknown.
- **Prediction-time rule:** a feature for hour *t* may use only hours ≤ *t* of the same stay. This is enforced by backward-only forward-fill and rolling windows, and tested in `tests/test_no_leakage.py`.
- The label is assigned after the fact. It is never an input.

## 6. Label semantics
```
icu_hour:   ... t0-7  t0-6  t0-5 ... t0-1   t0   t0+1 ...
label:      ...  0     1     1   ...  1     1     1   ...      t0 = Sepsis-3 onset
                       ^ first label hour = t0 - 6
```
- Onset uses Sepsis-3: suspected infection (cultures plus antibiotics) and an acute SOFA rise of 2 or more.
- Predicting label = 1 already means predicting at least 6 h before clinical onset.
- 426 of 2,932 septic stays are labeled from their first recorded hour, so there is no pre-label history to learn from.

## 7. Measurement semantics: three states, not two
In the window representation every variable at every hour is in exactly one state:
1. **Measured this hour:** `<var>_measured` = 1, `<var>_hours_since` = 0.
2. **Carried forward:** an earlier value is reused. `<var>_measured` = 0 and `<var>_hours_since` > 0 tells how stale it is (for example WBC is typically 8 h old).
3. **Never measured yet:** the value and `_hours_since` are blank.

Labs are ordered when a clinician suspects a problem, so state 1 vs 2 vs 3 is itself information about care. Septic stays get 42.8 lab values per patient-day vs 31.0 for other stays.

## 8. Units and valid values
- The unit assumed for each variable is in `variable.unit_assumed` and `data_dictionary.csv`. Three documented units are wrong for this data: lactate is mmol/L (documented as mg/dL), magnesium is mg/dL (documented as "mmol/dL"), and FiO2 is a fraction (documented as %).
- Values outside the valid ranges in `src/cleaning.py` (`PLAUSIBLE_RANGES`) are set to blank. 451 values were blanked (`results/plausibility_blanked.csv`).
- Age is capped at 100 for anyone 90 or older (392 stays). 22 stays are under 18, so the population is not adults only.

## 9. Crosswalk: concept → relational → feature window
| Concept | SQLite (representation 1) | Window table (representation 2) |
|---|---|---|
| Patient stay | `patient` row | repeated on every hour row (`age`, `gender_male`, `icu_unit_*`, `hosp_admit_time`) |
| Patient-hour | `hour` row | one row (`row_id`) |
| Measurement | `observation` row | folded into `<var>`, `<var>_measured`, `<var>_hours_since` |
| Short-term trend | not stored, needs a query over hours | `<vital>_mean6/min6/max6/diff1` |
| Sepsis label / onset | `hour.sepsis_label`, `patient.onset_hour` | `sepsis_label` (target only) |

What each representation loses is measured in `representations.md`.

## 10. Open semantic questions
- Exact Sepsis-3 implementation details (culture and antibiotic windows) are not published per patient, so labels cannot be re-derived.
- What a positive `hosp_admit_time` means (0.55% of rows).
- The ICU unit is unknown for 39.4% of rows (mostly hospital A). It is treated as its own category, not as missing at random.
