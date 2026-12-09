# Feedback, responsibility, and revision plan (Deliverable 8) — Decision, action, responsibility, 15 pts
No past module covers this; fill each line.

| Item | Plan |
|---|---|
| Expected consequences | TODO from simulation: early catches/week, alerts per nurse per shift, missed cases; risk of alarm fatigue and extra antibiotics |
| Owner | TODO (decision owner from charter); technical owner: model maintainer |
| Monitoring | Weekly: alert rate, PPV on adjudicated cases, sensitivity, calibration; monthly: input missingness and distribution drift vs training; subgroup gaps |
| Contestability | Clinicians can dismiss an alert with a reason; reasons reviewed monthly; patients/families can request an explanation |
| Stop conditions | TODO e.g. alert rate doubles vs baseline week, sensitivity < Y for 2 weeks, any harm incident linked to an alert |
| Escalation | To the decision owner within 24 h of a stop condition |
| Correction procedure | Recalibrate or retrain on local data; re-run tests and simulation; owner approves |
| Version supersession | New model gets a new registry ID; old version marked `superseded`, kept for audit |
| Retirement triggers | EHR/charting change, Sepsis definition change, sustained drift, a better validated alternative |
