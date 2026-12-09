# Data

Nothing in `raw/`, `interim/`, or `processed/` is committed.

1. Get `sepsis_2019.parquet` (the same file used in Module 3; source and
   retrieval details in `docs/2_observation/data-source-manifest.yaml`). Source:
   PhysioNet/CinC Challenge 2019 v1.0.0, https://physionet.org/content/challenge-2019/1.0.0/ (CC BY 4.0).
2. Put it, unchanged, at `data/raw/sepsis_2019.parquet`.
3. `python -m src.validate` checks its SHA-256 against
   `058E17393DFD8D3E2621DBDB4A10C866CD8F271C49BA6B7E21EA09E580125D66`
   and fails loudly if it differs.

TODO: write down exactly where the parquet came from (PhysioNet publishes
per-patient `.psv` files, so note who combined them into one parquet, or add a
script that builds it from the `.psv` files).
