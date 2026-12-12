# Model card: LightGBM sepsis risk v1 (`lgbm_v1`, registry `M-002`)

Question layout reused from the Module 1 model card, with sections added for data,
threshold, subgroups, and limits. Numbers come from `results/evaluation_report.md`,
`results/metrics.json`, and `results/simulation_report.md` (run of Dec 10, seed 42).

## Summary

| Question | Answer |
|---|---|
| Who might use this model? | The ICU medical director / hospital sepsis committee, to decide whether to run a sepsis alert in silent mode. If approved later, bedside nurses and physicians would see the alerts. It is a decision-support score, not a diagnosis. |
| What question does it answer? | For one ICU patient-hour: how likely is it that this hour is in the 6 hours before Sepsis-3 onset, or later? (The PhysioNet label turns 1 six hours before onset.) |
| What inputs, and are they known at prediction time? | 143 features built only from this hour and earlier hours of the same patient: last recorded vitals and labs, whether each was measured this hour, hours since it was last measured, 6-hour mean/min/max/change for vitals, shock index, pulse pressure, age, sex, ICU unit, hospital admission time. No future values; leakage tests in `tests/test_no_leakage.py`. `icu_hour` is left out on purpose (see below). Full list: `docs/3_semantics/feature_dictionary.csv`. |
| How did it compare with its baselines? | On 10,084 held-out test patients (689 septic): AUROC **0.832** [0.820–0.846] vs the decision tree baseline 0.632 and partial qSOFA 0.586. Normalized utility **0.369** [0.339–0.404] vs 0.073 and 0.007. In the alert replay at a similar or lower alarm load it catches far more septic patients before onset (85.6% vs 58.5% and 35.8%). |
| One claim the work supports | In these two hospitals, LightGBM v1 ranks sepsis-labeled hours above other hours much better than either baseline (non-overlapping 95% CIs), and the result holds across 5 seeds (AUROC 0.829–0.831). |
| One claim it does not support | That using it would improve patient outcomes, that its features cause sepsis, or that it works at another hospital. Trained on A and tested on B, AUROC falls to 0.738 and detection before onset to 53–56%. |
| What remains uncertain? | Performance at a new hospital; how clinicians would respond to alerts (the simulation is open-loop); whether the model's reliance on charting timing (`fio2_hours_since` is the top feature) holds under different charting practice; the cost of the 6-hour snooze; whether the algorithmic label matches clinicians' judgment. |
| Not for | Patient care without local validation and the decision owner's approval (from the Module 6 "not for patient care" boundary). Not for diagnosis, treatment choice, ED, ward, or pediatric patients. |

## Model details

| Item | Entry |
|---|---|
| Type | LightGBM gradient-boosted trees, binary classification |
| Settings | 300 trees, learning rate 0.05, 63 leaves, min 100 samples per leaf, row and column subsampling 0.8, no class weighting, seed 42 |
| Files | `models/lgbm_v1.txt`, `models/lgbm_v1.features.json` (rebuilt by `python run_all.py`; models are gitignored) |
| Code | `src/build_windows.py` (features), `src/train.py`, `src/evaluate.py`, `src/simulate_alerts.py` |
| Owner | Wolf Cribbs (technical owner); deployment decisions belong to the decision owner in the charter |
| Version | v1, Dec 9, 2026. A new version gets a new registry ID; this one would be marked superseded, not deleted |

## Data

- PhysioNet/CinC Challenge 2019 v1.0.0, hospitals A and B: 40,336 ICU patients, 1,552,210
  patient-hours. Raw SHA-256 and cleaning steps in `docs/2_observation/`.
- Split by patient (no patient in two sets): fit 24,201 / validation 6,051 / test 10,084.
- Septic patients: 7.3% of patients; sepsis-labeled hours: 1.7% of test hours.
- 451 physically impossible values were blanked before training.

## Threshold and alert rule

| Setting | Value | Chosen how |
|---|---|---|
| Utility-optimal threshold | 0.023 | Maximizes normalized utility on validation patients |
| **Recommended threshold** | **0.020 + 6-hour snooze** | Most septic patients caught before onset with at most 1 alert per nurse per 12-h shift (2 patients per nurse) in the simulation |
| At the recommended setting | 0.97 alerts per nurse per shift; 85.6% of septic patients alerted before onset (95% CI 83.0–88.6%); median lead 30 h; 99 of 689 missed; 39.7% of non-septic patients alerted at least once; PPV per alert 0.30 | `results/simulation_report.md` |

## Calibration

Brier score 0.017. Close to observed rates at low risk; slightly under-predicts in the
0.01–0.04 range and over-predicts in the top bin (mean predicted 0.14 vs observed 0.10)
(`figures/calibration_lgbm_v1.png`). Scores should be read as a ranking, not as exact
probabilities, and should be recalibrated on local data before use.

## Subgroups (test set, threshold 0.023)

| Group | AUROC | Septic patients ever alerted | Non-septic patients ever alerted |
|---|---|---|---|
| Hospital A / B | 0.812 / 0.849 | 88.7% / 81.6% | 44.6% / 25.9% |
| Age <45 / 45–64 / 65–79 / 80+ | 0.829 / 0.834 / 0.831 / 0.836 | 86.6 / 84.0 / 85.3 / 92.1% | 32.4 / 34.5 / 34.4 / 41.8% |
| Female / male | 0.828 / 0.835 | 85.2 / 86.4% | 35.2 / 35.0% |
| MICU / SICU / unit unknown | 0.818 / 0.835 / 0.838 | 85.8 / 75.8 / 91.2% | 41.4 / 22.7 / 40.4% |

Ranking is similar across groups. The alert burden is not: patients 80+ and hospital-A
patients get more false alarms, and SICU septic patients are caught less often. These gaps
are monitored in `docs/7_responsibility/responsibility_plan.md`.

## Sensitivity checks

- Adding `icu_hour` raises AUROC to 0.846, but it mostly encodes how long the stay has
  lasted. Left out of v1 so the score reflects the patient's record, not the clock.
- 426 of 2,932 septic patients are labeled from their first hour. Excluding them, 84.7% of
  septic patients are alerted before onset (threshold 0.023).

## Known limits

- **Charting patterns:** the top feature is hours since FiO2 was charted, and for the
  highest-scoring test patient 4 of the 6 largest contributions are charting gaps. A change
  in how often labs or FiO2 are recorded could change the scores without any change in the
  patient.
- **Early alerts:** median lead time is about 30 h, earlier than the 12-hour window the
  challenge rewards; many alerts may mean "this patient is sick" rather than "sepsis soon".
- **Prevalence:** PPV per alert falls to 0.15 where 3% of patients are septic.
- **Label:** algorithmic Sepsis-3 with a 6-hour shift, not chart review.
- **No calendar dates:** drift over time could not be tested.

## Explanations

`src/explain_llm.py` (registry `A-001`) turns a score's top feature contributions into plain
language for clinicians, within the envelope in `docs/6_ai/ai_package.md`.
