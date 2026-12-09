# Simulation and alternatives (Deliverable 6) — 15 pts
No past module covers this; see src/simulate_alerts.py for the design.

## Model purpose and represented world
TODO: what the simulation stands for (test patients replayed as an ICU stream), what it ignores (clinician response, treatment effects, staffing changes).

## Verification
TODO: results of tests/test_simulation.py (threshold 0 → everyone alerted; > 1 → nobody; oracle → all septic caught).

## Validation evidence
TODO: simulated alert rate vs real label rate; cross-hospital replay.

## Replications and sensitivity
| Varied | Values | Effect on alerts/nurse/shift | Effect on % caught early |
|---|---|---|---|
| Threshold | grid | | |
| Snooze | 0 / 6 / 12 h | | |
| Prevalence | resample septic share | | |
| Seed | 5 seeds | | |
| ICULOS feature | with / without | | |

## Objectives, constraints, tradeoffs
Objective: maximize septic patients alerted ≥ 3 h before onset. Constraint: ≤ TODO alerts per nurse per shift.
| Alternative | Alerts/nurse/shift | % septic caught early | Median lead (h) | Missed |
|---|---|---|---|---|
| No alert (status quo) | 0 | 0 | — | all |
| Partial qSOFA rule | | | | |
| LightGBM @ high-sensitivity threshold | | | | |
| LightGBM @ low-alarm threshold | | | | |
Figure: tradeoff curve (TODO `figures/alert_tradeoff.png`).
