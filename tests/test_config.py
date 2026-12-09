from pathlib import Path

import pytest

from rul.data.config import DEFAULT_CONFIG_PATH, load_preprocessing_config

EMPTY = """
[constant_sensors]
std_threshold = 1e-4
[drop_sensors]
[operating_conditions]
[rul]
"""

FULL = """
[constant_sensors]
std_threshold = 0.001
[drop_sensors]
FD001 = ["s_1", "s_5"]
FD002 = []
[operating_conditions]
FD002 = 6
FD004 = 6
[rul]
cap = 125
"""


def _write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "preprocessing.toml"
    path.write_text(text)
    return path


def test_loads_empty_decisions(tmp_path: Path) -> None:
    cfg = load_preprocessing_config(_write(tmp_path, EMPTY))
    assert cfg.constant_std_threshold == 1e-4
    assert cfg.drop_sensors == {}
    assert cfg.n_conditions == {}
    assert cfg.rul_cap is None


def test_loads_full_decisions(tmp_path: Path) -> None:
    cfg = load_preprocessing_config(_write(tmp_path, FULL))
    assert cfg.constant_std_threshold == 0.001
    assert cfg.drop_sensors == {"FD001": ["s_1", "s_5"], "FD002": []}
    assert cfg.n_conditions == {"FD002": 6, "FD004": 6}
    assert cfg.rul_cap == 125


def test_unknown_sensor_raises(tmp_path: Path) -> None:
    text = FULL.replace('"s_5"', '"s_99"')
    with pytest.raises(ValueError, match="s_99"):
        load_preprocessing_config(_write(tmp_path, text))


def test_unknown_subset_raises(tmp_path: Path) -> None:
    text = FULL.replace("FD004 = 6", "FD009 = 6")
    with pytest.raises(ValueError, match="FD009"):
        load_preprocessing_config(_write(tmp_path, text))


@pytest.mark.parametrize("cap", ["0", "-5"])
def test_non_positive_cap_raises(tmp_path: Path, cap: str) -> None:
    with pytest.raises(ValueError, match="cap"):
        load_preprocessing_config(_write(tmp_path, FULL.replace("cap = 125", f"cap = {cap}")))


def test_non_positive_k_raises(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="FD002"):
        load_preprocessing_config(_write(tmp_path, FULL.replace("FD002 = 6", "FD002 = 0")))


def test_repo_config_is_valid() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    load_preprocessing_config(repo_root / DEFAULT_CONFIG_PATH)
