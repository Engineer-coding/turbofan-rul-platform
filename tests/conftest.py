from collections.abc import Iterator
from pathlib import Path

import pytest
from pyspark.sql import SparkSession

from rul.spark import get_spark

# Sentetik C-MAPSS: motor başına ömür (döngü sayısı). Gerçek dosyalarla aynı biçim:
# boşlukla ayrılmış 26 değer ve satır sonunda iki boşluk.
TRAIN_LIFETIMES = {1: 3, 2: 5, 3: 4}
TEST_LENGTHS = {1: 2, 2: 3}
TEST_RUL = {1: 10, 2: 20}
# Çok koşullu alt kümelerde iki iyi ayrık çalışma koşulu.
Setting = tuple[float, float, float]
CONDITIONS: dict[str, list[Setting]] = {
    "single": [(0.0, 0.0, 100.0)],
    "multi": [(0.0, 0.0, 100.0), (42.0, 0.84, 60.0)],
}


def _row(unit: int, cycle: int, setting: Setting) -> str:
    sensors = [518.67]  # s_1 her zaman sabit
    sensors += [641.0 + 0.1 * cycle + 0.01 * unit + setting[0] for _ in range(2, 22)]
    values = [str(unit), str(cycle), *(f"{v:.4f}" for v in setting), *(f"{v:.2f}" for v in sensors)]
    return " ".join(values) + "  \n"


def _write_units(path: Path, lengths: dict[int, int], conditions: list[Setting]) -> None:
    lines = []
    for unit, n_cycles in lengths.items():
        for cycle in range(1, n_cycles + 1):
            setting = conditions[(unit + cycle) % len(conditions)]
            lines.append(_row(unit, cycle, setting))
    path.write_text("".join(lines))


@pytest.fixture
def cmapss_dir(tmp_path: Path) -> Path:
    """Dört alt küme için küçük, gerçek biçimli C-MAPSS dosyaları içeren klasör."""
    out = tmp_path / "cmapss"
    out.mkdir()
    for subset, kind in (
        ("FD001", "single"),
        ("FD002", "multi"),
        ("FD003", "single"),
        ("FD004", "multi"),
    ):
        _write_units(out / f"train_{subset}.txt", TRAIN_LIFETIMES, CONDITIONS[kind])
        _write_units(out / f"test_{subset}.txt", TEST_LENGTHS, CONDITIONS[kind])
        (out / f"RUL_{subset}.txt").write_text("".join(f"{r} \n" for r in TEST_RUL.values()))
    return out


@pytest.fixture(scope="session")
def spark() -> Iterator[SparkSession]:
    """Tüm test oturumu boyunca paylaşılan tek SparkSession."""
    session = get_spark("rul-tests")
    yield session
    session.stop()
