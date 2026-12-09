"""EDA grafikleri. Her fonksiyon `matplotlib.figure.Figure` döndürür ve dosyaya yazmaz.

Stil: sabit sıralı kategorik palet (dataviz varsayılanı, renk körlüğü denetiminden geçti),
ince işaretler, silik ızgara, metinler gri tonlarda. Alt kümeler ayrı panellerde (küçük
çoklular) gösterilir; kimlik yalnızca renge bırakılmaz (panel başlıkları ve göstergeler).
"""

from collections.abc import Callable, Iterator
from functools import wraps
from typing import Any

import matplotlib as mpl
import numpy as np
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from rul.eda.stats import degradation_from_baseline

SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
INK = "#191919"
INK_2 = "#666666"
MUTED = "#c4c4c4"
GRID = "#e6e6e6"

# Any: matplotlib rc_context anahtarları Literal tipli; sözlük bu yüzden Any olarak bildirilir.
_RC: Any = {
    "font.size": 9,
    "axes.titlesize": 10,
    "axes.labelcolor": INK_2,
    "axes.edgecolor": MUTED,
    "axes.titlecolor": INK,
    "xtick.color": INK_2,
    "ytick.color": INK_2,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": GRID,
    "grid.linewidth": 0.6,
    "legend.frameon": False,
    "legend.labelcolor": INK_2,
}


def _figure(n_panels: int, ncols: int, panel_size: tuple[float, float] = (4.0, 3.0)) -> Figure:
    nrows = int(np.ceil(n_panels / ncols))
    fig = Figure(figsize=(panel_size[0] * ncols, panel_size[1] * nrows), layout="constrained")
    axes = fig.subplots(nrows, ncols, squeeze=False)
    for ax in axes.flat[n_panels:]:
        ax.set_visible(False)
    return fig


def _panels(fig: Figure) -> Iterator[Axes]:
    return (ax for ax in fig.axes if ax.get_visible())


def _styled[**P](plot: Callable[P, Figure]) -> Callable[P, Figure]:
    """Grafiği ortak stil (rcParams) içinde çizer; ızgarayı verinin arkasına alır."""

    @wraps(plot)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> Figure:
        with mpl.rc_context(_RC):
            fig = plot(*args, **kwargs)
        for ax in fig.axes:
            ax.set_axisbelow(True)
        return fig

    return wrapper


def _suptitle(fig: Figure, title: str) -> None:
    fig.suptitle(title, color=INK, fontsize=11, x=0.01, ha="left")


@_styled
def plot_sensor_variability(summaries: dict[str, pd.DataFrame]) -> Figure:
    """Alt küme başına sensör standart sapması (log ölçek); sabit sensörler gri ve işaretli."""
    fig = _figure(len(summaries), ncols=2, panel_size=(5.0, 2.8))
    for ax, (subset, summary) in zip(_panels(fig), summaries.items(), strict=False):
        colors = [MUTED if c else SERIES[0] for c in summary["is_constant"]]
        std = summary["std"].clip(lower=1e-8)  # log ölçekte sıfır gösterilemez
        ax.bar(summary.index, std, color=colors, width=0.7)
        ax.set_yscale("log")
        ax.set_title(subset, loc="left")
        ax.set_ylabel("standart sapma (log)")
        ax.tick_params(axis="x", rotation=90)
        for i, constant in enumerate(summary["is_constant"]):
            if constant:
                ax.annotate(
                    "sabit",
                    (i, std.iloc[i]),
                    ha="center",
                    va="bottom",
                    fontsize=7,
                    color=INK_2,
                    rotation=90,
                )
    _suptitle(fig, "Sensör değişkenliği (eğitim verisi) — gri: eşiğin altında, sabit")
    return fig


@_styled
def plot_lifetimes(lifetimes: dict[str, pd.Series]) -> Figure:
    """Alt küme başına motor ömrü (arızaya kadar döngü) histogramı."""
    fig = _figure(len(lifetimes), ncols=2)
    for ax, (subset, life) in zip(_panels(fig), lifetimes.items(), strict=False):
        ax.hist(life, bins=20, color=SERIES[0], edgecolor="white", linewidth=1.0)
        ax.axvline(float(life.median()), color=INK, linewidth=1.0, linestyle="--")
        ax.annotate(
            f"medyan {life.median():.0f}",
            (float(life.median()), 1),
            xytext=(4, 4),
            textcoords="offset points",
            xycoords=("data", "axes fraction"),
            va="top",
            fontsize=8,
            color=INK,
        )
        ax.set_title(f"{subset} (n={len(life)} motor)", loc="left")
        ax.set_xlabel("ömür (döngü)")
        ax.set_ylabel("motor sayısı")
    _suptitle(fig, "Motor ömrü dağılımı (eğitim verisi)")
    return fig


def _sample_units(df: pd.DataFrame, n_units: int, seed: int) -> list[int]:
    units = np.sort(df["unit"].unique())
    rng = np.random.default_rng(seed)
    return sorted(rng.choice(units, size=min(n_units, len(units)), replace=False).tolist())


@_styled
def plot_sensor_trends(
    df: pd.DataFrame, sensors: list[str], n_units: int = 10, seed: int = 0
) -> Figure:
    """Sensör ~ arızaya kalan döngü: örnek motorlar (gri) ve tüm motorların ortalaması (mavi).

    `df` içinde `cycles_to_failure` sütunu olmalı. x ekseni ters: sağ uç arıza anı (0).
    """
    fig = _figure(len(sensors), ncols=4, panel_size=(2.9, 2.1))
    sample = _sample_units(df, n_units, seed)
    # Ortalama yalnızca motorların en az %20'sinin bulunduğu noktalarda: uzun kuyruktaki
    # birkaç motorun gürültüsü eğilimi bozmasın.
    grouped = df.groupby("cycles_to_failure")
    enough = grouped["unit"].nunique() >= max(1, int(0.2 * df["unit"].nunique()))
    mean = grouped[sensors].mean()[enough]
    for ax, sensor in zip(_panels(fig), sensors, strict=False):
        for unit in sample:
            part = df[df["unit"] == unit]
            ax.plot(part["cycles_to_failure"], part[sensor], color=MUTED, linewidth=0.6)
        ax.plot(mean.index, mean[sensor], color=SERIES[0], linewidth=2.0, label="ortalama")
        ax.invert_xaxis()
        ax.set_title(sensor, loc="left")
        ax.set_xlabel("arızaya kalan döngü")
        ax.ticklabel_format(axis="y", useOffset=False)
    first = next(_panels(fig), None)
    if first is not None:
        first.legend(loc="best", fontsize=7)
    _suptitle(fig, f"Bozulma eğilimleri — gri: {len(sample)} örnek motor, mavi: ortalama")
    return fig


@_styled
def plot_operating_conditions(df: pd.DataFrame, labels: pd.Series | None) -> Figure:
    """Operasyon ayarları saçılım grafiği; etiket varsa çalışma koşuluna göre renkli."""
    fig = _figure(2, ncols=2)
    pairs = [("setting_1", "setting_2"), ("setting_1", "setting_3")]
    for ax, (x, y) in zip(_panels(fig), pairs, strict=True):
        if labels is None:
            ax.scatter(df[x], df[y], s=8, color=MUTED, linewidths=0)
        else:
            for i, condition in enumerate(sorted(labels.unique())):
                mask = labels == condition
                ax.scatter(
                    df.loc[mask, x],
                    df.loc[mask, y],
                    s=10,
                    linewidths=0.4,
                    edgecolors="white",
                    color=SERIES[i % len(SERIES)],
                    label=f"koşul {condition}",
                )
        ax.set_xlabel(x)
        ax.set_ylabel(y)
    if labels is None:
        _suptitle(fig, "Operasyon ayarları — UYARI: küme sayısı (k) henüz kararlaştırılmadı")
    else:
        fig.axes[1].legend(loc="center left", bbox_to_anchor=(1.0, 0.5), fontsize=7)
        _suptitle(fig, f"Operasyon ayarları — {labels.nunique()} çalışma koşulu (KMeans)")
    return fig


@_styled
def plot_kmeans_elbow(inertia: pd.Series) -> Figure:
    """k'ya göre KMeans ataleti (dirsek grafiği)."""
    fig = _figure(1, ncols=1, panel_size=(5.0, 3.0))
    ax = fig.axes[0]
    ax.plot(
        inertia.index,
        inertia.to_numpy(),
        color=SERIES[0],
        linewidth=2.0,
        marker="o",
        markersize=6,
        markeredgecolor="white",
    )
    ax.set_xticks(list(inertia.index))
    ax.set_xlabel("küme sayısı (k)")
    ax.set_ylabel("atalet (küme içi kareler toplamı)")
    _suptitle(fig, "Çalışma koşulu sayısı için dirsek grafiği")
    return fig


@_styled
def plot_normalization_effect(
    raw: pd.DataFrame, normalized: pd.DataFrame | None, sensor: str
) -> Figure:
    """Tek bir motorda sensörün ham ve koşula göre normalize edilmiş zaman serisi.

    `normalized` None ise (küme sayısı henüz seçilmemiş) sağ panel açıklama gösterir.
    """
    fig = _figure(2, ncols=2)
    unit = int(raw["unit"].min())
    left, right = list(_panels(fig))
    part = raw[raw["unit"] == unit]
    left.plot(part["cycle"], part[sensor], color=SERIES[0], linewidth=1.0)
    left.set_title("Ham", loc="left")
    left.set_ylabel(sensor)
    right.set_title("Koşula göre normalize", loc="left")
    if normalized is None:
        right.text(
            0.5,
            0.5,
            "Küme sayısı (k) kararlaştırılınca çizilecek",
            ha="center",
            va="center",
            transform=right.transAxes,
            color=INK_2,
        )
        right.set_xticks([])
        right.set_yticks([])
    else:
        part = normalized[normalized["unit"] == unit]
        right.plot(part["cycle"], part[sensor], color=SERIES[0], linewidth=1.0)
        right.set_ylabel(f"{sensor} (koşul içi z-skor)")
    for ax in (left, right):
        ax.set_xlabel("döngü")
    _suptitle(fig, f"Koşula göre normalizasyonun etkisi — motor {unit}, {sensor}")
    return fig


@_styled
def plot_rul_cap(df: pd.DataFrame, sensors: list[str], cap: int | None) -> Figure:
    """Sağlıklı başlangıca göre bozulma (`degradation_from_baseline`) ve RUL üst sınırı.

    `df` içinde `cycles_to_failure` olmalı. Ortalama yalnızca motorların en az %20'sinin
    bulunduğu noktalarda çizilir. Gri: sensörler, mavi: sensörlerin ortalaması.
    """
    fig = _figure(1, ncols=1, panel_size=(7.0, 3.5))
    ax = fig.axes[0]
    deviation = degradation_from_baseline(df, sensors)
    grouped = deviation.groupby(df["cycles_to_failure"])
    enough = df.groupby("cycles_to_failure")["unit"].nunique() >= max(
        1, int(0.2 * df["unit"].nunique())
    )
    trend = grouped.mean()[enough]
    for sensor in sensors:
        ax.plot(trend.index, trend[sensor], color=MUTED, linewidth=0.6)
    ax.plot(
        trend.index,
        trend.mean(axis=1),
        color=SERIES[0],
        linewidth=2.0,
        label="sensörlerin ortalaması",
    )
    ax.axhline(0.0, color=INK_2, linewidth=0.8)
    ax.invert_xaxis()
    ax.set_xlabel("arızaya kalan döngü")
    ax.set_ylabel("sağlıklı başlangıca göre sapma (std)")
    if cap is None:
        _suptitle(fig, "Bozulmanın başladığı bölge — UYARI: RUL üst sınırı henüz kararlaştırılmadı")
    else:
        ax.axvline(cap, color=INK, linewidth=1.0, linestyle="--")
        ax.annotate(
            f"üst sınır = {cap}",
            (cap, 1),
            xytext=(4, -4),
            textcoords="offset points",
            xycoords=("data", "axes fraction"),
            va="top",
            fontsize=8,
            color=INK,
        )
        _suptitle(fig, f"Bozulmanın başladığı bölge ve RUL üst sınırı ({cap})")
    ax.legend(loc="upper left", fontsize=7)
    return fig
