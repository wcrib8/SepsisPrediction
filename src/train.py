"""Step 6: primary model - LightGBM on the feature-window table.

TODO before relying on results:
- choose scale_pos_weight / threshold on a validation split carved from TRAIN
  patients (never on test);
- run the sensitivity variants: drop_icu_hour=True, other window lengths;
- repeat with 5 seeds and record the spread (replications).
"""
import pandas as pd

from src import config
from src.build_windows import feature_columns
from src.split import patient_split


def train_lgbm(train: pd.DataFrame, features, seed=config.SEED):
    import lightgbm as lgb
    y = train[config.OUTCOME]
    model = lgb.LGBMClassifier(
        n_estimators=400, learning_rate=0.05, num_leaves=63,
        scale_pos_weight=(y == 0).sum() / max((y == 1).sum(), 1),
        subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
        random_state=seed, verbose=-1)
    model.fit(train[features], y)
    return model


def main():
    df = pd.read_parquet(config.WINDOWS_PARQUET)
    train, test = patient_split(df)
    features = feature_columns(df)
    model = train_lgbm(train, features)
    config.MODELS_DIR.mkdir(exist_ok=True)
    model.booster_.save_model(str(config.MODELS_DIR / "lgbm_v1.txt"))
    print("Saved", config.MODELS_DIR / "lgbm_v1.txt")


if __name__ == "__main__":
    main()
