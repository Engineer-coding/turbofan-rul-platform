from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import pandas as pd  # noqa: E402
import pytest  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402

from rul.data.cmapss import SENSOR_COLUMNS, load_train  # noqa: E402
from rul.data.config import PreprocessingConfig  # noqa: E402
from rul.eda import plots  # noqa: E402
from rul.eda.figures import FIGURES, write_figures  # noqa: E402
from rul.eda.stats import (  # noqa: E402
    add_cycles_to_failure,
    engine_lifetimes,
    fit_operating_conditions,
    kmeans_inertia,
    normalize_by_condition,
    sensor_summary,
)

EMPTY = PreprocessingConfig(constant_std_threshold=1e-4)


@pytest.fixture
def train(cmapss_dir: Path) -> pd.DataFrame:
    return add_cycles_to_failure(load_train("FD002", cmapss_dir))


def _ok(fig: Figure) -> None:
    assert isinstance(fig, Figure)
    assert fig.axes


def test_plot_sensor_variability(train: pd.DataFrame) -> None:
    _ok(plots.plot_sensor_variability({"FD002": sensor_summary(train, 1e-4)}))


def test_plot_lifetimes(train: pd.DataFrame) -> None:
    _ok(plots.plot_lifetimes({"FD002": engine_lifetimes(train)}))


def test_plot_sensor_trends(train: pd.DataFrame) -> None:
    _ok(plots.plot_sensor_trends(train, ["s_2", "s_3"], n_units=2))


@pytest.mark.parametrize("with_labels", [True, False])
def test_plot_operating_conditions(train: pd.DataFrame, with_labels: bool) -> None:
    labels = fit_operating_conditions(train, k=2) if with_labels else None
    _ok(plots.plot_operating_conditions(train, labels))


def test_plot_kmeans_elbow(train: pd.DataFrame) -> None:
    _ok(plots.plot_kmeans_elbow(kmeans_inertia(train, range(1, 3))))


def test_plot_normalization_effect(train: pd.DataFrame) -> None:
    normalized = normalize_by_condition(train, fit_operating_conditions(train, k=2), SENSOR_COLUMNS)
    _ok(plots.plot_normalization_effect(train, normalized, "s_2"))


def test_plot_normalization_effect_without_decision(train: pd.DataFrame) -> None:
    fig = plots.plot_normalization_effect(train, None, "s_2")
    texts = [t.get_text() for ax in fig.axes for t in ax.texts]
    assert any("kararlaştırılınca" in t for t in texts)


@pytest.mark.parametrize("cap", [None, 3])
def test_plot_rul_cap(train: pd.DataFrame, cap: int | None) -> None:
    _ok(plots.plot_rul_cap(train, ["s_2", "s_3"], cap))


def test_write_figures_creates_pngs(cmapss_dir: Path, tmp_path: Path) -> None:
    out = tmp_path / "figures"
    written = write_figures(cmapss_dir, out, EMPTY)
    assert sorted(p.name for p in written) == sorted(f"{name}.png" for name in FIGURES)
    assert all(p.stat().st_size > 0 for p in written)


def test_write_figures_with_decisions(cmapss_dir: Path, tmp_path: Path) -> None:
    config = PreprocessingConfig(
        constant_std_threshold=1e-4,
        drop_sensors={"FD001": ["s_1"]},
        n_conditions={"FD002": 2, "FD004": 2},
        rul_cap=3,
    )
    assert len(write_figures(cmapss_dir, tmp_path / "f", config)) == len(FIGURES)


def test_write_figures_is_deterministic(cmapss_dir: Path, tmp_path: Path) -> None:
    first = write_figures(cmapss_dir, tmp_path / "a", EMPTY)
    second = write_figures(cmapss_dir, tmp_path / "b", EMPTY)
    for a, b in zip(first, second, strict=True):
        assert a.read_bytes() == b.read_bytes(), a.name
