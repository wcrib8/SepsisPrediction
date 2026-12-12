"""Step 8: deployment simulation (Simulation and alternatives package).

Represented world: held-out test patients replayed hour by hour as an ICU
patient stream. Each hour the model scores the patient; an alert fires when
score >= threshold, unless the same patient already alerted within the last
`snooze_hours` (alarm-fatigue control). Nurses look after NURSE_RATIO patients
over a 12-hour shift.

Not represented (limits): clinician response to alerts, treatment
effects on later vitals/labs, staffing changes, alerts from other systems.

Outputs (results/ and figures/):
  simulation_sweep.csv          every threshold x snooze combination, LightGBM v1
  simulation_alternatives.csv   no alert / qSOFA / decision tree baseline / LightGBM options
  simulation_replications.csv   5 seed models + 50 patient-bootstrap replays at the chosen setting
  simulation_prevalence.csv     chosen setting at 3%, 7.3% (observed), 12% septic patients
  simulation_validation.json    checks of the replay against the real label rates
  simulation_report.md          readable summary;  figures/alert_tradeoff.png
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src import config

SNOOZE_HOURS = 6
NURSE_RATIO = 2          # ICU patients per nurse, assumption for the alert-per-nurse-per-shift metric
SHIFT_HOURS = 12
MAX_ALERTS_PER_NURSE_SHIFT = 1.0   # constraint used for the recommendation (a choice, not a fact)
Y = config.OUTCOME


class Stream:
    """Precomputed per-patient timing for fast repeated replays."""

    def __init__(self, df: pd.DataFrame):
        df = df.reset_index(drop=True)
        self.codes, self.keys = pd.factorize(df["patient_key"], sort=False)
        self.n_pat = len(self.keys)
        self.hour = df["icu_hour"].to_numpy()
        y = df[Y].to_numpy()
        first_label = pd.Series(np.where(y == 1, self.hour, np.inf)).groupby(self.codes).min().to_numpy()
        self.septic = np.isfinite(first_label)
        self.onset = np.where(self.septic, first_label + 6, np.nan)   # onset = first label hour + 6
        self.first_hour = pd.Series(self.hour).groupby(self.codes).min().to_numpy()
        self.n_hours = np.bincount(self.codes, minlength=self.n_pat)
        self.total_hours = len(df)
        self.label_hours = int(y.sum())


def replay(stream: Stream, scores, threshold, snooze_hours=SNOOZE_HOURS):
    """Return alert hours per patient (list of arrays) after applying the snooze rule."""
    cand = np.flatnonzero(np.asarray(scores) >= threshold)
    by_pat = {}
    for i in cand:  # rows are sorted by patient then hour
        by_pat.setdefault(stream.codes[i], []).append(stream.hour[i])
    alerts = {}
    for p, hours in by_pat.items():
        kept, last = [], -np.inf
        for h in hours:
            if not kept or h - last >= snooze_hours:  # snooze 0 keeps every candidate hour
                kept.append(h)
                last = h
        alerts[p] = np.array(kept)
    return alerts


def summarize(stream: Stream, alerts: dict, patients=None) -> dict:
    """Metrics for a replay. `patients` = array of patient codes (may repeat, for bootstrap)."""
    if patients is None:
        patients = np.arange(stream.n_pat)
    n_alerts = np.array([len(alerts.get(p, ())) for p in patients])
    first_alert = np.array([alerts[p][0] if p in alerts and len(alerts[p]) else np.nan for p in patients])
    septic = stream.septic[patients]
    onset = stream.onset[patients]
    hours = stream.n_hours[patients].sum()
    early = septic & (first_alert < onset)
    lead = (onset - first_alert)[early]
    useful = 0  # alerts on septic patients up to 3 h after onset count as useful
    for p in patients[septic]:
        a = alerts.get(p, np.array([]))
        useful += int((a <= stream.onset[p] + 3).sum())
    total = int(n_alerts.sum())
    return {
        "patients": int(len(patients)), "septic_patients": int(septic.sum()),
        "alerts_total": total,
        "alerts_per_nurse_per_shift": float(total / hours * SHIFT_HOURS * NURSE_RATIO),
        "pct_septic_alerted_before_onset": float(early.sum() / max(septic.sum(), 1)),
        "missed_septic_patients": int(septic.sum() - early.sum()),
        "median_lead_time_h": float(np.median(lead)) if len(lead) else np.nan,
        "pct_septic_alerted_6h_plus_before_onset": float((lead >= 6).sum() / max(septic.sum(), 1)),
        "pct_nonseptic_patients_alerted": float((n_alerts[~septic] > 0).mean()),
        "ppv_per_alert": float(useful / total) if total else np.nan,
    }


def run(stream, scores, threshold, snooze=SNOOZE_HOURS, patients=None):
    return summarize(stream, replay(stream, scores, threshold, snooze), patients)


def sweep(stream, scores, thresholds, snoozes=(0, SNOOZE_HOURS, 12)):
    rows = []
    for s in snoozes:
        for t in thresholds:
            rows.append({"threshold": float(t), "snooze_h": s, **run(stream, scores, t, s)})
    return pd.DataFrame(rows)


def choose(sweep_df, max_alerts=MAX_ALERTS_PER_NURSE_SHIFT, snooze=SNOOZE_HOURS):
    """Most early detections among settings that respect the alarm constraint."""
    ok = sweep_df[(sweep_df.snooze_h == snooze) & (sweep_df.alerts_per_nurse_per_shift <= max_alerts)]
    return ok.sort_values(["pct_septic_alerted_before_onset", "threshold"], ascending=[False, False]).iloc[0]


def resample_to_prevalence(stream, target, rng):
    """Patient codes resampled so septic patients make up `target` of the stream."""
    sep, non = np.flatnonzero(stream.septic), np.flatnonzero(~stream.septic)
    n = stream.n_pat
    n_sep = int(round(target * n))
    return np.concatenate([rng.choice(sep, n_sep, replace=True), rng.choice(non, n - n_sep, replace=True)])


def main():
    from src.baseline import fit_tree_baseline, qsofa_partial_score, tree_scores
    from src.evaluate import load_booster
    from src.split import hospital_split
    from src.train import REPLICATION_SEEDS, splits

    df = pd.read_parquet(config.WINDOWS_PARQUET)
    fit, val, test = splits(df)
    test = test.sort_values(["patient_key", "icu_hour"]).reset_index(drop=True)
    stream = Stream(test)
    b, feats = load_booster("lgbm_v1")
    s_test = b.predict(test[feats])
    metrics = json.loads((config.RESULTS_DIR / "metrics.json").read_text())
    thr_utility = next(m["threshold"] for m in metrics["models"] if m["model"].startswith("LightGBM v1"))

    # 1. Sweep thresholds x snooze
    grid = np.unique(np.concatenate([np.quantile(s_test, np.linspace(0.80, 0.999, 30)), [thr_utility]]))
    sw = sweep(stream, s_test, grid)
    best = choose(sw)
    thr_c = float(best["threshold"])
    print(f"chosen threshold {thr_c:.4f} (snooze {SNOOZE_HOURS} h): "
          f"{best['alerts_per_nurse_per_shift']:.2f} alerts/nurse/shift, "
          f"{best['pct_septic_alerted_before_onset']:.1%} septic alerted before onset")

    # 2. Alternatives (all with the same snooze rule)
    tree, med = fit_tree_baseline(fit)
    q = qsofa_partial_score(test).to_numpy()
    tsc = tree_scores(tree, med, test)
    tree_thr = next(m["threshold"] for m in metrics["models"] if m["model"].startswith("Decision tree"))
    alts = [("No alert (status quo)", np.zeros(len(test)), 1.0),
            ("Partial qSOFA, both signs", q, 1.0),
            ("Decision tree baseline", tsc, tree_thr),
            ("LightGBM v1 @ utility-optimal threshold", s_test, thr_utility),
            ("LightGBM v1 @ alarm-constrained threshold", s_test, thr_c)]
    alt_rows = [{"alternative": n, "threshold": t, **run(stream, sc, t)} for n, sc, t in alts]
    alt_df = pd.DataFrame(alt_rows)

    # 3. Replications: seed models + patient bootstrap of the stream
    reps = []
    for s in REPLICATION_SEEDS:
        bs, f = load_booster(f"lgbm_seed{s}")
        reps.append({"replication": f"model seed {s}", **run(stream, bs.predict(test[f]), thr_c)})
    rng = np.random.default_rng(config.SEED)
    alerts_c = replay(stream, s_test, thr_c)
    for i in range(50):
        pick = rng.integers(0, stream.n_pat, stream.n_pat)
        reps.append({"replication": f"bootstrap {i + 1}", **summarize(stream, alerts_c, pick)})
    rep_df = pd.DataFrame(reps)

    # 4. Prevalence sensitivity (patient-level septic share)
    prev_rows = []
    for target in [0.03, float(stream.septic.mean()), 0.12]:
        vals = [summarize(stream, alerts_c, resample_to_prevalence(stream, target, rng)) for _ in range(20)]
        v = pd.DataFrame(vals).mean(numeric_only=True)
        prev_rows.append({"septic_patient_share": round(target, 4), **v.round(4).to_dict()})
    prev_df = pd.DataFrame(prev_rows)

    # 5. External replay: model trained on A, hospital B stream, same chosen threshold
    bA, fA = load_booster("lgbm_trainA")
    _, b_all = hospital_split(df, "A")
    b_all = b_all.sort_values(["patient_key", "icu_hour"]).reset_index(drop=True)
    sB = Stream(b_all)
    ext = run(sB, bA.predict(b_all[fA]), thr_c)

    # 6. Validation against real label rates
    oracle = test[Y].to_numpy().astype(float)
    o_nos = replay(stream, oracle, 0.5, snooze_hours=0)
    o_sum = summarize(stream, replay(stream, oracle, 0.5, snooze_hours=0))
    all_alerts = summarize(stream, replay(stream, np.ones(len(test)), 0.5, snooze_hours=0))
    no_snooze_model = sw[(sw.snooze_h == 0) & np.isclose(sw.threshold, thr_utility)].iloc[0]
    eval_rate = next(m["alert_hours_per_patient_day"] for m in metrics["models"] if m["model"].startswith("LightGBM v1"))
    validation = {
        "oracle_alert_hours_equal_label_hours": int(sum(len(v) for v in o_nos.values())) == stream.label_hours,
        "oracle_catches_all_septic_before_onset": o_sum["pct_septic_alerted_before_onset"] == 1.0,
        "oracle_alerted_patients_equal_septic_patients": len(o_nos) == int(stream.septic.sum()),
        "threshold0_no_snooze_alerts_equal_patient_hours": all_alerts["alerts_total"] == stream.total_hours,
        "no_snooze_alert_rate_matches_evaluate_py": bool(np.isclose(
            no_snooze_model["alerts_per_nurse_per_shift"] / (SHIFT_HOURS * NURSE_RATIO) * 24, eval_rate, rtol=1e-6)),
        "test_septic_patients": int(stream.septic.sum()), "test_label_hours": stream.label_hours,
        "test_patient_hours": stream.total_hours,
    }

    # Save
    R = config.RESULTS_DIR; R.mkdir(exist_ok=True)
    sw.to_csv(R / "simulation_sweep.csv", index=False)
    alt_df.to_csv(R / "simulation_alternatives.csv", index=False)
    rep_df.to_csv(R / "simulation_replications.csv", index=False)
    prev_df.to_csv(R / "simulation_prevalence.csv", index=False)
    (R / "simulation_validation.json").write_text(json.dumps(validation, indent=2))

    fig, ax = plt.subplots(figsize=(8, 6))
    for s, g in sw.groupby("snooze_h"):
        g = g.sort_values("alerts_per_nurse_per_shift")
        ax.plot(g.alerts_per_nurse_per_shift, 100 * g.pct_septic_alerted_before_onset, "o-", ms=3,
                label=f"LightGBM v1, snooze {s} h")
    for _, r in alt_df.iterrows():
        if r.alternative.startswith(("Partial", "Module")):
            ax.plot(r.alerts_per_nurse_per_shift, 100 * r.pct_septic_alerted_before_onset, "s", ms=8,
                    label=f"{r.alternative} (snooze {SNOOZE_HOURS} h)")
    ax.axvline(MAX_ALERTS_PER_NURSE_SHIFT, ls="--", color="grey", label="alarm constraint")
    ax.plot(best.alerts_per_nurse_per_shift, 100 * best.pct_septic_alerted_before_onset, "*", ms=16,
            color="black", label=f"recommended (threshold {thr_c:.3f})")
    ax.set_xlabel(f"Alerts per nurse per {SHIFT_HOURS}-h shift ({NURSE_RATIO} patients per nurse)")
    ax.set_ylabel("Septic patients alerted before onset (%)")
    ax.set_xlim(0, min(6, sw.alerts_per_nurse_per_shift.max()))
    ax.set_title("Early detection vs alarm burden (held-out patients)")
    ax.legend(fontsize=8, loc="lower right"); fig.tight_layout()
    config.FIGURES_DIR.mkdir(exist_ok=True)
    fig.savefig(config.FIGURES_DIR / "alert_tradeoff.png"); plt.close(fig)

    write_report(sw, best, alt_df, rep_df, prev_df, ext, validation, thr_utility)
    print("Saved simulation results to results/ and figures/alert_tradeoff.png")


def write_report(sw, best, alt_df, rep_df, prev_df, ext, validation, thr_utility):
    cols = ["alerts_per_nurse_per_shift", "pct_septic_alerted_before_onset", "missed_septic_patients",
            "median_lead_time_h", "pct_nonseptic_patients_alerted", "ppv_per_alert"]
    boot = rep_df[rep_df.replication.str.startswith("bootstrap")]
    seeds = rep_df[rep_df.replication.str.startswith("model seed")]
    ci = lambda c: f"{boot[c].quantile(.025):.3f}–{boot[c].quantile(.975):.3f}"
    L = ["# Alert simulation report", "", "Generated by `src/simulate_alerts.py` on held-out test patients.",
         f"Assumptions: {NURSE_RATIO} patients per nurse, {SHIFT_HOURS}-h shifts, snooze {SNOOZE_HOURS} h unless stated, "
         f"alarm constraint ≤ {MAX_ALERTS_PER_NURSE_SHIFT} alert per nurse per shift.", "",
         "## Verification and validation", "```", json.dumps(validation, indent=2), "```", "",
         "## Alternatives (same snooze rule)", "```", alt_df[["alternative", "threshold"] + cols].round(3).to_string(index=False), "```", "",
         f"## Recommended setting: LightGBM v1, threshold {best.threshold:.4f}, snooze {SNOOZE_HOURS} h", "",
         f"- Alerts per nurse per shift: {best.alerts_per_nurse_per_shift:.2f} (95% bootstrap {ci('alerts_per_nurse_per_shift')})",
         f"- Septic patients alerted before onset: {best.pct_septic_alerted_before_onset:.1%} (95% bootstrap {ci('pct_septic_alerted_before_onset')})",
         f"- Median lead time: {best.median_lead_time_h:.0f} h; missed septic patients: {int(best.missed_septic_patients)} of {int(best.septic_patients)}",
         f"- Non-septic patients alerted at least once: {best.pct_nonseptic_patients_alerted:.1%}; PPV per alert: {best.ppv_per_alert:.3f}",
         f"- Across 5 seed models: alerts/nurse/shift {seeds.alerts_per_nurse_per_shift.min():.2f}–{seeds.alerts_per_nurse_per_shift.max():.2f}, "
         f"detected before onset {seeds.pct_septic_alerted_before_onset.min():.1%}–{seeds.pct_septic_alerted_before_onset.max():.1%}",
         f"- Same threshold on hospital B (model trained on A): {ext['alerts_per_nurse_per_shift']:.2f} alerts/nurse/shift, "
         f"{ext['pct_septic_alerted_before_onset']:.1%} detected before onset, PPV {ext['ppv_per_alert']:.3f}", "",
         "This is a recommendation to the decision owner, who decides whether and how to deploy.", "",
         "## Prevalence sensitivity (chosen setting, 20 resamples each)", "```",
         prev_df[["septic_patient_share"] + cols].round(3).to_string(index=False), "```", "",
         "## Snooze sensitivity at the recommended threshold", "```"]
    near = sw[np.isclose(sw.threshold, best.threshold)]
    L += [near[["snooze_h"] + cols].round(3).to_string(index=False), "```", "",
          f"## Utility-optimal threshold ({thr_utility:.4f}) for comparison", "```",
          sw[np.isclose(sw.threshold, thr_utility)][["snooze_h"] + cols].round(3).to_string(index=False), "```", "",
          "Full grid: `results/simulation_sweep.csv`. Figure: `figures/alert_tradeoff.png`."]
    (config.RESULTS_DIR / "simulation_report.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
