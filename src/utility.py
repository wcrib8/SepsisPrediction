"""PhysioNet 2019 normalized utility score (re-implementation of the official metric).

Official reference: https://github.com/physionetchallenges/evaluation-2019
Septic onset t_sepsis = first label-1 hour + 6. Predictions 12 h before to 3 h
after onset earn reward; late/missed cost up to -2; false alarms cost -0.05.
Verified by tests/test_utility.py (never-alert = 0, oracle = 1).
"""
import numpy as np
import pandas as pd

DT_EARLY, DT_OPTIMAL, DT_LATE = -12, -6, 3
MAX_U_TP, MIN_U_FN, U_FP, U_TN = 1.0, -2.0, -0.05, 0.0


def _patient_utility(labels, preds):
    n = len(labels)
    is_septic = labels.max() == 1
    t_sepsis = int(np.argmax(labels)) - DT_OPTIMAL if is_septic else None
    m1 = MAX_U_TP / (DT_OPTIMAL - DT_EARLY); b1 = -m1 * DT_EARLY
    m2 = -MAX_U_TP / (DT_LATE - DT_OPTIMAL); b2 = -m2 * DT_LATE
    m3 = MIN_U_FN / (DT_LATE - DT_OPTIMAL); b3 = -m3 * DT_OPTIMAL
    u = np.zeros(n)
    for t in range(n):
        if not is_septic:
            u[t] = U_FP if preds[t] else U_TN
            continue
        if t > t_sepsis + DT_LATE:
            continue
        d = t - t_sepsis
        if preds[t]:
            u[t] = max(m1 * d + b1, U_FP) if t <= t_sepsis + DT_OPTIMAL else m2 * d + b2
        elif t > t_sepsis + DT_OPTIMAL:
            u[t] = m3 * d + b3
    return u.sum()


def normalized_utility(df, pred_col="pred", label_col="sepsis_label", group_col="patient_key"):
    """df must be sorted by hour within each patient."""
    obs = best = none = 0.0
    for _, p in df.groupby(group_col, sort=False):
        y = p[label_col].to_numpy()
        yhat = p[pred_col].to_numpy().astype(int)
        if y.max() == 1:
            t_s = int(np.argmax(y)) - DT_OPTIMAL
            opt = np.array([int(t_s + DT_EARLY <= t <= t_s + DT_LATE) for t in range(len(y))])
        else:
            opt = np.zeros(len(y), dtype=int)
        obs += _patient_utility(y, yhat)
        best += _patient_utility(y, opt)
        none += _patient_utility(y, np.zeros(len(y), dtype=int))
    if best == none:
        raise ValueError("no septic patients in sample; utility undefined")
    return (obs - none) / (best - none)
