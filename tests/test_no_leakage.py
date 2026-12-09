"""Leakage checks: patient-level split and backward-only features."""
import numpy as np

from src.build_windows import add_features
from src.cleaning import clean
from src.split import patient_split


def test_split_has_no_shared_patients(raw_toy):
    df = clean(raw_toy, verbose=False)
    train, test = patient_split(df, test_size=0.5)
    assert not set(train["patient_key"]) & set(test["patient_key"])


def test_features_do_not_look_ahead(raw_toy):
    df = clean(raw_toy, verbose=False)
    full = add_features(df)
    # Recompute using only the first 10 hours: features at hour 10 must not change.
    cut = add_features(df[df["icu_hour"] <= 10])
    a = full[full["icu_hour"] == 10].set_index("row_id").sort_index()
    b = cut[cut["icu_hour"] == 10].set_index("row_id").sort_index()
    cols = [c for c in b.columns if c in a.columns and b[c].dtype.kind in "fiu"]
    assert np.allclose(a[cols].to_numpy(float), b[cols].to_numpy(float), equal_nan=True)


def test_cleaning_keeps_every_row(raw_toy):
    df = clean(raw_toy, verbose=False)
    assert len(df) == len(raw_toy)
    assert df["row_id"].is_unique


def test_implausible_values_are_blanked(raw_toy):
    raw = raw_toy.copy()
    raw.loc[0, "FiO2"] = 4000
    raw.loc[1, "Temp"] = 50
    df, log = clean(raw, verbose=False, return_log=True)
    assert not (df["fio2"] > 1.0).any() and not (df["temperature"] > 45).any()
    assert log.set_index("variable").loc["fio2", "n_blanked"] >= 1
