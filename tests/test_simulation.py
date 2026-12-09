"""Verification of the alert simulation against cases with known answers."""
import numpy as np
import pandas as pd
import pytest

from src.simulate_alerts import Stream, replay, run, summarize


@pytest.fixture
def stream_df():
    # 3 patients x 20 h; p0 septic with first label at hour 12 (onset 18); p1, p2 never septic
    rows = []
    for i, lab in enumerate([[0] * 12 + [1] * 8, [0] * 20, [0] * 20]):
        rows.append(pd.DataFrame({"patient_key": f"p{i}", "icu_hour": np.arange(1, 21), "sepsis_label": lab}))
    return pd.concat(rows, ignore_index=True)


def test_threshold_zero_alerts_everyone(stream_df):
    st = Stream(stream_df)
    r = run(st, np.zeros(len(stream_df)), 0.0, snooze=0)
    assert r["alerts_total"] == len(stream_df)
    assert r["pct_nonseptic_patients_alerted"] == 1.0
    assert r["pct_septic_alerted_before_onset"] == 1.0


def test_threshold_above_one_alerts_nobody(stream_df):
    st = Stream(stream_df)
    r = run(st, np.ones(len(stream_df)), 1.01)
    assert r["alerts_total"] == 0 and r["missed_septic_patients"] == 1


def test_oracle_catches_every_septic_patient_with_6h_lead(stream_df):
    st = Stream(stream_df)
    r = run(st, stream_df["sepsis_label"].to_numpy(float), 0.5, snooze=0)
    assert r["pct_septic_alerted_before_onset"] == 1.0
    assert r["median_lead_time_h"] == 6           # first label hour = onset - 6
    assert r["pct_nonseptic_patients_alerted"] == 0.0
    assert r["alerts_total"] == stream_df["sepsis_label"].sum()


def test_snooze_spaces_alerts(stream_df):
    st = Stream(stream_df.iloc[:20])              # one patient, 20 hours, always high score
    alerts = replay(st, np.ones(20), 0.5, snooze_hours=6)
    assert list(alerts[0]) == [1, 7, 13, 19]


def test_bootstrap_patient_list_counts_repeats(stream_df):
    st = Stream(stream_df)
    alerts = replay(st, np.ones(len(stream_df)), 0.5, snooze_hours=0)
    r = summarize(st, alerts, patients=np.array([0, 0, 1]))
    assert r["septic_patients"] == 2 and r["alerts_total"] == 60
