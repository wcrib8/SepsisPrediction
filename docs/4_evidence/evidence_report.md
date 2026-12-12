# Evidence and reasoning (Deliverable 5): Reasoning and uncertainty, 20 pts

Source of every number: `results/evaluation_report.md` / `results/metrics.json` (run Dec 9, 2026). Rebuild with `python run_all.py --from train`.
Cleaning v3 blanks 451 impossible values before anything else (`results/plausibility_blanked.csv`: 395 FiO2 outside 0.21–1.0, 50 respiration rates above 80, 6 temperatures outside 25–45 °C).

## 1. Exploratory audit
See `audit_findings.md`. Key facts: 1.80% of hours and 7.27% of patients are septic (A 8.8%, B 5.7%). Labs are 83–99.8% missing per hour. 426 septic patients are labeled from their first hour.

## 2. Explanatory evidence
- Septic patients get 42.8 lab values per patient-day vs 31.0 for non-septic patients (`results/sqlite_example_queries.md`). Clinicians order more tests for patients who go on to be labeled septic.
- Module 3: septic hours average HR 90.8 vs 84.5 bpm, but the distributions overlap heavily.
- TODO: trajectory plot of HR/resp/temp in the 12 h before onset vs matched non-septic hours.

## 3. Split
Patients split once with seed 42: fit 24,201 / validation 6,051 / test 10,084 (689 septic in test). Thresholds are chosen on validation by maximizing utility. Test is scored once.

## 4. Baselines vs primary model (held-out test patients, 95% CI from 300 patient bootstraps)
| Model | AUROC | AUPRC (prevalence 0.017) | Utility | Septic patients alerted before onset | Non-septic patients ever alerted |
|---|---|---|---|---|---|
| Partial qSOFA (resp ≥ 22 and SBP ≤ 100) | 0.586 [0.573–0.600] | 0.021 [0.020–0.023] | 0.007 [−0.005–0.022] | 35.8% | 28.1% |
| Decision tree baseline (from Module 4) | 0.632 [0.615–0.648] | 0.028 [0.025–0.031] | 0.073 [0.053–0.096] | 58.5% | 42.3% |
| **LightGBM v1 (primary)** | **0.832 [0.820–0.846]** | **0.087 [0.078–0.101]** | **0.369 [0.339–0.404]** | **82.6%** (median lead 30 h) | **35.1%** |

Supported claim: on held-out patients from the same two hospitals, LightGBM v1 ranks sepsis-labeled hours above other hours much better than either baseline (AUROC 0.832 vs 0.632, non-overlapping CIs).
For scale: winning challenge entries scored about 0.36 utility on the hidden test set. That comparison is not like-for-like, because their test hospitals were unseen.

## 5. Uncertainty and replication
- Bootstrap CIs are shown above.
- 5 seeds: AUROC 0.829–0.831, utility 0.365–0.377. Patient sensitivity at the chosen threshold varies more, 0.84–0.89, because the threshold is re-chosen for each seed.
- Calibration (`figures/calibration_lgbm_v1.png`): close at low risk. The model slightly under-predicts in the 0.01–0.04 range and over-predicts in the top bin (mean predicted 0.14 vs observed 0.10).

## 6. Failure cases and limits
- **Hospital shift:** trained on A, the model scores AUROC 0.807 / utility 0.369 on held-out A patients, but only **0.738 / 0.188 on hospital B**. Only 53% of septic B patients are alerted before onset. This is the strongest evidence against deploying it at a new hospital without local validation.
- **Alarm burden:** at the utility-optimal threshold, 35% of non-septic patients get at least one alert, and there are 3.8 alert-hours per patient-day (no snooze). The simulation step has to address this.
- **Subgroups:** AUROC is stable across age bands, sex, and ICU unit (0.81–0.85). Sensitivity is lowest in SICU (0.76) and highest for age 80+ (0.92). Hospital A patients are alerted more often (44.6% of non-septic patients vs 25.9% in B).
- **Labeled on arrival:** excluding the 426 patients labeled from their first hour only moves "alerted before onset" from 82.6% to 84.7%.
- **What the model leans on:** the top feature is `fio2_hours_since`, the time since FiO2 was last charted. That tracks ventilation and blood-gas ordering, so it measures clinician behavior, not physiology. Next come WBC, hosp_admit_time, lactate, and age (`figures/feature_importance.png`).
- **icu_hour proxy:** adding icu_hour raises AUROC to 0.846 and utility to 0.410. That gain likely comes from longer stays among septic patients, not from early warning, so the primary model leaves it out.

## 7. Causal discipline
- Supported (predictive): "In these two hospitals, hours whose recent record shows longer gaps since FiO2 charting, abnormal WBC, and higher lactate are more often sepsis-labeled."
- Not supported: "These features cause sepsis"; "alerting at this threshold would improve outcomes"; "the model works at other hospitals" (the A → B drop says otherwise).
- Causal question this data cannot answer: *Does an earlier alert lead to earlier antibiotics and better outcomes?* The data has no treatment or outcome columns. Answering it would take a prospective design such as a stepped-wedge rollout.
