"""Step 8: deployment simulation (Simulation and alternatives package).

Represented world: test patients replayed hour by hour as an ICU patient stream.
An alert fires when risk >= threshold (optional snooze: max one alert per
patient per SNOOZE_HOURS). For each threshold, record:
  alerts per nurse per 12-h shift (assume NURSE_RATIO patients per nurse),
  % septic patients alerted before onset (onset = first label hour + 6),
  median hours of lead time, missed septic patients, alert PPV.
Verification (tests/test_simulation.py): threshold 0 alerts everyone; threshold
>1 alerts no one; oracle scores catch every septic patient.
Validation: compare simulated alert rates with real label rates.
Sensitivity/replication: thresholds, snooze 0/6/12 h, prevalence, 5 seeds.
TODO: implement simulate() and sweep().
"""
SNOOZE_HOURS = 6
NURSE_RATIO = 2  # ICU patients per nurse; state this assumption in the report


def simulate(df, score_col="score", threshold=0.5, snooze_hours=SNOOZE_HOURS):
    raise NotImplementedError


def sweep(df, thresholds, **kwargs):
    raise NotImplementedError
