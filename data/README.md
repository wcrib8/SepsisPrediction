# Data

Nothing in `raw/`, `interim/`, or `processed/` is committed.

1. Get `sepsis_2019.parquet` (the same file used in Module 3; source and
   retrieval details in `docs/2_observation/data-source-manifest.yaml`). Source:
   PhysioNet/CinC Challenge 2019 v1.0.0, https://physionet.org/content/challenge-2019/1.0.0/ (CC BY 4.0).
2. Put it, unchanged, at `data/raw/sepsis_2019.parquet`.
3. `python -m src.validate` checks its SHA-256 against
   `058E17393DFD8D3E2621DBDB4A10C866CD8F271C49BA6B7E21EA09E580125D66`
   and fails loudly if it differs.

## Where the parquet came from
- Source: PhysioNet/CinC Challenge 2019, "Early Prediction of Sepsis from Clinical
  Data", version 1.0.0, https://physionet.org/content/challenge-2019/1.0.0/#files-panel
  (CC BY 4.0). Distributor: PhysioNet (MIT Laboratory for Computational Physiology).
- Retrieved: 2026-09-28 18:15:00 UTC (Module 3, recorded in
  `docs/2_observation/data-source-manifest.yaml`).
- PhysioNet distributes the training data as one pipe-delimited `.psv` file per
  patient (20,336 in set A, 20,000 in set B). The project uses them as a single
  `sepsis_2019.parquet` (1,552,210 rows, 40,336 patients) with `patient_id` and
  `hospital` (A/B) columns added.
- Frozen identity: raw SHA-256
  `058E17393DFD8D3E2621DBDB4A10C866CD8F271C49BA6B7E21EA09E580125D66`.
  This checksum, not a script, is what pins the raw input.
- Known gap: the step that combined the `.psv` files into the parquet was not
  recorded. No combining script survives from Module 3 (its `src/` only has
  `cleaning.py` and `exploration.py`, which start from the parquet), and the
  Module 3 manifest lists the parquet as the raw file. Anyone rebuilding from the
  `.psv` download should expect the same rows and columns but not a byte-identical
  file, so the SHA-256 check would fail on a rebuilt copy.
