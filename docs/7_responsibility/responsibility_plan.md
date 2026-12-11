# Feedback, responsibility, and revision plan (Deliverable 8)

Covers: decision, action, responsibility. Applies to **LightGBM v1 (`M-002`) at
threshold 0.020 with a 6-hour snooze**, the setting recommended in
`docs/5_simulation_decision/decision.md`, and to the explainer `A-001`.
All numbers come from the simulation (`results/simulation_report.md`) unless marked otherwise.

## Expected consequences

| Consequence | Expected size (simulation, test hospitals A+B) | Who carries it |
|---|---|---|
| Septic patients alerted before onset | 85.6% (95% CI 83.0–88.6%); median lead about 30 h | Patients (benefit) |
| Septic patients missed | 99 of 689 (14.4%); per 100 admissions about 1 missed of 7 septic | Patients; clinicians may over-trust silence |
| Alert load | 0.97 alerts per nurse per 12-h shift (2 patients per nurse). A 20-bed ICU (10 nurses per shift) would see about 19 alerts a day, about 136 a week | Nurses (alarm fatigue) |
| False alarms | About 7 in 10 alerts are on patients who never become septic (PPV per alert 0.30); 39.7% of non-septic patients alert at least once | Nurses; patients exposed to extra tests or antibiotics |
| Hospital shift | At a new hospital, detection may fall to about 56% (trained on A, replayed on B) | Patients at the receiving hospital |
| Prevalence shift | PPV falls to 0.15 at 3% septic, rises to 0.44 at 12% | Nurses |
| Unmodeled | Clinician response, treatment effects, and the cost of the snooze (a later, more urgent alert suppressed). Real consequences need silent-mode data | Everyone; this is why silent mode comes first |

The model and explainer never order tests or treatment. Extra antibiotics are a possible
downstream effect of clinicians acting on false alarms, so monitoring tracks it.

## Owner

| Role | Who | Responsibility |
|---|---|---|
| Decision owner | ICU medical director / hospital sepsis committee (charter) | Approves deployment, threshold, alarm limit; receives escalations; decides stop and restart |
| Technical owner | Model maintainer (for this project: Wolf Cribbs) | Runs monitoring, retraining, tests, simulation; keeps the registry |
| Clinical users | Bedside nurses and physicians | Act on alerts with their own judgment; record dismiss reasons |
| Reviewer | Sepsis committee clinician who adjudicates alerts | Labels a monthly sample of alerts as useful / not useful |

## Monitoring

| When | What | Compared with | Source |
|---|---|---|---|
| Silent mode, first 3 months | Score every patient-hour, page nobody. Alert rate, detection before onset, lead time, PPV on adjudicated cases | Simulation: 0.97 alerts/nurse/shift, 85.6%, PPV 0.30 | Logged scores + chart review |
| Weekly (live) | Alerts per nurse per shift; share of alerts dismissed | ≤ 1.0 alerts/nurse/shift; silent-mode baseline | Alert log |
| Monthly | PPV and sensitivity on adjudicated cases; calibration (predicted vs observed by score decile) | Silent-mode values; calibration figure in `figures/calibration_lgbm_v1.png` | Adjudication sample |
| Monthly | Input drift: missingness and distribution of each feature, especially the `*_hours_since` features the model leans on | Training data (`results/evaluation_report.md`, audit findings) | Feature log |
| Quarterly | Subgroup gaps (hospital, age band, sex, ICU unit) in detection and false-alarm rate | Subgroup table in `results/evaluation_report.md` | Adjudication sample |
| Every explainer change | 10 explainer eval cases rerun; trace reviewed | Previous run in `results/llm_trace.jsonl` | `src/explain_llm.py` |

## Contestability

- A clinician can dismiss any alert and must pick a reason (not septic / already treated /
  data error / other). Reasons are reviewed monthly by the technical owner and the reviewer.
- A clinician can ask for the explanation (`A-001`) and flag it as wrong. Flags go into the
  regression cases.
- Patients and families can ask why an alert was raised; the care team answers using the
  evidence record, not the LLM text alone.
- Anyone can report a suspected harm to the decision owner directly.

## Stop conditions

Pause live alerts (return to silent mode) if any of these happens:

1. Alert load above 1.5 alerts per nurse per shift for 2 weeks in a row (50% over the limit the
   committee accepted).
2. Detection before onset below 70% on adjudicated cases for a month (it was 85.6% in the
   simulation; 56% is what a bad hospital shift looked like).
3. PPV below 0.15 for a month (the 3%-prevalence floor in the simulation).
4. A feature's missingness changes by more than 20 percentage points from training, or a
   charting or EHR change touches lab or FiO2 timing (the model leans on when values are charted).
5. Any harm incident linked to an alert, a missed alert, or an explanation.
6. The explainer gives treatment, dose, or diagnosis advice in any logged answer.

## Escalation

- Technical owner notifies the decision owner within 24 hours of a stop condition, with the
  numbers and the monitoring query that showed it.
- The decision owner decides within 1 week: resume, keep silent, correct, or retire.
- Harm incidents also go through the hospital's normal safety-reporting route.

## Correction procedure

1. Find the cause (drift, charting change, threshold, prevalence, a bug).
2. Fix on local data: recalibrate, re-pick the threshold with `src/simulate_alerts.py`, or
   retrain with `src/train.py`.
3. Rerun `python run_all.py` and `pytest` (all must pass), and the 10 explainer cases.
4. Run the new version in silent mode next to the old one for at least 4 weeks.
5. Decision owner approves before it pages anyone.

## Version supersession

- Each new model or threshold gets a new registry ID and version in
  `docs/1_charter_registry/registry.csv` (for example `M-006`, `lgbm_v2`).
- The old row is marked `superseded`, with the ID that replaced it. Its model file, features
  list, and results stay in the repo for audit; nothing is deleted.
- The explainer's evidence record names the model version, so every logged explanation can be
  traced to the model that produced the score.

## Retirement triggers

- An EHR or charting change that alters how often or when labs and FiO2 are recorded.
- A change in the sepsis definition the labels follow (Sepsis-3).
- Drift that a correction does not fix within one cycle.
- A better validated alternative (a new model or a hospital-wide protocol) at equal or lower
  alarm load.
- The decision owner withdraws approval.

On retirement: alerts stop, the registry row becomes `retired`, and the logs are kept.
