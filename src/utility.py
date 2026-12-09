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


# ---------- vectorized version (same math; used for large evaluations) ----------
def _row_utility(t, t_sepsis, is_septic, pred):
    """Utility of each row. t, t_sepsis: hour positions within patient; pred: 0/1 arrays."""
    m1 = MAX_U_TP / (DT_OPTIMAL - DT_EARLY); b1 = -m1 * DT_EARLY
    m2 = -MAX_U_TP / (DT_LATE - DT_OPTIMAL); b2 = -m2 * DT_LATE
    m3 = MIN_U_FN / (DT_LATE - DT_OPTIMAL); b3 = -m3 * DT_OPTIMAL
    d = t - t_sepsis
    u = np.zeros(len(t))
    ns = ~is_septic
    u[ns] = np.where(pred[ns] == 1, U_FP, U_TN)
    s = is_septic & (t <= t_sepsis + DT_LATE)
    early = s & (t <= t_sepsis + DT_OPTIMAL)
    late = s & (t > t_sepsis + DT_OPTIMAL)
    p = pred == 1
    u[early & p] = np.maximum(m1 * d[early & p] + b1, U_FP)
    u[late & p] = m2 * d[late & p] + b2
    u[late & ~p] = m3 * d[late & ~p] + b3
    return u


class UtilityFrame:
    """Precomputes per-row timing once so utility for many predictions is fast."""

    def __init__(self, df, label_col="sepsis_label", group_col="patient_key"):
        keys = df[group_col].to_numpy()
        codes, uniq = pd.factorize(keys, sort=False)
        self.codes, self.n_pat = codes, len(uniq)
        self.patient_keys = uniq
        t = df.groupby(group_col, sort=False).cumcount().to_numpy()
        y = df[label_col].to_numpy()
        first_pos = pd.Series(np.where(y == 1, t, np.inf)).groupby(codes).transform("min").to_numpy()
        self.is_septic = np.isfinite(first_pos)
        self.t = t.astype(float)
        self.t_sepsis = np.where(self.is_septic, first_pos - DT_OPTIMAL, 0.0)
        opt = (self.is_septic & (self.t >= self.t_sepsis + DT_EARLY)
               & (self.t <= self.t_sepsis + DT_LATE)).astype(int)
        self.best = self.per_patient(opt)
        self.none = self.per_patient(np.zeros(len(t), dtype=int))

    def per_patient(self, pred):
        u = _row_utility(self.t, self.t_sepsis, self.is_septic, np.asarray(pred).astype(int))
        return np.bincount(self.codes, weights=u, minlength=self.n_pat)

    def score(self, pred, patient_idx=None):
        obs = self.per_patient(pred)
        if patient_idx is None:
            o, b, n = obs.sum(), self.best.sum(), self.none.sum()
        else:
            o, b, n = obs[patient_idx].sum(), self.best[patient_idx].sum(), self.none[patient_idx].sum()
        if b == n:
            raise ValueError("no septic patients in sample; utility undefined")
        return (o - n) / (b - n)
