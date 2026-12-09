# Evidence and reasoning (Deliverable 5) — Reasoning and uncertainty, 20 pts

## 1. Exploratory audit
- Rows 1,552,210; patients 40,336; ~1.8% of patient-hours and 2,932 patients (~7.3%) ever labeled sepsis (Module 4 dictionary). TODO: confirm with `src/exploration.py`, add A vs B.
- Figures: `figures/missingness_by_column.png`, `figures/heart_rate_by_sepsis_label.png` (Module 3), `figures/missingness_by_hospital.png` (new).
- Module 3 observation: septic hours average HR 90.8 vs 84.5 bpm but overlap heavily → no single vital separates the groups.

## 2. Explanatory evidence
TODO: group comparison like Module 5 (septic vs non-septic, honest denominators); trajectories in the 12 h before onset.

## 3. Baselines (src/baseline.py)
| Model | Notes | Test result |
|---|---|---|
| Always "no sepsis" | Module 4: accuracy 0.983, catches 0 sepsis hours | AUROC 0.5 by definition |
| Module 4 tree (3 vitals, depth 3, balanced) | Module 4: accuracy 0.666, caught 3,353 of 6,568 sepsis hours, 126,363 false alarms | TODO AUROC/AUPRC/utility |
| Partial qSOFA (Resp ≥ 22, SBP ≤ 100) | no mental-status data | TODO |

Reuse the Module 4 write-up of why accuracy misleads (figure: `figures/module04_confusion_matrices_baseline_vs_tree.png`).

## 4. Primary model (src/train.py)
LightGBM on feature windows. TODO: hyperparameters, seed, validation-chosen threshold.

## 5. Held-out evaluation with uncertainty (src/evaluate.py)
| Model | AUROC [95% CI] | AUPRC [95% CI] | Utility [95% CI] | Patient sensitivity | Lead time (median h) |
|---|---|---|---|---|---|
| qSOFA partial | | | | | |
| Module 4 tree | | | | | |
| LightGBM (internal test) | | | | | |
| LightGBM (train A → test B) | | | | | |
CIs: 1,000 bootstrap resamples of test **patients**. Also: calibration plot; 5-seed spread.

## 6. Failure cases and limits
TODO: hospital A → B drop; early hours with little data (first 6 h); subgroups (age band, gender, icu_unit) like Module 2 `summarize_groups`; 2–3 missed-patient timelines; what false positives look like; ICULOS sensitivity run.

## 7. Causal discipline
- Supported claim (Module 4 style): "Hours with HR > 108 and Resp > 24 were labeled sepsis 4.7% of the time vs 1.7% overall in held-out patients."
- Not supported: "Fast heart rate causes sepsis"; "acting on alerts improves outcomes."
- Causal question this data cannot answer: *Does an earlier alert lead to earlier treatment and better outcomes?* No treatment or outcome columns; would need a prospective (e.g., stepped-wedge) trial.
- Missingness features partly encode clinician suspicion (a lab was ordered).
