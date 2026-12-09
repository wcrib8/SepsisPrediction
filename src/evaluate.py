"""Step 7: held-out evaluation with uncertainty (Evidence package).

Report on TEST patients only: AUROC, AUPRC (vs prevalence), utility score,
patient-level sensitivity, calibration. 95% CIs by bootstrapping PATIENTS.
TODO: wire in the baselines + LightGBM, the hospital A -> B external test,
subgroup table (age band, gender, icu_unit, hospital - like Module 2
`summarize_groups`), and a calibration figure.
"""
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from src import config
from src.utility import normalized_utility


def row_metrics(df: pd.DataFrame, score_col="score", threshold=0.5) -> dict:
    y, s = df[config.OUTCOME], df[score_col]
    out = {"auroc": roc_auc_score(y, s), "auprc": average_precision_score(y, s),
           "prevalence": float(y.mean())}
    d = df.assign(pred=(s >= threshold).astype(int))
    out["utility"] = normalized_utility(d)
    per_pat = d.groupby("patient_key").agg(septic=(config.OUTCOME, "max"), alerted=("pred", "max"))
    septic = per_pat[per_pat["septic"] == 1]
    out["patient_sensitivity"] = float(septic["alerted"].mean()) if len(septic) else np.nan
    return out


def bootstrap_ci(df: pd.DataFrame, metric_fn, n_boot=1000, seed=config.SEED, alpha=0.05):
    """Resample patients (not rows) with replacement; percentile CI."""
    rng = np.random.default_rng(seed)
    groups = {k: g for k, g in df.groupby("patient_key", sort=False)}
    keys = np.array(list(groups))
    stats = []
    for _ in range(n_boot):
        pick = rng.choice(keys, size=len(keys), replace=True)
        boot = pd.concat([groups[k].assign(patient_key=f"{k}#{i}") for i, k in enumerate(pick)])
        try:
            stats.append(metric_fn(boot))
        except ValueError:  # resample with a single class
            continue
    lo, hi = np.percentile(stats, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return float(np.mean(stats)), float(lo), float(hi)


def main():
    raise NotImplementedError("TODO: load model + test split, call row_metrics and bootstrap_ci, "
                              "write results/metrics.json")


if __name__ == "__main__":
    main()
