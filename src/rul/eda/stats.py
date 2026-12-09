"""EDA istatistikleri: saf pandas fonksiyonları, girdiyi değiştirmez.

Not: Buradaki kalan döngü ve normalizasyon yalnızca keşif amaçlıdır. Üretimdeki RUL etiketi ve
koşula göre normalizasyon Aşama 2'de veri hattı içinde ayrıca yazılır.
"""

import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from rul.data.cmapss import SENSOR_COLUMNS, SETTING_COLUMNS


def sensor_summary(
    df: pd.DataFrame, std_threshold: float, sensors: list[str] = SENSOR_COLUMNS
) -> pd.DataFrame:
    """Sensör başına standart sapma, benzersiz değer sayısı ve "sabit" bayrağı."""
    summary = pd.DataFrame(
        {"std": df[sensors].std(ddof=0), "n_unique": df[sensors].nunique()}, index=sensors
    )
    summary["is_constant"] = summary["std"] < std_threshold
    return summary


def engine_lifetimes(df: pd.DataFrame) -> pd.Series:
    """Motor başına toplam ömür (son döngü numarası)."""
    return df.groupby("unit")["cycle"].max()


def add_cycles_to_failure(df: pd.DataFrame) -> pd.DataFrame:
    """Kopya döndürür: `cycles_to_failure = motorun son döngüsü - döngü` (kırpılmamış)."""
    out = df.copy()
    out["cycles_to_failure"] = out.groupby("unit")["cycle"].transform("max") - out["cycle"]
    return out


def degradation_from_baseline(
    df: pd.DataFrame, sensors: list[str], n_baseline: int = 20
) -> pd.DataFrame:
    """Her motorun ilk `n_baseline` döngüsünün (sağlıklı kabul edilen) ortalamasından sapma.

    Sapma sensörün genel standart sapmasıyla ölçeklenir ve işareti, arıza anında ortalama
    sapma pozitif olacak şekilde çevrilir; böylece artan ve azalan sensörler aynı yönde okunur.
    `df` içinde `cycles_to_failure` sütunu olmalı.
    """
    baseline = df.groupby("unit").head(n_baseline).groupby("unit")[sensors].mean()
    scale = df[sensors].std(ddof=0).replace(0.0, float("nan"))
    deviation = (df[sensors] - baseline.loc[df["unit"]].to_numpy()) / scale
    at_failure = deviation[df["cycles_to_failure"] == 0].mean()
    sign = at_failure.apply(lambda v: -1.0 if v < 0 else 1.0)
    return (deviation * sign).fillna(0.0)


def _scaled_settings(df: pd.DataFrame) -> pd.DataFrame:
    # Ayarların ölçekleri çok farklı (irtifa ~40, Mach ~0.8, TRA ~100); kümeleme öncesi ölçekle.
    scaled = StandardScaler().fit_transform(df[SETTING_COLUMNS])
    return pd.DataFrame(scaled, index=df.index, columns=SETTING_COLUMNS)


def fit_operating_conditions(df: pd.DataFrame, k: int, seed: int = 0) -> pd.Series:
    """Operasyon ayarlarını KMeans ile k çalışma koşuluna ayırır; satır başına etiket."""
    model = KMeans(n_clusters=k, n_init=10, random_state=seed)
    labels = model.fit_predict(_scaled_settings(df))
    return pd.Series(labels, index=df.index, name="condition")


def kmeans_inertia(df: pd.DataFrame, ks: range, seed: int = 0) -> pd.Series:
    """Her k için KMeans ataleti (dirsek grafiği için)."""
    x = _scaled_settings(df)
    values = {k: KMeans(n_clusters=k, n_init=10, random_state=seed).fit(x).inertia_ for k in ks}
    return pd.Series(values, name="inertia").rename_axis("k")


def normalize_by_condition(
    df: pd.DataFrame, conditions: pd.Series, columns: list[str]
) -> pd.DataFrame:
    """Her çalışma koşulu içinde z-skor; koşul içinde sabit olan sütun 0 olur (NaN değil)."""
    out = df.copy()
    grouped = df[columns].groupby(conditions)
    mean = grouped.transform("mean")
    std = grouped.transform("std", ddof=0)
    out[columns] = ((df[columns] - mean) / std.where(std > 0)).fillna(0.0)
    return out
