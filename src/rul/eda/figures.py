"""Veri kartı grafiklerini üretir: `make figures` (= `python -m rul.eda.figures`).

Grafikler yalnızca eğitim verisinden ve `configs/preprocessing.toml`'daki kararlarla çizilir.
Karar henüz yoksa ilgili grafik başlığında uyarıyla yine üretilir.
"""

import io
from collections.abc import Callable
from pathlib import Path

import pandas as pd
from matplotlib.figure import Figure
from PIL import Image

from rul.data.cmapss import DEFAULT_DATA_DIR, SENSOR_COLUMNS, SETTING_COLUMNS, SUBSETS, load_train
from rul.data.config import PreprocessingConfig, load_preprocessing_config
from rul.eda import plots
from rul.eda.stats import (
    add_cycles_to_failure,
    engine_lifetimes,
    fit_operating_conditions,
    kmeans_inertia,
    normalize_by_condition,
    sensor_summary,
)

DEFAULT_OUT_DIR = Path("docs/figures")
MULTI_CONDITION = ("FD002", "FD004")
NORMALIZATION_SENSOR = "s_11"  # HPC çıkış statik basıncı: bilinen bozulma sinyali
DPI = 150

Builder = Callable[[Path, PreprocessingConfig], Figure]


def _kept_sensors(df: pd.DataFrame, subset: str, config: PreprocessingConfig) -> list[str]:
    """Kararlaştırılmış atılacak sensörler dışındakiler; karar yoksa sabit olmayanlar."""
    if subset in config.drop_sensors:
        return [s for s in SENSOR_COLUMNS if s not in config.drop_sensors[subset]]
    summary = sensor_summary(df, config.constant_std_threshold)
    return summary.index[~summary["is_constant"]].tolist()


def _sensor_variability(data_dir: Path, config: PreprocessingConfig) -> Figure:
    return plots.plot_sensor_variability(
        {s: sensor_summary(load_train(s, data_dir), config.constant_std_threshold) for s in SUBSETS}
    )


def _lifetimes(data_dir: Path, config: PreprocessingConfig) -> Figure:
    return plots.plot_lifetimes({s: engine_lifetimes(load_train(s, data_dir)) for s in SUBSETS})


def _trends(subset: str) -> Builder:
    def build(data_dir: Path, config: PreprocessingConfig) -> Figure:
        df = add_cycles_to_failure(load_train(subset, data_dir))
        return plots.plot_sensor_trends(df, _kept_sensors(df, subset, config), n_units=6)

    return build


def _conditions(subset: str) -> Builder:
    def build(data_dir: Path, config: PreprocessingConfig) -> Figure:
        df = load_train(subset, data_dir)
        k = config.n_conditions.get(subset)
        return plots.plot_operating_conditions(
            df, None if k is None else fit_operating_conditions(df, k)
        )

    return build


def _elbow(subset: str) -> Builder:
    def build(data_dir: Path, config: PreprocessingConfig) -> Figure:
        df = load_train(subset, data_dir)
        distinct = len(df[SETTING_COLUMNS].drop_duplicates())
        return plots.plot_kmeans_elbow(kmeans_inertia(df, range(1, min(9, distinct + 1))))

    return build


def _normalization(subset: str) -> Builder:
    def build(data_dir: Path, config: PreprocessingConfig) -> Figure:
        df = load_train(subset, data_dir)
        k = config.n_conditions.get(subset)
        if k is None:
            return plots.plot_normalization_effect(df, None, NORMALIZATION_SENSOR)
        normalized = normalize_by_condition(df, fit_operating_conditions(df, k), SENSOR_COLUMNS)
        return plots.plot_normalization_effect(df, normalized, NORMALIZATION_SENSOR)

    return build


def _rul_cap(subset: str) -> Builder:
    def build(data_dir: Path, config: PreprocessingConfig) -> Figure:
        df = add_cycles_to_failure(load_train(subset, data_dir))
        return plots.plot_rul_cap(df, _kept_sensors(df, subset, config), config.rul_cap)

    return build


FIGURES: dict[str, Builder] = {
    "01_sensor_variability": _sensor_variability,
    "02_lifetimes": _lifetimes,
    "03_sensor_trends_FD001": _trends("FD001"),
    "03_sensor_trends_FD003": _trends("FD003"),
    **{f"04_operating_conditions_{s}": _conditions(s) for s in MULTI_CONDITION},
    **{f"05_kmeans_elbow_{s}": _elbow(s) for s in MULTI_CONDITION},
    **{f"06_normalization_effect_{s}": _normalization(s) for s in MULTI_CONDITION},
    "07_rul_cap_FD001": _rul_cap("FD001"),
}


def _save_png(fig: Figure, path: Path) -> None:
    """PNG'yi 64 renkli palete indirip yazar: git'te küçük kalır (< 300 KB), görsel kayıp azdır."""
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=DPI, metadata={"Software": None})
    image = Image.open(buffer).convert("RGB").quantize(colors=64, method=Image.Quantize.MEDIANCUT)
    image.save(path, format="PNG", optimize=True)


def write_figures(data_dir: Path, out_dir: Path, config: PreprocessingConfig) -> list[Path]:
    """Tüm veri kartı grafiklerini `out_dir` altına PNG olarak yazar (deterministik)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for name, build in FIGURES.items():
        path = out_dir / f"{name}.png"
        _save_png(build(data_dir, config), path)
        written.append(path)
    return written


if __name__ == "__main__":
    for path in write_figures(DEFAULT_DATA_DIR, DEFAULT_OUT_DIR, load_preprocessing_config()):
        print(path)
