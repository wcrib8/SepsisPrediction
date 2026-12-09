"""Step 4: second representation = per patient-hour feature-window table.

Materially different from the relational/long representation: one wide row per
patient-hour that summarizes the past `WINDOW` hours. Only rows at or before the
scored hour are used (forward-fill and rolling windows look backward only).
Translation losses to document in docs/3_semantics/representations.md:
forward-fill invents values between lab draws; window stats drop exact timing.
"""
import pandas as pd

from src import config

WINDOW = 6
ID_COLS = ["row_id", "patient_key", "patient_id", "hospital", "icu_hour", config.OUTCOME]
CATEGORICAL = ["gender", "icu_unit"]


def add_features(df: pd.DataFrame, window=WINDOW) -> pd.DataFrame:
    df = df.sort_values(["patient_key", "icu_hour"]).copy()
    g = df.groupby("patient_key", sort=False)
    value_cols = [c for c in df.columns if c not in ID_COLS + CATEGORICAL]

    new = {}
    for c in value_cols:  # was it actually measured this hour? (informative missingness)
        new[c + "_measured"] = df[c].notna().astype("int8")
    new_df = pd.DataFrame(new, index=df.index)
    df[value_cols] = g[value_cols].ffill()  # backward-looking only
    g = df.groupby("patient_key", sort=False)

    roll = {}
    for c in config.VITALS:
        r = g[c].rolling(window, min_periods=1)
        roll[f"{c}_mean{window}"] = r.mean().reset_index(level=0, drop=True)
        roll[f"{c}_min{window}"] = r.min().reset_index(level=0, drop=True)
        roll[f"{c}_max{window}"] = r.max().reset_index(level=0, drop=True)
        roll[f"{c}_diff1"] = g[c].diff()
    roll_df = pd.DataFrame(roll)

    out = pd.concat([df, new_df, roll_df], axis=1)
    out["shock_index"] = out["heart_rate"] / out["systolic_bp"]
    out["pulse_pressure"] = out["systolic_bp"] - out["diastolic_bp"]
    out["gender_male"] = (out["gender"] == "male").astype("int8")
    out = pd.get_dummies(out.drop(columns=["gender"]), columns=["icu_unit"], dtype="int8")
    return out


def feature_columns(df: pd.DataFrame, drop_icu_hour=False):
    cols = [c for c in df.columns if c not in ID_COLS]
    if drop_icu_hour:  # sensitivity run: icu_hour can act as a stay-length proxy
        cols = [c for c in cols if c != "icu_hour"]
    return cols


def main():
    df = pd.read_csv(config.CLEAN_CSV)
    out = add_features(df)
    config.WINDOWS_PARQUET.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(config.WINDOWS_PARQUET, index=False)
    print("Saved", config.WINDOWS_PARQUET, out.shape)


if __name__ == "__main__":
    main()
