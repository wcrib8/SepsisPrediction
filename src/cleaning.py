"""Step 1: raw parquet -> clean patient-hour table.

Reused from Module 3 `cleaning.py` (same six steps, same output), turned into a
function so tests and run_all.py can call it. Step 4 is vectorized instead of
`df.apply` but gives the same result. No vital/lab values are imputed here.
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


def clean(df: pd.DataFrame, verbose=True) -> pd.DataFrame:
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
    # Stable patient identity: the same patient_id can appear at both hospitals.
    df["patient_key"] = df["patient_id"] + "_" + df["hospital"]

    # Step 6: sort by patient and hour.
    df = df.sort_values(["patient_key", "icu_hour"]).reset_index(drop=True)
    log("Step 6 - sorted; final shape:", df.shape)
    return df


def main():
    check_file()
    raw = pd.read_parquet(config.RAW_PARQUET)
    check_frame(raw)
    out = clean(raw)
    config.CLEAN_CSV.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(config.CLEAN_CSV, index=False)
    print("Saved", config.CLEAN_CSV)


if __name__ == "__main__":
    main()
