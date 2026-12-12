# System charter (Deliverable 3)

| Field | Entry |
|---|---|
| Consequential question | Should the ICU rapid-response team be alerted when a patient's predicted sepsis risk in the next 6 hours exceeds a set alert threshold (recommended: 0.020 for LightGBM v1, with a 6-hour snooze)? |
| Decision owner (authority) | ICU medical director / hospital sepsis committee |
| Recommender (me) | Wolf Cribbs, student analyst. I recommend; I do not decide or act. |
| Actors | Bedside nurses and physicians who respond to alerts |
| Affected parties | ICU patients and families; nurses (alarm fatigue); physicians; hospital |
| In scope | Adult ICU patient-hours, PhysioNet 2019 hospitals A and B, hourly risk scores |
| Out of scope | Treatment advice, ED/ward/pediatric patients, real deployment (see domain-observation-brief.md) |
| Success criteria | Alert ≥ 80% of septic patients ≥ 3 h before onset at ≤ 1 alert per nurse per 12-h shift (2 patients per nurse). Simulation result at threshold 0.020 + 6-h snooze: 83.0% at 0.97 alerts per nurse per shift, so met on the test hospitals; not met when trained on A and replayed on B (56.2% before onset) |
| Current non-authorized action | Retrospective coursework only; no patient care decisions (from Module 3 brief) |
