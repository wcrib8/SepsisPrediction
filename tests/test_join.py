"""Join tests for the relational representation (toy data; the same checks run on
the real data inside src/build_sqlite.main and are saved to results/)."""
import sqlite3

import pytest

from src.build_sqlite import build, join_checks
from src.cleaning import clean


@pytest.fixture
def db(raw_toy):
    df = clean(raw_toy, verbose=False)
    con = build(df, db_path=":memory:")
    yield con, df
    con.close()


def test_all_join_checks_pass(db):
    con, df = db
    checks = join_checks(con, df, sample_keys=df["patient_key"].unique()[:3].tolist())
    assert all(checks.values()), checks


def test_orphan_hour_is_rejected(db):
    """Controlled failure: the foreign key blocks an hour with no patient."""
    con, _ = db
    con.execute("PRAGMA foreign_keys = ON")
    with pytest.raises(sqlite3.IntegrityError):
        con.execute("INSERT INTO hour VALUES ('ghost_A_h1', 'ghost_A', 1, 0)")


def test_duplicate_patient_hour_is_rejected(db):
    con, df = db
    r = df.iloc[0]
    with pytest.raises(sqlite3.IntegrityError):
        con.execute("INSERT INTO hour VALUES (?, ?, ?, 0)",
                    ("dup_row", r["patient_key"], int(r["icu_hour"])))


def test_join_check_detects_a_dropped_observation(db):
    con, df = db
    con.execute("DELETE FROM observation WHERE (row_id, variable) IN "
                "(SELECT row_id, variable FROM observation LIMIT 1)")
    checks = join_checks(con, df, sample_keys=[])
    assert checks["observation_rows_equal_nonmissing_cells"] is False
