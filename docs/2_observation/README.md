# Observation package (part of Deliverable 4): Domain and observation, 15 pts

Copied from Module 3 (originals unchanged in `resources/past_project_resources/module03`):
- `domain-observation-brief.md`: question, owner, stakeholders, boundary diagram.
- `data-source-manifest.yaml`: immutable-source record with the raw SHA-256.
- `provenance-trace.md`: backward trace of row `p000001_A_h5`, plus a forward trace to the alert.

Where the data came from, how it was combined, and its frozen checksum: `data/README.md`.

## Selection: who is in the data
- PhysioNet's page says the data comes from ICU patients in **three hospital systems**. Two are
  public (training sets A: 20,336 patients and B: 20,000). The third was a **hidden test set**
  that was never released, so this project can only test across A and B.
- The page does not name the hospitals. Module 3 recorded A = Beth Israel Deaconess and
  B = Emory from secondary sources; the manifest lists that mapping as an open question.
- The page describes **no exclusion** of patients who were already septic on arrival, and the
  data confirms it: 426 of 2,932 septic patients (14.5%) are labeled 1 from their first
  recorded hour (`docs/4_evidence/audit_findings.md`). No model can warn early for them, so
  the evidence report gives early-warning results with and without them.
- Only ICU stays are included; ED, ward and pediatric patients are out of scope (charter).
- No calendar dates: time is hours since ICU admission (`icu_hour`) and since hospital
  admission (`hosp_admit_time`), so changes in practice over time cannot be checked.

## Label: what `sepsis_label` means and its limits
- Computed by an algorithm, not by chart review: Sepsis-3, onset
  `t_sepsis = min(t_suspicion, t_SOFA)`, where suspicion of infection needs cultures plus
  antibiotics given for at least 72 consecutive hours, and SOFA must rise by 2 points.
- The organizers **shifted the label 6 hours earlier**: it turns 1 six hours before
  `t_sepsis`. This project therefore takes onset = first label hour + 6.
- Consequences: patients whose infection was treated without 72 h of antibiotics, or whose
  SOFA inputs were not charted, are labeled non-septic even if they were septic. Label timing
  depends on when cultures and antibiotics were ordered, which is a clinical behavior, not
  physiology. The label never switches 1 → 0 within a patient (checked: 0 cases).

## Quality
- Missingness (% of patient-hours): most vitals are charted most hours (heart rate 9.9% missing,
  respiration 15.4%), but diastolic BP is 31.3% and temperature 66.2% missing; labs are sparse: 22 of 26 labs are over 90% missing, lactate 97.3%, glucose 82.9% (least
  missing lab). Figures: `figures/missingness_by_column.png`, `figures/missingness_by_hospital.png`.
- Missing usually means "not measured that hour", which is informative (sicker patients get
  more labs). The feature table keeps that signal with `*_measured` and `*_hours_since`
  features instead of imputing it away.
- Physically impossible values: 451 blanked in cleaning step 7 (395 FiO2 outside 0.21–1.0,
  50 respiration > 80, 6 temperature outside 25–45 °C); log in `results/plausibility_blanked.csv`.
- Hospitals differ: A has higher sepsis prevalence (8.8% of patients vs 5.7%) and different
  missingness, which is why the model is also trained on A and tested on B.
- No duplicate rows; `patient_id` never repeats across hospitals, so identity is
  `patient_key = patient_id + "_" + hospital`.

## Open questions
- The step that combined the per-patient `.psv` files into the single parquet was not
  recorded (see `data/README.md`). The raw SHA-256 pins the file that every result uses.
- Hospital names (above) are not confirmed by PhysioNet.
