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


def test_vectorized_matches_loop():
    import numpy as np
    from src.utility import UtilityFrame
    rng = np.random.default_rng(1)
    parts = []
    for i in range(40):
        n = int(rng.integers(5, 60))
        lab = [0] * n
        if i % 3 == 0:
            k = int(rng.integers(0, n))
            lab = [0] * k + [1] * (n - k)
        parts.append(pd.DataFrame({"patient_key": f"p{i}", "sepsis_label": lab}))
    df = pd.concat(parts, ignore_index=True)
    df["pred"] = rng.integers(0, 2, len(df))
    assert abs(UtilityFrame(df).score(df["pred"]) - normalized_utility(df)) < 1e-9
