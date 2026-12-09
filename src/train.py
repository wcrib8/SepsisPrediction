"""Step 6: train the primary model (LightGBM) and its variants.

Splits (all by patient, fixed seed; see src/split.py):
  test  = 25% of patients, touched only by src/evaluate.py
  train = remaining 75%, split again into fit (80%) and val (20%).
  Models are fit on `fit`; thresholds are chosen on `val` in evaluate.py.
Models saved to models/:
  lgbm_v1        all features except icu_hour, seed 42 (primary model, M-002)
  lgbm_with_icuhour  same plus icu_hour             (stay-length proxy sensitivity)
  lgbm_trainA    fit on hospital A patients only     (external test on hospital B)
  lgbm_seed{1..5}  replications with different seeds
No class weighting: predicted probabilities stay calibrated, and the alert
threshold handles the 1.8% prevalence instead.
"""
import json

import pandas as pd

from src import config
from src.build_windows import feature_columns
from src.split import patient_split

PARAMS = dict(n_estimators=300, learning_rate=0.05, num_leaves=63, min_child_samples=100,
              subsample=0.8, subsample_freq=1, colsample_bytree=0.8, verbose=-1, n_jobs=-1)
REPLICATION_SEEDS = [1, 2, 3, 4, 5]


def splits(df):
    train, test = patient_split(df)
    fit, val = patient_split(train, test_size=0.2)
    return fit, val, test


def train_lgbm(train: pd.DataFrame, features, seed=config.SEED):
    import lightgbm as lgb
    model = lgb.LGBMClassifier(random_state=seed, **PARAMS)
    model.fit(train[features], train[config.OUTCOME])
    return model


def save(model, name, features):
    config.MODELS_DIR.mkdir(exist_ok=True)
    model.booster_.save_model(str(config.MODELS_DIR / f"{name}.txt"))
    (config.MODELS_DIR / f"{name}.features.json").write_text(json.dumps(features))
    print("saved", name)


def main():
    df = pd.read_parquet(config.WINDOWS_PARQUET)
    fit, val, test = splits(df)
    print(f"patients fit/val/test: {fit.patient_key.nunique()}/{val.patient_key.nunique()}/"
          f"{test.patient_key.nunique()}")
    feats = feature_columns(df)
    feats_hour = feature_columns(df, include_icu_hour=True)

    save(train_lgbm(fit, feats), "lgbm_v1", feats)
    save(train_lgbm(fit, feats_hour), "lgbm_with_icuhour", feats_hour)
    save(train_lgbm(fit[fit["hospital"] == "A"], feats), "lgbm_trainA", feats)
    for s in REPLICATION_SEEDS:
        save(train_lgbm(fit, feats, seed=s), f"lgbm_seed{s}", feats)


if __name__ == "__main__":
    main()
