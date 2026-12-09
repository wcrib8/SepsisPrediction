"""Step 3: relational representation (SQLite). Pattern from Module 7.

Planned schema (keys in brackets):
  patient(patient_key [PK], patient_id, hospital, age, gender, icu_unit,
          hosp_admit_time, n_hours, sepsis_ever, first_label_hour)
  hour(row_id [PK], patient_key [FK->patient], icu_hour, sepsis_label)
  observation(row_id [FK->hour], variable, value, kind)   -- long, non-missing only
  variable(variable [PK], kind, unit)                      -- from the data dictionary
Join tests live in tests/test_join.py.
TODO: implement build(df, db_path) and 3-4 example queries
(e.g. lab-draw frequency per patient, sepsis rate by icu_unit).
"""
import sqlite3

import pandas as pd

from src import config


def build(df: pd.DataFrame, db_path=config.SQLITE_DB):
    raise NotImplementedError("TODO: write patient, hour, observation, variable tables")


def main():
    build(pd.read_csv(config.CLEAN_CSV))


if __name__ == "__main__":
    main()
