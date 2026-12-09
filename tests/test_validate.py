"""Controlled failure: the pipeline must stop on missing or changed inputs."""
import pytest

from src.validate import RawDataError, check_file, check_frame


def test_missing_file_fails(tmp_path):
    with pytest.raises(RawDataError, match="not found"):
        check_file(tmp_path / "nope.parquet")


def test_changed_file_fails(tmp_path):
    f = tmp_path / "sepsis_2019.parquet"
    f.write_bytes(b"tampered")
    with pytest.raises(RawDataError, match="Checksum mismatch"):
        check_file(f)


def test_missing_column_fails(raw_toy):
    with pytest.raises(RawDataError, match="missing columns"):
        check_frame(raw_toy.drop(columns=["HR"]), expected_rows=None, expected_patients=None)


def test_good_frame_passes(raw_toy):
    assert check_frame(raw_toy, expected_rows=len(raw_toy), expected_patients=6)
