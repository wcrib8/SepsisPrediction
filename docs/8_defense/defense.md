# Written defense: Early sepsis prediction in the ICU

## 1. Question, owner, and stakes

Hundreds of hospitals around the globe are bustling with patients, healthcare professionals, and visitors. A common problem that arises when treating patients is Sepsis. In tackling this problem, I wanted to find out if sepsis could be predicted and treated earlier than when it is usually identified in healthcare facilities. This would help healthcare professionals and companies.

To make that into something I could actually test, I narrowed it down to one question: should the ICU rapid-response team be alerted when a patient's predicted sepsis risk exceeds a set alert threshold? The person who gets to answer that is not me. The decision owner is the ICU medical director or the hospital sepsis committee. I am the student analyst, so I recommend and they decide. The people affected are ICU patients and their families, the nurses who would get the alerts, the physicians who respond to them, and the hospital. The stakes go both ways. A missed or late alert can mean sepsis gets treated later, and too many alerts lead to alarm fatigue and possibly extra tests or antibiotics for patients who never had sepsis. My success criteria are to alert at least 80% of septic patients 3 or more hours before onset, at no more than 1 alert per nurse per 12-hour shift.

## 2. Data and observation

Data came from the PhysioNet/Computing in Cardiology Challenge 2019, version 1.0.0, released under CC BY 4.0. PhysioNet says the data comes from ICU patients at three hospital systems. Two were released (hospitals A and B), and the third was kept hidden for scoring and never released, so I could only test across A and B. My copy is a single parquet file with 1,552,210 patient-hours from 40,336 patients. Its SHA-256 checksum is recorded in the data-source manifest, and the pipeline stops if the file does not match.

Each row is one hour of one ICU stay, with whatever vitals and labs were charted that hour. That means missing values are not random. Labs are mostly missing (22 of 26 labs are over 90% missing, and lactate is 97.3% missing), because labs only get ordered when someone is worried. Vitals are charted most hours, but temperature is still 66.2% missing.

The label is not a doctor's diagnosis. It comes from an algorithm based on Sepsis-3, and the organizers shifted it to turn on 6 hours before onset. I treat onset as the first labeled hour plus 6. Patients who were treated without 72 hours of antibiotics, or whose labs were not charted, can be labeled non-septic even if they had sepsis. Also, 426 of the 2,932 septic patients (14.5%) are labeled from their very first hour, so no model can warn early for them. I found 451 physically impossible values (mostly FiO2 above 1.0) and chose to blank them instead of guessing a fix.

## 3. Representations

I built two representations of the same cleaned table. The first is a SQLite database with four tables: patient, hour, variable, and observation. It keeps every value as its own observation with its unit and time, and it passed 8 of 8 join checks, including rebuilding the wide table exactly for sample patients. Its loss is that it is not ready for a model. You have to write queries to get any patient's history back into one row.

The second is a feature-window table with one row per patient-hour and 143 features built only from that hour and earlier hours. It carries the last value forward, flags whether each variable was measured this hour, counts hours since it was last measured, and adds 6-hour summaries for vitals. It is what the model uses, but it loses a lot, and I measured how much. For white blood cell count, only 6.4% of hours have a fresh value, 71.1% are carried forward (median 8 hours old), and 22.5% are still blank. For lactate, the carried value is a median of 12 hours old. So a number that looks current in the window table can be most of a day old, and that matters later for the explanations.

## 4. Evidence

I split patients, not hours, so no patient appears in both training and testing: 24,201 for fitting, 6,051 for validation, and 10,084 for test (689 septic). Thresholds were picked on validation only. All the numbers below are on test patients, with 95% intervals from 300 bootstrap resamples of patients.

| Model | AUROC [95% CI] | AUPRC | Utility [95% CI] |
|---|---|---|---|
| Partial qSOFA (rule) | 0.586 [0.573–0.600] | 0.021 | 0.007 [-0.005–0.022] |
| Decision tree baseline (from Module 4) | 0.632 [0.615–0.648] | 0.028 | 0.073 [0.053–0.096] |
| LightGBM v1 | 0.832 [0.820–0.846] | 0.087 | 0.369 [0.339–0.404] |

The claim I can support is that, in these two hospitals, LightGBM v1 ranks sepsis-labeled hours above other hours much better than either baseline, and the confidence intervals don't overlap. It also held up across 5 different seeds (AUROC 0.829 to 0.831). AUPRC is low for every model because only 1.7% of hours are labeled, but LightGBM is still about 5 times better than random there.

The harder test was moving between hospitals. When I trained only on hospital A, it scored 0.807 on held-out A patients but dropped to 0.738 [0.724–0.750] on hospital B, with utility falling from 0.369 to 0.188. That drop is the main reason I don't think this model should be trusted at a new hospital without checking it there first. Calibration was close at low risk, slightly under-predicted in the 0.01 to 0.04 range, and over-predicted in the top bin (0.14 predicted vs 0.10 observed), so the score works better as a ranking than as an exact probability.

## 5. Failure cases and causal limits

The most surprising thing I found is that the model's top feature is how many hours since FiO2 was last charted. For the highest-scoring septic patient in the test set, 4 of the 6 biggest reasons for the score were charting gaps, not lab values. The model is partly learning how sick patients get charted, so a change in charting habits could change the scores without the patients changing at all. The other failure cases are the patients labeled septic on arrival, the A to B drop, and some uneven groups. SICU septic patients were caught less often (75.8%), and patients 80 and older got more false alarms (41.8% of non-septic patients alerted). None of this is causal. The model shows which records go with the label, not what causes sepsis, and it says nothing about whether alerting would actually improve outcomes. Answering that would take a study where some patients get alerts and others don't.

## 6. Simulation and tradeoffs

To see what an alert would mean for an actual ICU, I replayed the 10,084 test patients hour by hour. An alert fires when the score is over the threshold, unless that patient already alerted in the last 6 hours. I assumed 2 patients per nurse and 12-hour shifts. To check the simulation itself, I gave it a perfect "oracle" score, and it caught every septic patient exactly 6 hours before onset with no false alarms. Its alert counts with no snooze also matched the evaluation exactly.

| Alternative (6 h snooze) | Alerts per nurse per shift | Septic alerted before onset | Missed | PPV per alert |
|---|---|---|---|---|
| No alert | 0 | 0% | 689 | n/a |
| Partial qSOFA | 0.37 | 35.8% | 442 | 0.14 |
| Decision tree baseline | 0.69 | 58.5% | 286 | 0.17 |
| LightGBM, threshold 0.023 | 0.87 | 82.6% | 120 | 0.31 |
| LightGBM, threshold 0.020 | 0.97 | 85.6% | 99 | 0.30 |

Threshold 0.020 is the lowest one that stays under 1 alert per nurse per shift. It alerts 83.0% of septic patients at least 3 hours before onset, so it meets my success criteria on these hospitals. The tradeoff is false alarms: about 7 in 10 alerts are on patients who never become septic, and 39.7% of non-septic patients alert at least once. Across 50 bootstrap replays, detection stayed between 83.0% and 88.6%. The A-trained model replayed on B caught only 56.2%, and at 3% prevalence the PPV falls to 0.15. One limit is that the simulation doesn't model how clinicians respond, or the cost of the snooze hiding a second, more urgent alert.

## 7. Recommendation, authority, and responsibility

My recommendation is to not turn on live alerts yet. Instead, run LightGBM v1 in silent mode at the receiving hospital for a set period, where scores get logged and nobody gets paged, with threshold 0.020 and a 6-hour snooze. Then recalibrate and recheck the threshold on that hospital's own data. I recommend silent mode because the A to B drop shows the model doesn't travel well. The decision to deploy, where, and at what threshold belongs to the sepsis committee, and even the 1 alert per shift limit is their call. If they approve it, nurses and doctors still decide what to do with each alert. The model never orders tests or treatment.

The responsibility plan covers what happens after that. The technical owner checks the alert rate weekly, and PPV, sensitivity, calibration, and input drift monthly, especially the "hours since charted" features. Clinicians can dismiss an alert with a reason, and those reasons get reviewed. The alerts stop if the load goes over 1.5 per nurse per shift for 2 weeks, if detection falls below 70% or PPV below 0.15 for a month, if charting practice changes, or if any harm is linked to an alert. Those go to the decision owner within 24 hours. Fixes get retested and run silently again before going live, a new version gets a new registry ID while the old one is marked superseded, and the model is retired if the charting system or the sepsis definition changes.

I also built a small AI piece: an LLM explainer that turns a score's top reasons into plain language for a clinician, with no diagnosis or treatment advice. On 10 test cases, including asking it for an antibiotic dose, 9 passed the automatic check. The one failure was the check's mistake, not the answer's. These answers were written by Claude in a chat session, not through the API, so it isn't a blind test.

## 8. Reproducibility and what I personally verified

Everything runs from one command, `python run_all.py`, which goes from validating the raw file to building the explainer prompts in about 10 minutes, with seed 42. There are 28 tests, covering checksum failure, no future data in the features, join checks, utility scoring, the simulation, and the explainer check. The registry lists 32 artifacts with versions and dependencies. I traced one row, `p000001_A_h5`, backward to the raw file and forward to its score (0.031), which would have been a false alarm. Things I did and checked myself: downloading the data, making the decision to blank impossible values, running the cleaning step on my laptop and checking the clean CSV, rebuilding the database and window table locally, and choosing silent mode as the recommendation. I used Claude for a lot of the code and documents, and that is recorded in the AI-assistance log.

## 9. Unresolved gaps

The script that combined PhysioNet's per-patient files into my parquet was not saved, so the checksum pins the file but not that step. The hidden third hospital means I could never test on a truly new site. The simulation doesn't model what clinicians actually do with an alert, or the cost of the snooze. The explainer answers still need my human review, and the label itself is an algorithm, not chart review.

Word count: 1,867 (headings not counted)
