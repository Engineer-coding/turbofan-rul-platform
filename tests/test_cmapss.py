from pathlib import Path

import pytest

from rul.data.cmapss import COLUMNS, SENSOR_COLUMNS, load_test, load_test_rul, load_train


def test_load_train_has_exact_columns(cmapss_dir: Path) -> None:
    df = load_train("FD001", cmapss_dir)
    assert list(df.columns) == COLUMNS
    assert len(df.columns) == 26
    assert len(df) == 3 + 5 + 4


def test_load_train_dtypes(cmapss_dir: Path) -> None:
    df = load_train("FD001", cmapss_dir)
    assert df["unit"].dtype == "int64"
    assert df["cycle"].dtype == "int64"
    assert all(df[c].dtype == "float64" for c in COLUMNS[2:])
    assert len(SENSOR_COLUMNS) == 21


def test_load_test_has_exact_columns(cmapss_dir: Path) -> None:
    df = load_test("FD002", cmapss_dir)
    assert list(df.columns) == COLUMNS
    assert len(df) == 2 + 3


def test_load_test_rul_units_start_at_one(cmapss_dir: Path) -> None:
    rul = load_test_rul("FD001", cmapss_dir)
    assert list(rul.columns) == ["unit", "rul"]
    assert rul["unit"].tolist() == [1, 2]
    assert rul["rul"].tolist() == [10, 20]


def test_unknown_subset_raises(cmapss_dir: Path) -> None:
    with pytest.raises(ValueError, match="FD009"):
        load_train("FD009", cmapss_dir)


def test_missing_file_mentions_make_data(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="make data"):
        load_train("FD001", tmp_path)


def test_wrong_column_count_raises(tmp_path: Path) -> None:
    (tmp_path / "train_FD001.txt").write_text("1 1 0.0 0.0\n")
    with pytest.raises(ValueError, match="26"):
        load_train("FD001", tmp_path)
