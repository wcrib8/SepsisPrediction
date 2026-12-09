"""Step 3: representation 1 - relational (SQLite). Pattern from Module 7.

Schema (one fact per place; keys enforce identity):
  patient(patient_key PK, patient_id, hospital, age, gender, icu_unit, hosp_admit_time,
          first_icu_hour, last_icu_hour, n_hours, sepsis_ever, first_label_hour, onset_hour)
  hour(row_id PK, patient_key FK->patient, icu_hour, sepsis_label, UNIQUE(patient_key, icu_hour))
  variable(variable PK, kind, unit_documented, unit_assumed)
  observation(row_id FK->hour, variable FK->variable, value, PK(row_id, variable))
     -- long format: one row per value actually recorded; "not measured" = no row.
Join checks (also in tests/test_join.py) run after every build and are saved
to results/sqlite_join_checks.json; example query results go to
results/sqlite_example_queries.md.
"""
import json
import sqlite3

import numpy as np
import pandas as pd

from src import config

STATIC = ["age", "gender", "icu_unit", "hosp_admit_time"]
HOUR_COLS = ["row_id", "patient_key", "icu_hour", config.OUTCOME]
ID_COLS = ["row_id", "patient_key", "patient_id", "hospital", "icu_hour", config.OUTCOME] + STATIC

# kind, unit as documented by PhysioNet, unit assumed after the Dec 9 audit
VARIABLES = {
    "heart_rate": ("vital", "beats/min", "beats/min"),
    "o2_sat": ("vital", "%", "%"),
    "temperature": ("vital", "deg C", "deg C"),
    "systolic_bp": ("vital", "mm Hg", "mm Hg"),
    "mean_arterial_pressure": ("vital", "mm Hg", "mm Hg"),
    "diastolic_bp": ("vital", "mm Hg", "mm Hg"),
    "respiration_rate": ("vital", "breaths/min", "breaths/min"),
    "etco2": ("vital", "mm Hg", "mm Hg"),
    "base_excess": ("lab", "mmol/L", "mmol/L"),
    "hco3": ("lab", "mmol/L", "mmol/L"),
    "fio2": ("lab", "%", "fraction (0.21-1.0)"),
    "ph": ("lab", "none", "none"),
    "paco2": ("lab", "mm Hg", "mm Hg"),
    "sao2": ("lab", "%", "%"),
    "ast": ("lab", "IU/L", "IU/L"),
    "bun": ("lab", "mg/dL", "mg/dL"),
    "alkaline_phosphatase": ("lab", "IU/L", "IU/L"),
    "calcium": ("lab", "mg/dL", "mg/dL"),
    "chloride": ("lab", "mmol/L", "mmol/L"),
    "creatinine": ("lab", "mg/dL", "mg/dL"),
    "bilirubin_direct": ("lab", "mg/dL", "mg/dL"),
    "glucose": ("lab", "mg/dL", "mg/dL"),
    "lactate": ("lab", "mg/dL", "mmol/L"),
    "magnesium": ("lab", "mmol/dL", "mg/dL"),
    "phosphate": ("lab", "mg/dL", "mg/dL"),
    "potassium": ("lab", "mmol/L", "mmol/L"),
    "bilirubin_total": ("lab", "mg/dL", "mg/dL"),
    "troponin_i": ("lab", "ng/mL", "ng/mL"),
    "hematocrit": ("lab", "%", "%"),
    "hemoglobin": ("lab", "g/dL", "g/dL"),
    "ptt": ("lab", "seconds", "seconds"),
    "white_blood_cell_count": ("lab", "count x10^3/uL", "count x10^3/uL"),
    "fibrinogen": ("lab", "mg/dL", "mg/dL"),
    "platelets": ("lab", "count x10^3/uL", "count x10^3/uL"),
}

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE patient (
    patient_key TEXT PRIMARY KEY, patient_id TEXT NOT NULL, hospital TEXT NOT NULL,
    age REAL, gender TEXT, icu_unit TEXT, hosp_admit_time REAL,
    first_icu_hour INTEGER, last_icu_hour INTEGER, n_hours INTEGER,
    sepsis_ever INTEGER NOT NULL, first_label_hour INTEGER, onset_hour INTEGER);
CREATE TABLE hour (
    row_id TEXT PRIMARY KEY,
    patient_key TEXT NOT NULL REFERENCES patient(patient_key),
    icu_hour INTEGER NOT NULL, sepsis_label INTEGER NOT NULL,
    UNIQUE (patient_key, icu_hour));
CREATE TABLE variable (
    variable TEXT PRIMARY KEY, kind TEXT NOT NULL,
    unit_documented TEXT, unit_assumed TEXT);
CREATE TABLE observation (
    row_id TEXT NOT NULL REFERENCES hour(row_id),
    variable TEXT NOT NULL REFERENCES variable(variable),
    value REAL NOT NULL,
    PRIMARY KEY (row_id, variable)) WITHOUT ROWID;
"""

EXAMPLE_QUERIES = {
    "Sepsis rate by hospital and ICU unit (patients)": """
        SELECT hospital, icu_unit, COUNT(*) AS patients, SUM(sepsis_ever) AS septic,
               ROUND(100.0 * AVG(sepsis_ever), 2) AS pct_septic
        FROM patient GROUP BY hospital, icu_unit ORDER BY hospital, icu_unit;""",
    "Most-measured labs (share of patient-hours with a value)": """
        SELECT o.variable, COUNT(*) AS n_values,
               ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM hour), 2) AS pct_hours
        FROM observation o JOIN variable v USING (variable)
        WHERE v.kind = 'lab' GROUP BY o.variable ORDER BY n_values DESC LIMIT 5;""",
    "Hours of history before the first sepsis label": """
        SELECT CASE WHEN first_label_hour - first_icu_hour = 0 THEN '0 (labeled on arrival)'
                    WHEN first_label_hour - first_icu_hour < 6 THEN '1-5'
                    WHEN first_label_hour - first_icu_hour < 24 THEN '6-23'
                    ELSE '24+' END AS hours_before_label,
               COUNT(*) AS septic_patients
        FROM patient WHERE sepsis_ever = 1 GROUP BY 1 ORDER BY MIN(first_label_hour - first_icu_hour);""",
}
EXAMPLE_QUERIES["Lab values per patient-day, septic vs non-septic"] = """
    WITH labs AS (
        SELECT h.patient_key, COUNT(*) AS n_labs
        FROM observation o JOIN hour h ON h.row_id = o.row_id
        JOIN variable v ON v.variable = o.variable
        WHERE v.kind = 'lab' GROUP BY h.patient_key)
    SELECT p.sepsis_ever, COUNT(*) AS patients,
           ROUND(SUM(COALESCE(l.n_labs, 0)) * 24.0 / SUM(p.n_hours), 2) AS lab_values_per_patient_day
    FROM patient p LEFT JOIN labs l USING (patient_key)
    GROUP BY p.sepsis_ever;"""


def patient_table(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("patient_key", sort=False)
    pat = g[["patient_id", "hospital"] + STATIC].first()
    pat["first_icu_hour"] = g["icu_hour"].min()
    pat["last_icu_hour"] = g["icu_hour"].max()
    pat["n_hours"] = g.size()
    pat["sepsis_ever"] = g[config.OUTCOME].max()
    first = df[df[config.OUTCOME] == 1].groupby("patient_key")["icu_hour"].min()
    pat["first_label_hour"] = first
    pat["onset_hour"] = first + 6  # label turns on 6 h before Sepsis-3 onset
    return pat.reset_index()


def observation_table(df: pd.DataFrame) -> pd.DataFrame:
    long = df.melt(id_vars=["row_id"], value_vars=list(VARIABLES),
                   var_name="variable", value_name="value")
    return long.dropna(subset=["value"])


def build(df: pd.DataFrame, db_path=config.SQLITE_DB) -> sqlite3.Connection:
    db_path = str(db_path)
    if db_path != ":memory:":
        config.SQLITE_DB.parent.mkdir(parents=True, exist_ok=True)
        if config.SQLITE_DB.exists() and db_path == str(config.SQLITE_DB):
            config.SQLITE_DB.unlink()
    con = sqlite3.connect(db_path)
    con.executescript(SCHEMA)
    patient_table(df).to_sql("patient", con, if_exists="append", index=False)
    df[HOUR_COLS].to_sql("hour", con, if_exists="append", index=False, chunksize=200_000)
    pd.DataFrame([(k, *v) for k, v in VARIABLES.items()],
                 columns=["variable", "kind", "unit_documented", "unit_assumed"]
                 ).to_sql("variable", con, if_exists="append", index=False)
    observation_table(df).to_sql("observation", con, if_exists="append", index=False,
                                 chunksize=500_000)
    con.execute("CREATE INDEX idx_hour_patient ON hour(patient_key)")
    con.commit()
    return con


def reconstruct_wide(con, patient_key) -> pd.DataFrame:
    """Rebuild one patient's wide rows from the relational tables (used by join tests)."""
    q = """SELECT h.row_id, h.icu_hour, h.sepsis_label, o.variable, o.value
           FROM hour h LEFT JOIN observation o ON o.row_id = h.row_id
           WHERE h.patient_key = ? ORDER BY h.icu_hour"""
    long = pd.read_sql(q, con, params=(patient_key,))
    hours = long[["row_id", "icu_hour", "sepsis_label"]].drop_duplicates().set_index("row_id")
    vals = long.dropna(subset=["variable"]).pivot(index="row_id", columns="variable", values="value")
    wide = hours.join(vals).reset_index()
    return wide.reindex(columns=["row_id", "icu_hour", "sepsis_label"] + list(VARIABLES))


def join_checks(con, df: pd.DataFrame, sample_keys=None) -> dict:
    one = lambda q: con.execute(q).fetchone()[0]
    checks = {
        "hour_rows_equal_clean_rows": one("SELECT COUNT(*) FROM hour") == len(df),
        "patient_rows_equal_unique_patients": one("SELECT COUNT(*) FROM patient") == df["patient_key"].nunique(),
        "no_orphan_hours": one("SELECT COUNT(*) FROM hour h LEFT JOIN patient p USING (patient_key) "
                               "WHERE p.patient_key IS NULL") == 0,
        "no_orphan_observations": one("SELECT COUNT(*) FROM observation o LEFT JOIN hour h "
                                      "ON h.row_id = o.row_id WHERE h.row_id IS NULL") == 0,
        "observation_rows_equal_nonmissing_cells": one("SELECT COUNT(*) FROM observation")
            == int(df[list(VARIABLES)].notna().sum().sum()),
        "sepsis_ever_matches_max_label": one(
            "SELECT COUNT(*) FROM patient p JOIN (SELECT patient_key, MAX(sepsis_label) m FROM hour "
            "GROUP BY patient_key) x USING (patient_key) WHERE p.sepsis_ever != x.m") == 0,
        "hours_per_patient_match": one(
            "SELECT COUNT(*) FROM patient p JOIN (SELECT patient_key, COUNT(*) n FROM hour "
            "GROUP BY patient_key) x USING (patient_key) WHERE p.n_hours != x.n") == 0,
    }
    if sample_keys is None:
        sample_keys = df["patient_key"].drop_duplicates().sample(5, random_state=config.SEED).tolist()
    ok = True
    for key in sample_keys:
        rebuilt = reconstruct_wide(con, key).set_index("row_id").sort_index()
        orig = df[df["patient_key"] == key].set_index("row_id").sort_index()
        cols = list(VARIABLES)
        ok &= bool(np.allclose(rebuilt[cols].to_numpy(float), orig[cols].to_numpy(float), equal_nan=True))
        ok &= bool((rebuilt["sepsis_label"].to_numpy() == orig[config.OUTCOME].to_numpy()).all())
    checks[f"wide_rebuild_matches_clean_for_{len(sample_keys)}_patients"] = ok
    return checks


def run_example_queries(con) -> str:
    parts = ["# SQLite example queries\n", "Generated by `src/build_sqlite.py`.\n"]
    for title, sql in EXAMPLE_QUERIES.items():
        res = pd.read_sql(sql, con)
        parts += [f"\n## {title}\n", "```sql", sql.strip(), "```\n", "```", res.to_string(index=False), "```", ""]
    return "\n".join(parts)


def main():
    df = pd.read_csv(config.CLEAN_CSV)
    con = build(df)
    checks = join_checks(con, df)
    config.RESULTS_DIR.mkdir(exist_ok=True)
    (config.RESULTS_DIR / "sqlite_join_checks.json").write_text(json.dumps(checks, indent=2))
    for k, v in checks.items():
        print(f"{'PASS' if v else 'FAIL'}  {k}")
    if not all(checks.values()):
        raise RuntimeError("SQLite join checks failed; see results/sqlite_join_checks.json")
    (config.RESULTS_DIR / "sqlite_example_queries.md").write_text(run_example_queries(con))
    print("Saved", config.SQLITE_DB, "and results/sqlite_example_queries.md")
    con.close()


if __name__ == "__main__":
    main()
