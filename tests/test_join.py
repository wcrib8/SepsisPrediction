"""Join tests for the relational representation (fill in once build_sqlite is done).

Planned checks:
- every hour row joins to exactly one patient (no orphans);
- number of hour rows == number of clean-table rows;
- pivoting observation back to wide reproduces the clean table for a sample patient;
- patient.sepsis_ever == max(hour.sepsis_label) per patient.
"""
import pytest


@pytest.mark.skip(reason="TODO: implement src/build_sqlite.build first")
def test_every_hour_has_a_patient():
    pass
