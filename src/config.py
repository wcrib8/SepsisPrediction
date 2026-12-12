"""Paths, seeds, and frozen-input identities shared by every pipeline step."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Frozen raw input (identity recorded in docs/2_observation/data-source-manifest.yaml)
RAW_PARQUET = ROOT / "data" / "raw" / "sepsis_2019.parquet"
RAW_SHA256 = "058E17393DFD8D3E2621DBDB4A10C866CD8F271C49BA6B7E21EA09E580125D66"
RAW_ROWS = 1_552_210
RAW_PATIENTS = 40_336  # unique (patient_id, hospital)

# Generated artifacts (all gitignored; rebuilt by run_all.py)
CLEAN_CSV = ROOT / "data" / "interim" / "sepsis_2019_clean.csv"
SQLITE_DB = ROOT / "data" / "processed" / "sepsis.db"
WINDOWS_PARQUET = ROOT / "data" / "processed" / "windows.parquet"
MODELS_DIR = ROOT / "models"
RESULTS_DIR = ROOT / "results"
FIGURES_DIR = ROOT / "figures"

SEED = 42  # same seed as the baseline decision tree
TEST_FRACTION = 0.25

OUTCOME = "sepsis_label"
VITALS = ["heart_rate", "o2_sat", "temperature", "systolic_bp",
          "mean_arterial_pressure", "diastolic_bp", "respiration_rate"]
