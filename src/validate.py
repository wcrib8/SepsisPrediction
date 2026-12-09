"""Step 0: check the frozen raw input before anything else runs (controlled failure).

Adapted from Module 9 `recommendation_helpers.validate_input` / `_sha256`.
If the file is missing, changed, or has the wrong shape, the pipeline stops with
a clear message instead of silently producing different results.
"""
import hashlib
from pathlib import Path

import pandas as pd

from src import config

EXPECTED_COLUMNS = {
    "HR", "O2Sat", "Temp", "SBP", "MAP", "DBP", "Resp", "EtCO2", "BaseExcess",
    "HCO3", "FiO2", "pH", "PaCO2", "SaO2", "AST", "BUN", "Alkalinephos",
    "Calcium", "Chloride", "Creatinine", "Bilirubin_direct", "Glucose",
    "Lactate", "Magnesium", "Phosphate", "Potassium", "Bilirubin_total",
    "TroponinI", "Hct", "Hgb", "PTT", "WBC", "Fibrinogen", "Platelets", "Age",
    "Gender", "Unit1", "Unit2", "HospAdmTime", "ICULOS", "SepsisLabel",
    "patient_id", "hospital",
}


class RawDataError(RuntimeError):
    """Raised when the raw input does not match the frozen-source record."""


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def check_file(path=config.RAW_PARQUET, expected_sha=config.RAW_SHA256):
    path = Path(path)
    if not path.exists():
        raise RawDataError(
            f"Raw file not found: {path}. Download sepsis_2019.parquet as described "
            "in data/README.md and place it there unchanged.")
    actual = sha256(path)
    if actual != expected_sha.upper():
        raise RawDataError(
            f"Checksum mismatch for {path.name}: expected {expected_sha}, got {actual}. "
            "The raw file changed; do not continue until the source record is updated.")
    return actual


def check_frame(df: pd.DataFrame, expected_rows=config.RAW_ROWS,
                expected_patients=config.RAW_PATIENTS):
    missing = EXPECTED_COLUMNS - set(df.columns)
    if missing:
        raise RawDataError(f"Raw table is missing columns: {sorted(missing)}")
    if expected_rows is not None and len(df) != expected_rows:
        raise RawDataError(f"Expected {expected_rows} rows, found {len(df)}")
    n_pat = df[["patient_id", "hospital"]].drop_duplicates().shape[0]
    if expected_patients is not None and n_pat != expected_patients:
        raise RawDataError(f"Expected {expected_patients} patients, found {n_pat}")
    if not df["SepsisLabel"].isin([0, 1]).all():
        raise RawDataError("SepsisLabel has values other than 0/1")
    return True


def main():
    print("raw sha256 OK:", check_file())
    check_frame(pd.read_parquet(config.RAW_PARQUET))
    print("raw schema/row/patient counts OK")


if __name__ == "__main__":
    main()
