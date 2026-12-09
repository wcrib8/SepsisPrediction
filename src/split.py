"""Patient-level train/test split (never split by row).

Same approach as Module 4 (GroupShuffleSplit on patient_id + hospital).
"""
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

from src import config


def patient_split(df: pd.DataFrame, test_size=config.TEST_FRACTION, seed=config.SEED):
    splitter = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=seed)
    train_idx, test_idx = next(splitter.split(df, groups=df["patient_key"]))
    train, test = df.iloc[train_idx], df.iloc[test_idx]
    assert not set(train["patient_key"]) & set(test["patient_key"]), "patient leakage"
    return train, test


def hospital_split(df: pd.DataFrame, train_hospital="A"):
    """External-validation split: train on one hospital, test on the other."""
    return df[df["hospital"] == train_hospital], df[df["hospital"] != train_hospital]
