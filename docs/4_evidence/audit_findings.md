# Exploratory audit — real data run (Dec 9, 2026)

Run: `python run_all.py --only validate`, `--only clean`, `--only explore` on `data/raw/sepsis_2019.parquet`
(SHA-256 058E1739…5D66, matches manifest). Environment: Python 3.13, pandas 3.0.5, numpy 2.5.3, pyarrow 26.0.1.

## Pipeline outputs
- Clean table: `data/interim/sepsis_2019_clean.csv`, 1,552,210 rows × 44 columns, 0 duplicates dropped.
  SHA-256 in this run: `34A24E042213275CC01787BFE6DEF1A40E39D9B3E1500CB80C5A62F53EDB6BCB`
  (pipeline v2; differs from Module 3's v1 value because of `patient_key` and sort order.
  CSV float formatting can vary by pandas version, so re-check after running locally.)
- Figures: `figures/missingness_by_column.png`, `figures/heart_rate_by_sepsis_label.png`, `figures/missingness_by_hospital.png`.

## Class balance
| | Patients | Septic patients | Patient prevalence | Rows | Row prevalence |
|---|---|---|---|---|---|
| Hospital A | 20,336 | 1,790 | 8.8% | 790,215 | 2.17% |
| Hospital B | 20,000 | 1,142 | 5.7% | 761,995 | 1.41% |
| Total | 40,336 | 2,932 | 7.27% | 1,552,210 | 1.80% |
Label never switches 1 → 0 within a patient (0 cases), as documented.

## Missingness (% of patient-hours)
- Vitals: heart_rate 9.9, MAP 12.5, o2_sat 13.1, SBP 14.6, resp 15.4, DBP 31.3, temperature 66.2.
- Labs: glucose 82.9 (least missing lab) up to bilirubin_direct 99.8; 22 of 26 labs are > 90% missing; lactate 97.3.
- `icu_unit` = unknown (both Unit1/Unit2 blank) for 39.4% of rows.

## Surprises worth putting in the report
1. **426 of 2,932 septic patients (14.5%) are labeled 1 from their first recorded hour.** There is no pre-label history to predict from, so no model can alert "early" for them. Report early-warning metrics with and without these patients.
2. **ICU stay length differs by outcome:** 90th percentile stay is 142 h for septic patients vs 53 h for non-septic (medians similar, 37.5 vs 39). `icu_hour` can act as a leak-like proxy, so run the no-`icu_hour` sensitivity check.
3. **First label hour is early for many:** median `icu_hour` of first label 29; 25% by hour 7.
4. **`icu_hour` doesn't always start at 1:** 8,793 patients' first row is hour 2 or later.
5. **Units (resolves the doc doubts):** lactate median 1.8 (1st–99th pct 0.6–14.2) → values are **mmol/L**, not mg/dL as documented. Magnesium median 2.0 (1.3–3.3) → **mg/dL**, not "mmol/dL". FiO2 median 0.5 (0.21–1.0) → a **fraction**, not %.
6. **Implausible values:** 30 rows with FiO2 > 1 (max 4000), 18 rows with temperature < 30 or > 43 °C (max 50), HR up to 280, resp up to 100. Decide: cap, set to missing, or keep and document.
7. **Not all adults:** 22 patients are under 18 (min age 14); 392 are recorded as 100 (= age ≥ 90 cap).
8. **No patient_id appears at both hospitals** (contrary to the Module 4 note). `patient_key` stays as the identity anyway.
9. **Hospital differences:** A has higher sepsis prevalence (8.8% vs 5.7%) and different missingness (see missingness_by_hospital.png), which supports the train-A → test-B external check.
10. 0.55% of rows have `hosp_admit_time` > 0 (ICU admission recorded before hospital admission?) — note as a data quality question.

## Decision taken after the audit (Dec 9)
Impossible values are set to blank (Wolf's decision). Cleaning step 7 (`PLAUSIBLE_RANGES` in `src/cleaning.py`) blanked 451 values: 395 FiO2 outside 0.21–1.0, 50 respiration rates above 80, and 6 temperatures outside 25–45 °C (`results/plausibility_blanked.csv`). The figures in `figures/` were regenerated after this step. New clean-table SHA-256: `42926D979604E0DD2A27CDFF2B38DF596CB23B8620F7420872F3AC2DE808AD32`.
