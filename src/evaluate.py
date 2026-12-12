"""Step 7: held-out evaluation with uncertainty (Evidence package).

Everything is scored on TEST patients only; thresholds are chosen on VAL
patients by maximizing the normalized utility. 95% CIs come from bootstrapping
patients. Outputs: results/metrics.json, results/evaluation_report.md,
figures/calibration_lgbm_v1.png, figures/pr_curves.png, figures/feature_importance.png.
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.metrics import (average_precision_score, brier_score_loss,
                             precision_recall_curve, roc_auc_score)

from src import config
from src.baseline import fit_tree_baseline, qsofa_partial_score, tree_scores
from src.split import hospital_split
from src.train import REPLICATION_SEEDS, splits
from src.utility import UtilityFrame

N_BOOT = 300
Y = config.OUTCOME


def load_booster(name):
    import lightgbm as lgb
    booster = lgb.Booster(model_file=str(config.MODELS_DIR / f"{name}.txt"))
    feats = json.loads((config.MODELS_DIR / f"{name}.features.json").read_text())
    return booster, feats


def choose_threshold(val, scores, candidates=None):
    uf = UtilityFrame(val)
    if candidates is None:
        candidates = np.unique(np.quantile(scores, np.linspace(0.80, 0.995, 40)))
    results = [(uf.score((scores >= t).astype(int)), t) for t in candidates]
    return max(results)[1]


def alert_stats(df, pred):
    d = df[["patient_key", "icu_hour", Y]].assign(pred=pred)
    g = d.groupby("patient_key", sort=False)
    first_label = d[d[Y] == 1].groupby("patient_key")["icu_hour"].min()
    first_hour = g["icu_hour"].min()
    onset = first_label + 6
    first_alert = d[d.pred == 1].groupby("patient_key")["icu_hour"].min()
    septic = first_label.index
    alerted = first_alert.reindex(septic)
    before_onset = alerted.notna() & (alerted < onset)
    lead = (onset - alerted)[before_onset]
    nonseptic = g[Y].max() == 0
    fp_pat = g["pred"].max()[nonseptic]
    on_arrival = first_label == first_hour.reindex(septic)
    return {
        "patient_sensitivity": float(alerted.notna().mean()),
        "pct_septic_alerted_before_onset": float(before_onset.mean()),
        "pct_alerted_before_onset_excl_labeled_on_arrival": float(before_onset[~on_arrival].mean()),
        "median_lead_time_h": float(lead.median()) if len(lead) else None,
        "pct_nonseptic_patients_ever_alerted": float(fp_pat.mean()),
        "alert_hours_per_patient_day": float(d.pred.sum() / len(d) * 24),
        "ppv_alert_hour": float(d.loc[d.pred == 1, Y].mean()) if d.pred.sum() else None,
    }


def bootstrap(test, uf, scores, pred, n_boot=N_BOOT, seed=config.SEED):
    rng = np.random.default_rng(seed)
    rows_by_pat = pd.Series(np.arange(len(test))).groupby(uf.codes).apply(np.array).to_list()
    y = test[Y].to_numpy()
    out = {"auroc": [], "auprc": [], "utility": []}
    for _ in range(n_boot):
        pick = rng.integers(0, uf.n_pat, uf.n_pat)
        idx = np.concatenate([rows_by_pat[i] for i in pick])
        if y[idx].min() == y[idx].max():
            continue
        out["auroc"].append(roc_auc_score(y[idx], scores[idx]))
        out["auprc"].append(average_precision_score(y[idx], scores[idx]))
        out["utility"].append(uf.score(pred, patient_idx=pick))
    return {k: [round(float(np.percentile(v, 2.5)), 4), round(float(np.percentile(v, 97.5)), 4)]
            for k, v in out.items()}


def evaluate_model(name, test, val, test_scores, val_scores, candidates=None, n_boot=N_BOOT):
    thr = choose_threshold(val, val_scores, candidates)
    pred = (test_scores >= thr).astype(int)
    uf = UtilityFrame(test)
    y = test[Y].to_numpy()
    res = {"model": name, "threshold": float(thr),
           "auroc": float(roc_auc_score(y, test_scores)),
           "auprc": float(average_precision_score(y, test_scores)),
           "prevalence": float(y.mean()),
           "brier": float(brier_score_loss(y, np.clip(test_scores, 0, 1))),
           "utility": float(uf.score(pred))}
    res.update(alert_stats(test, pred))
    if n_boot:
        res["ci95"] = bootstrap(test, uf, test_scores, pred, n_boot)
    print(f"{name}: AUROC {res['auroc']:.3f} AUPRC {res['auprc']:.3f} utility {res['utility']:.3f}")
    return res


def subgroup_table(test, scores, pred):
    t = test.assign(score=scores, pred=pred)
    t["age_band"] = pd.cut(t["age"], [0, 45, 65, 80, 200], right=False,
                           labels=["<45", "45-64", "65-79", "80+"])
    t["gender"] = np.where(t["gender_male"] == 1, "male", "female")
    t["icu_unit"] = np.select([t.get("icu_unit_MICU", 0) == 1, t.get("icu_unit_SICU", 0) == 1],
                              ["MICU", "SICU"], "unknown")
    rows = []
    for col in ["hospital", "age_band", "gender", "icu_unit"]:
        for level, g in t.groupby(col, observed=True):
            if g[Y].nunique() < 2:
                continue
            st = alert_stats(g, g["pred"].to_numpy())
            rows.append({"group": col, "level": str(level), "patients": g.patient_key.nunique(),
                         "septic_patients": int(g.groupby("patient_key")[Y].max().sum()),
                         "auroc": round(roc_auc_score(g[Y], g["score"]), 3),
                         "patient_sensitivity": round(st["patient_sensitivity"], 3),
                         "pct_nonseptic_alerted": round(st["pct_nonseptic_patients_ever_alerted"], 3)})
    return pd.DataFrame(rows)


def main():
    df = pd.read_parquet(config.WINDOWS_PARQUET)
    fit, val, test = splits(df)
    clean_cols = ["row_id", "age", "gender_male"]
    results, scores_for_plot = [], {}

    # Baseline 1: partial qSOFA (thresholds 0.5 = one sign, 1.0 = both signs)
    q_val, q_test = qsofa_partial_score(val).to_numpy(), qsofa_partial_score(test).to_numpy()
    results.append(evaluate_model("qSOFA partial (rule)", test, val, q_test, q_val, candidates=[0.5, 1.0]))
    scores_for_plot["qSOFA partial"] = q_test

    # Baseline 2: decision tree from Module 4 (3 vitals, depth 3, balanced)
    tree, med = fit_tree_baseline(fit)
    t_val, t_test = tree_scores(tree, med, val), tree_scores(tree, med, test)
    results.append(evaluate_model("Decision tree baseline", test, val, t_test, t_val,
                                  candidates=np.unique(t_val)))
    scores_for_plot["Decision tree baseline"] = t_test

    # Primary model + icu_hour sensitivity
    for name, label in [("lgbm_v1", "LightGBM v1 (primary)"),
                        ("lgbm_with_icuhour", "LightGBM + icu_hour (sensitivity)")]:
        b, feats = load_booster(name)
        s_val, s_test = b.predict(val[feats]), b.predict(test[feats])
        results.append(evaluate_model(label, test, val, s_test, s_val))
        if name == "lgbm_v1":
            primary = (b, feats, s_test, results[-1]["threshold"])
            scores_for_plot["LightGBM v1"] = s_test

    # External: train on hospital A (fit), threshold on A val, test on ALL hospital B patients
    b, feats = load_booster("lgbm_trainA")
    _, b_all = hospital_split(df, "A")
    val_a = val[val.hospital == "A"]
    test_a = test[test.hospital == "A"]
    results.append(evaluate_model("LightGBM trained on A, tested on all of B", b_all, val_a,
                                  b.predict(b_all[feats]), b.predict(val_a[feats])))
    results.append(evaluate_model("LightGBM trained on A, tested on held-out A", test_a, val_a,
                                  b.predict(test_a[feats]), b.predict(val_a[feats])))

    # Replications (seeds)
    reps = []
    for s in REPLICATION_SEEDS:
        bs, f = load_booster(f"lgbm_seed{s}")
        r = evaluate_model(f"seed {s}", test, val, bs.predict(test[f]), bs.predict(val[f]), n_boot=0)
        reps.append({k: r[k] for k in ["model", "auroc", "auprc", "utility", "patient_sensitivity"]})

    # Subgroups, calibration, importance for the primary model
    b, feats, s_test, thr = primary
    sub = subgroup_table(test, s_test, (s_test >= thr).astype(int))

    config.FIGURES_DIR.mkdir(exist_ok=True)
    frac_pos, mean_pred = calibration_curve(test[Y], s_test, n_bins=15, strategy="quantile")
    plt.figure(figsize=(6, 6))
    plt.plot([0, mean_pred.max()], [0, mean_pred.max()], "--", color="grey", label="perfect")
    plt.plot(mean_pred, frac_pos, "o-", label="LightGBM v1")
    plt.xlabel("Mean predicted risk (per bin)"); plt.ylabel("Observed share of sepsis-labeled hours")
    plt.title("Calibration on held-out patients"); plt.legend(); plt.tight_layout()
    plt.savefig(config.FIGURES_DIR / "calibration_lgbm_v1.png"); plt.close()

    plt.figure(figsize=(7, 6))
    for lab, sc in scores_for_plot.items():
        p, r, _ = precision_recall_curve(test[Y], sc)
        plt.plot(r, p, label=f"{lab} (AUPRC {average_precision_score(test[Y], sc):.3f})")
    plt.axhline(test[Y].mean(), ls="--", color="grey", label=f"prevalence {test[Y].mean():.3f}")
    plt.xlabel("Recall (sepsis-labeled hours)"); plt.ylabel("Precision")
    plt.title("Precision-recall on held-out patients"); plt.legend(); plt.tight_layout()
    plt.savefig(config.FIGURES_DIR / "pr_curves.png"); plt.close()

    imp = pd.Series(b.feature_importance("gain"), index=feats).sort_values(ascending=False)
    top = (imp / imp.sum()).head(15)[::-1]
    plt.figure(figsize=(7, 6)); top.plot(kind="barh")
    plt.xlabel("Share of total gain"); plt.title("LightGBM v1: top 15 features")
    plt.tight_layout(); plt.savefig(config.FIGURES_DIR / "feature_importance.png"); plt.close()

    config.RESULTS_DIR.mkdir(exist_ok=True)
    payload = {"split": {"fit_patients": int(fit.patient_key.nunique()),
                         "val_patients": int(val.patient_key.nunique()),
                         "test_patients": int(test.patient_key.nunique()),
                         "test_septic_patients": int(test.groupby("patient_key")[Y].max().sum())},
               "models": results, "replications": reps,
               "top_features": (imp / imp.sum()).head(15).round(4).to_dict(),
               "subgroups": sub.to_dict("records")}
    (config.RESULTS_DIR / "metrics.json").write_text(json.dumps(payload, indent=2))
    write_report(payload, sub)
    print("Saved results/metrics.json and results/evaluation_report.md")


def _fmt(r, k):
    v, ci = r[k], r.get("ci95", {}).get(k)
    return f"{v:.3f} [{ci[0]:.3f}–{ci[1]:.3f}]" if ci else f"{v:.3f}"


def write_report(p, sub):
    L = ["# Evaluation report", "", "Generated by `src/evaluate.py`. All numbers are on held-out test patients "
         "unless the row says otherwise. Thresholds were chosen on validation patients to maximize utility. "
         f"95% CIs: {N_BOOT} bootstrap resamples of patients.", "",
         f"Split: fit {p['split']['fit_patients']:,} / val {p['split']['val_patients']:,} / "
         f"test {p['split']['test_patients']:,} patients ({p['split']['test_septic_patients']:,} septic in test).", "",
         "## Models", "",
         "| Model | Threshold | AUROC [95% CI] | AUPRC [95% CI] | Utility [95% CI] | Patient sensitivity | "
         "% septic alerted before onset | same, excl. labeled-on-arrival | Median lead (h) | % non-septic ever alerted | Alert hours / patient-day |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in p["models"]:
        L.append(f"| {r['model']} | {r['threshold']:.3f} | {_fmt(r,'auroc')} | {_fmt(r,'auprc')} | {_fmt(r,'utility')} | "
                 f"{r['patient_sensitivity']:.3f} | {r['pct_septic_alerted_before_onset']:.3f} | "
                 f"{r['pct_alerted_before_onset_excl_labeled_on_arrival']:.3f} | {r['median_lead_time_h']} | "
                 f"{r['pct_nonseptic_patients_ever_alerted']:.3f} | {r['alert_hours_per_patient_day']:.2f} |")
    L += ["", f"Prevalence of sepsis-labeled hours in test: {p['models'][0]['prevalence']:.4f} (AUPRC of a random model).", "",
          "## Replications (LightGBM, 5 seeds, same split)", "", "| Seed | AUROC | AUPRC | Utility | Patient sensitivity |", "|---|---|---|---|---|"]
    for r in p["replications"]:
        L.append(f"| {r['model']} | {r['auroc']:.4f} | {r['auprc']:.4f} | {r['utility']:.4f} | {r['patient_sensitivity']:.3f} |")
    L += ["", "## Subgroups (LightGBM v1 at its threshold)", "", "```", sub.to_string(index=False), "```", "",
          "## Top features (share of gain)", ""]
    L += [f"- {k}: {v:.3f}" for k, v in p["top_features"].items()]
    L += ["", "Figures: `figures/pr_curves.png`, `figures/calibration_lgbm_v1.png`, `figures/feature_importance.png`."]
    (config.RESULTS_DIR / "evaluation_report.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
