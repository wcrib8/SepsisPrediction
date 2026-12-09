import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@pytest.fixture
def raw_toy():
    """Tiny raw-format table: 6 patients (2 septic), same columns as the parquet."""
    from src.validate import EXPECTED_COLUMNS
    rng = np.random.default_rng(0)
    frames = []
    for i in range(6):
        n = 20
        d = pd.DataFrame({c: rng.normal(80, 10, n) for c in EXPECTED_COLUMNS
                          if c not in ("patient_id", "hospital", "SepsisLabel",
                                       "Gender", "Unit1", "Unit2", "ICULOS")})
        d["Lactate"] = np.where(rng.random(n) < 0.8, np.nan, d["Lactate"])
        d["Gender"] = i % 2
        d["Unit1"] = 1.0 if i % 3 == 0 else np.nan
        d["Unit2"] = 1.0 if i % 3 == 1 else np.nan
        d["ICULOS"] = np.arange(1, n + 1)
        d["SepsisLabel"] = [0] * 12 + [1] * 8 if i < 2 else 0
        d["patient_id"] = f"p{i:06d}"
        d["hospital"] = "A" if i < 3 else "B"
        frames.append(d)
    return pd.concat(frames, ignore_index=True)
