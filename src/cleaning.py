"""Step 1: raw parquet -> clean patient-hour table.

Reused from Module 3 `cleaning.py` (same six steps), turned into a function so
tests and run_all.py can call it, plus step 7 (pipeline v3): blank impossible
values using PLAUSIBLE_RANGES, logged to results/plausibility_blanked.csv. Step 4 is vectorized instead of
`df.apply` but gives the same result. No vital/lab values are imputed here; impossible values become blank.
"""
import numpy as np
import pandas as pd

from src import config
from src.validate import check_file, check_frame

RENAME_MAP = {
    "HR": "heart_rate", "O2Sat": "o2_sat", "Temp": "temperature",
    "SBP": "systolic_bp", "MAP": "mean_arterial_pressure", "DBP": "diastolic_bp",
    "Resp": "respiration_rate", "EtCO2": "etco2", "BaseExcess": "base_excess",
    "HCO3": "hco3", "FiO2": "fio2", "pH": "ph", "PaCO2": "paco2", "SaO2": "sao2",
    "AST": "ast", "BUN": "bun", "Alkalinephos": "alkaline_phosphatase",
    "Calcium": "calcium", "Chloride": "chloride", "Creatinine": "creatinine",
    "Bilirubin_direct": "bilirubin_direct", "Glucose": "glucose",
    "Lactate": "lactate", "Magnesium": "magnesium", "Phosphate": "phosphate",
    "Potassium": "potassium", "Bilirubin_total": "bilirubin_total",
    "TroponinI": "troponin_i", "Hct": "hematocrit", "Hgb": "hemoglobin",
    "PTT": "ptt", "WBC": "white_blood_cell_count", "Fibrinogen": "fibrinogen",
    "Platelets": "platelets", "Age": "age", "Gender": "gender",
    "HospAdmTime": "hosp_admit_time", "ICULOS": "icu_hour",
    "SepsisLabel": "sepsis_label",
}


# Step 7 plausibility ranges (inclusive). Values outside are physiologically
# impossible or unit errors and are set to blank (Wolf's decision, Dec 9).
# Only variables with clear hard limits are listed; others are left as recorded.
PLAUSIBLE_RANGES = {
    "heart_rate": (20, 300),            # bpm
    "o2_sat": (20, 100),                # %
    "temperature": (25, 45),            # deg C
    "systolic_bp": (20, 300),           # mm Hg
    "mean_arterial_pressure": (20, 300),
    "diastolic_bp": (10, 300),
    "respiration_rate": (1, 80),        # breaths/min
    "etco2": (0, 100),                  # mm Hg
    "fio2": (0.21, 1.0),                # fraction (room air = 0.21)
    "ph": (6.5, 8.0),
    "sao2": (20, 100),                  # %
    "hematocrit": (5, 75),              # %
}


def blank_implausible(df: pd.DataFrame):
    """Set out-of-range values to NaN; return the frame and a per-variable count log."""
    log = []
    for col, (lo, hi) in PLAUSIBLE_RANGES.items():
        bad = df[col].notna() & ~df[col].between(lo, hi)
        log.append({"variable": col, "low": lo, "high": hi, "n_blanked": int(bad.sum()),
                    "examples": ", ".join(map(str, sorted(df.loc[bad, col].unique())[:5]))})
        df.loc[bad, col] = np.nan
    return df, pd.DataFrame(log)


def clean(df: pd.DataFrame, verbose=True, return_log=False):
    log = print if verbose else (lambda *a, **k: None)
    log("Step 0 - loaded raw table:", df.shape)

    # Step 1: drop exact duplicate rows (a duplicate patient-hour would double-count).
    before = len(df)
    df = df.drop_duplicates()
    log(f"Step 1 - dropped {before - len(df)} exact duplicate rows:", df.shape)

    # Step 2: one snake_case naming convention.
    df = df.rename(columns=RENAME_MAP)

    # Step 3: gender 0/1 -> readable labels (PhysioNet: 1 = male, 0 = female).
    df["gender"] = df["gender"].map({1: "male", 0: "female"})

    # Step 4: collapse Unit1/Unit2 flags into one icu_unit category.
    df["icu_unit"] = np.select([df["Unit1"] == 1, df["Unit2"] == 1],
                               ["MICU", "SICU"], default="unknown")
    df = df.drop(columns=["Unit1", "Unit2"])

    # Step 5: traceable row_id (see docs/2_observation/provenance-trace.md).
    df["row_id"] = (df["patient_id"] + "_" + df["hospital"] + "_h"
                    + df["icu_hour"].astype(int).astype(str))
    # Stable patient identity. Audit (Dec 9) found no patient_id shared across
    # hospitals, but hospital is kept in the key so ids stay unique by construction.
    df["patient_key"] = df["patient_id"] + "_" + df["hospital"]

    # Step 6: sort by patient and hour.
    df = df.sort_values(["patient_key", "icu_hour"]).reset_index(drop=True)
    log("Step 6 - sorted:", df.shape)

    # Step 7: blank physiologically impossible values (ranges above).
    df, blank_log = blank_implausible(df)
    log(f"Step 7 - blanked {blank_log['n_blanked'].sum()} implausible values")
    return (df, blank_log) if return_log else df


def main():
    check_file()
    raw = pd.read_parquet(config.RAW_PARQUET)
    check_frame(raw)
    out, blank_log = clean(raw, return_log=True)
    config.RESULTS_DIR.mkdir(exist_ok=True)
    blank_log.to_csv(config.RESULTS_DIR / "plausibility_blanked.csv", index=False)
    print(blank_log[blank_log["n_blanked"] > 0].to_string(index=False))
    config.CLEAN_CSV.parent.mkdir(parents=True, exist_ok=True)
    # "\n" line endings so the checksum is the same on Windows and Mac/Linux
    out.to_csv(config.CLEAN_CSV, index=False, lineterminator="\n")
    print("Saved", config.CLEAN_CSV)


if __name__ == "__main__":
    main()
