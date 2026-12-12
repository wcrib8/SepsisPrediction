# Recommendation and decision (Deliverable 6)

> Draft from the simulation. Wolf to review and adjust the wording and any choices.

- **Recommendation (mine, as the analyst):** do **not** switch on live alerts yet. Run LightGBM v1 in **silent mode** (scores logged, nobody paged) at the receiving hospital for a set period. Use threshold **0.020** with a **6-hour snooze**. In the simulation that setting alerts 85.6% of septic patients before onset at about 1 alert per nurse per shift. Recalibrate and re-check the threshold on local data before any live use.
- **Why silent mode first:** the same model loses a lot when moved between hospitals (trained on A: AUROC 0.807 → 0.738 on B; detection 85.6% → 56.2% in the replay). Prevalence also changes PPV (0.15 at 3% septic vs 0.44 at 12%).
- **Authority:** the decision owner named in `docs/1_charter_registry/charter.md` decides whether, where, and at what threshold to deploy. The 1-alert-per-nurse-per-shift limit is their call too; I used it only to illustrate. I have no authority to deploy.
- **Action:** if approved, clinicians decide what to do with an alert. The model never orders tests or treatment.
- **Why not the alternatives:** no alert misses all early warnings. Partial qSOFA catches only 35.8% before onset. The decision tree baseline catches 58.5% while alerting more non-septic patients (42.3%) than LightGBM. LightGBM at the utility-optimal threshold (0.023) is a reasonable lower-alarm option (0.87 alerts per nurse per shift, 82.6% detection).
- **Conditions attached:** local silent-mode validation, alert-rate and PPV monitoring, and stop rules as in `docs/7_responsibility/responsibility_plan.md`.
