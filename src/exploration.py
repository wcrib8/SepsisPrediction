"""Step 2: exploratory audit (Evidence package).

Reused from Module 3 `exploration.py` (missingness chart and heart-rate chart),
now reading the clean table and adding the patient-level and hospital A vs B
numbers the rubric asks for.
TODO: add distributions for the other vitals and a short written observation
under each chart in docs/4_evidence/evidence_report.md.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from src import config


def audit(df: pd.DataFrame) -> dict:
    per_patient = df.groupby("patient_key")[config.OUTCOME].max()
    summary = {
        "rows": len(df),
        "patients": int(df["patient_key"].nunique()),
        "row_prevalence": float(df[config.OUTCOME].mean()),
        "patient_prevalence": float(per_patient.mean()),
        "duplicates": int(df.duplicated().sum()),
        "by_hospital": df.groupby("hospital").agg(
            rows=(config.OUTCOME, "size"),
            row_prevalence=(config.OUTCOME, "mean"),
            patients=("patient_key", "nunique")).to_dict("index"),
    }
    return summary


def make_figures(df: pd.DataFrame, out_dir=config.FIGURES_DIR):
    out_dir.mkdir(parents=True, exist_ok=True)
    # Chart 1 (Module 3): missingness by column.
    missing_pct = df.isnull().mean().sort_values(ascending=False) * 100
    missing_pct = missing_pct[missing_pct > 0]
    plt.figure(figsize=(10, 8))
    missing_pct.plot(kind="barh")
    plt.xlabel("Percent of patient-hours missing")
    plt.title("Missing values by column")
    plt.gca().invert_yaxis()
    plt.tight_layout()
    plt.savefig(out_dir / "missingness_by_column.png")
    plt.close()

    # Chart 2 (Module 3): heart rate by sepsis label.
    hr = df.dropna(subset=["heart_rate"])
    plt.figure(figsize=(8, 6))
    for lab, name in [(0, "No sepsis label (0)"), (1, "Sepsis label (1)")]:
        plt.hist(hr.loc[hr[config.OUTCOME] == lab, "heart_rate"], bins=40,
                 alpha=0.5, density=True, label=name)
    plt.xlabel("Heart rate (bpm)")
    plt.ylabel("Density")
    plt.title("Heart rate distribution by sepsis_label")
    plt.legend()
    plt.tight_layout()
    plt.savefig(out_dir / "heart_rate_by_sepsis_label.png")
    plt.close()

    # Chart 3 (new): missingness by hospital, for the A vs B comparison.
    by_h = df.groupby("hospital").apply(lambda g: g.isnull().mean() * 100).T
    by_h = by_h[(by_h > 0).any(axis=1)].sort_values(by_h.columns[0])
    by_h.plot(kind="barh", figsize=(10, 9))
    plt.xlabel("Percent missing")
    plt.title("Missingness by hospital")
    plt.tight_layout()
    plt.savefig(out_dir / "missingness_by_hospital.png")
    plt.close()


def main():
    df = pd.read_csv(config.CLEAN_CSV)
    summary = audit(df)
    for k, v in summary.items():
        print(f"{k}: {v}")
    make_figures(df)


if __name__ == "__main__":
    main()
