"""Step 5: baselines (Evidence package).

1. Majority class ("always no sepsis") - shows why accuracy misleads (Module 4: 0.983).
2. Partial qSOFA rule: respiration_rate >= 22 and systolic_bp <= 100 (mental status
   is not in the data, so this is a 2-of-2 partial score; say so in the report).
3. Decision tree baseline from Module 4 (max_depth=3, class_weight="balanced", 3 vitals,
   training-median fill). See notebooks/decision_tree_baseline_origin.ipynb (the Module 4 original, kept for reference; it reads Module 4 paths and does not run here).
"""
import pandas as pd
from sklearn.tree import DecisionTreeClassifier

from src import config

TREE_FEATURES = ["heart_rate", "respiration_rate", "mean_arterial_pressure"]


def qsofa_partial_score(df: pd.DataFrame) -> pd.Series:
    """0, 0.5, or 1.0: share of the two available qSOFA criteria met this hour."""
    return ((df["respiration_rate"] >= 22).astype(int)
            + (df["systolic_bp"] <= 100).astype(int)) / 2.0


def fit_tree_baseline(train: pd.DataFrame):
    medians = train[TREE_FEATURES].median()
    tree = DecisionTreeClassifier(max_depth=3, class_weight="balanced",
                                  random_state=config.SEED)
    tree.fit(train[TREE_FEATURES].fillna(medians), train[config.OUTCOME])
    return tree, medians


def tree_scores(tree, medians, df: pd.DataFrame):
    return tree.predict_proba(df[TREE_FEATURES].fillna(medians))[:, 1]
