# Simulation and alternatives (Deliverable 6): 15 pts

Code: `src/simulate_alerts.py`. Rerun with `python run_all.py --only simulate` (about 20 s).
Numbers: `results/simulation_report.md` and the CSVs it names. Figure: `figures/alert_tradeoff.png`.

## Model purpose and represented world
**Purpose:** estimate what an hourly sepsis alert would mean for an ICU before anyone deploys it. That means how many septic patients get flagged before onset, how early, how many are missed, and how many alerts nurses would handle.

**Represented world:** the 10,084 held-out test patients (689 septic, 388,186 patient-hours) are replayed hour by hour. Each hour the model scores the patient. An alert fires when the score reaches the threshold, unless that patient already alerted within the snooze window. Onset is the first label hour + 6.

**Assumptions (choices, not facts):** 2 ICU patients per nurse, 12-hour shifts, and an alarm limit of at most 1 alert per nurse per shift for the recommendation. A useful alert is one on a septic patient at or before onset + 3 h.

**Not represented:**
- how clinicians respond, or how treatment changes later vitals and labs (the replay is open-loop)
- staffing changes and alerts from other systems
- the cost of snoozing: a second, more urgent alert suppressed by the snooze. Because detection counts only the first alert, longer snoozes look free in this model, and they are not.

## Verification (does the code do what it says?)
`tests/test_simulation.py` has 5 tests and all pass:
- threshold 0 alerts every patient-hour
- a threshold above 1 alerts nobody
- an oracle (score = label) catches every septic patient exactly 6 h before onset with no false alarms
- a 6-hour snooze on a constantly high score alerts at hours 1, 7, 13, 19
- bootstrap patient lists count repeated patients

## Validation evidence (does it match reality?)
`results/simulation_validation.json` has 5 checks on the real test set, and all are true:
- oracle alert-hours = 6,568 = real label-hours
- the oracle catches all 689 septic patients
- the oracle alerts exactly the septic patients
- threshold 0 gives 388,186 alerts = patient-hours
- the replay's no-snooze alert rate equals `evaluate.py`'s alert-hours per patient-day exactly

External check: the model trained on hospital A, replayed on hospital B at the same threshold, catches only **56.2%** of septic patients before onset (85.6% internally), at 0.48 alerts per nurse per shift.

## Replications and sensitivity
| Varied | Values | Alerts / nurse / shift | Septic alerted before onset |
|---|---|---|---|
| Patient bootstrap (50 replays) | resample patients | 0.97 (95%: 0.95–1.01) | 85.6% (95%: 83.0–88.6%) |
| Model seed (5 models) | seeds 1–5 | 0.97–0.99 | 84.6–86.6% |
| Snooze | 0 / 6 / 12 h | 4.31 / 0.97 / 0.61 | 85.6% in all three (see the limitation above) |
| Septic share of patients | 3% / 6.8% / 12% | 0.86 / 0.98 / 1.12 | 84.6 / 85.8 / 86.1% |
| PPV per alert vs prevalence | 3% / 6.8% / 12% | — | 0.15 / 0.29 / 0.44 |
| Threshold | 31 values (`simulation_sweep.csv`) | 0.01–4.8 | 3–88% |

Prevalence matters most for **PPV**. At a hospital with 3% septic patients, only about 1 in 7 alerts would be on a septic patient.

## Objectives, constraints, tradeoffs
**Objective:** maximize septic patients alerted before onset. **Constraint:** at most 1 alert per nurse per 12-h shift (snooze 6 h).

| Alternative (snooze 6 h) | Threshold | Alerts / nurse / shift | Septic alerted before onset | Missed (of 689) | Non-septic patients ever alerted | PPV per alert |
|---|---|---|---|---|---|---|
| No alert (status quo) | — | 0 | 0% | 689 | 0% | — |
| Partial qSOFA (both signs) | 1.0 | 0.37 | 35.8% | 442 | 28.1% | 0.14 |
| Decision tree baseline (from Module 4) | 0.638 | 0.69 | 58.5% | 286 | 42.3% | 0.17 |
| LightGBM v1, utility-optimal | 0.023 | 0.87 | 82.6% | 120 | 35.1% | 0.31 |
| **LightGBM v1, alarm-constrained** | **0.020** | **0.97** | **85.6%** | **99** | **39.7%** | **0.30** |

**Tradeoffs to state plainly:**
- At a similar or lower alarm load, LightGBM catches far more septic patients than either rule.
- Lowering the threshold from 0.023 to 0.020 catches 21 more septic patients but alerts 4.6 points more non-septic patients.
- The median lead time is about 30 h, so many first alerts come long before onset. Those are earlier than the 12-hour window the challenge rewards, and may read as "this patient is sick" rather than "sepsis is coming".
- About 4 in 10 non-septic patients get at least one alert during their stay.
