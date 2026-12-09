"""Verification of the utility metric against its definition."""
import pandas as pd

from src.utility import normalized_utility


def _toy():
    septic = pd.DataFrame({"patient_key": "s", "sepsis_label": [0] * 20 + [1] * 10})
    clean = pd.DataFrame({"patient_key": "c", "sepsis_label": [0] * 30})
    return pd.concat([septic, clean], ignore_index=True)


def test_never_alert_scores_zero():
    df = _toy().assign(pred=0)
    assert abs(normalized_utility(df)) < 1e-9


def test_oracle_scores_one():
    df = _toy()
    t_s = 20 + 6  # first label hour + 6
    df["pred"] = [int(t_s - 12 <= t <= t_s + 3) for t in range(30)] + [0] * 30
    assert abs(normalized_utility(df) - 1) < 1e-9


def test_always_alert_is_worse_than_oracle():
    df = _toy().assign(pred=1)
    assert normalized_utility(df) < 1
