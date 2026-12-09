import numpy as np
import pandas as pd
import pytest

from rul.data.cmapss import SETTING_COLUMNS
from rul.eda.stats import (
    add_cycles_to_failure,
    degradation_from_baseline,
    engine_lifetimes,
    fit_operating_conditions,
    kmeans_inertia,
    normalize_by_condition,
    sensor_summary,
)


def _engines() -> pd.DataFrame:
    # unit 1: 3 döngü, unit 2: 5 döngü
    rows = [(1, c) for c in range(1, 4)] + [(2, c) for c in range(1, 6)]
    df = pd.DataFrame(rows, columns=["unit", "cycle"])
    df["s_1"] = 5.0
    df["s_2"] = np.arange(len(df), dtype=float)
    return df


def _two_conditions(n_per: int = 20) -> pd.DataFrame:
    rng = np.random.default_rng(0)
    a = rng.normal([0.0, 0.0, 100.0], 0.001, size=(n_per, 3))
    b = rng.normal([42.0, 0.84, 60.0], 0.001, size=(n_per, 3))
    return pd.DataFrame(np.vstack([a, b]), columns=SETTING_COLUMNS)


def test_constant_sensor_flagged() -> None:
    summary = sensor_summary(_engines(), std_threshold=1e-4, sensors=["s_1", "s_2"])
    assert list(summary.columns) == ["std", "n_unique", "is_constant"]
    assert bool(summary.loc["s_1", "is_constant"]) is True
    assert bool(summary.loc["s_2", "is_constant"]) is False
    assert summary.loc["s_1", "n_unique"] == 1


def test_engine_lifetimes() -> None:
    lifetimes = engine_lifetimes(_engines())
    assert lifetimes.to_dict() == {1: 3, 2: 5}


def test_cycles_to_failure_last_row_is_zero() -> None:
    df = add_cycles_to_failure(_engines())
    first = df.groupby("unit")["cycles_to_failure"].first().to_dict()
    last = df.groupby("unit")["cycles_to_failure"].last().to_dict()
    assert last == {1: 0, 2: 0}
    assert first == {1: 2, 2: 4}
    assert "cycles_to_failure" not in _engines().columns  # girdi değişmez


def test_conditions_recover_clusters() -> None:
    labels = fit_operating_conditions(_two_conditions(), k=2)
    assert labels.nunique() == 2
    assert labels.iloc[:20].nunique() == 1
    assert labels.iloc[20:].nunique() == 1
    assert labels.iloc[0] != labels.iloc[-1]


def test_conditions_deterministic() -> None:
    df = _two_conditions()
    pd.testing.assert_series_equal(
        fit_operating_conditions(df, k=2), fit_operating_conditions(df, k=2)
    )


def test_kmeans_inertia_drops_at_true_k() -> None:
    inertia = kmeans_inertia(_two_conditions(), ks=range(1, 4))
    assert list(inertia.index) == [1, 2, 3]
    assert inertia.loc[2] < 0.01 * inertia.loc[1]


def test_normalize_zero_std_group_gives_zero() -> None:
    df = pd.DataFrame({"s": [7.0, 7.0, 1.0, 3.0]})
    conditions = pd.Series([0, 0, 1, 1])
    out = normalize_by_condition(df, conditions, ["s"])
    assert out["s"].iloc[:2].tolist() == [0.0, 0.0]
    assert not out["s"].isna().any()


def test_normalize_removes_condition_offset() -> None:
    signal = np.linspace(0.0, 1.0, 10)
    df = pd.DataFrame({"s": np.concatenate([signal, signal + 100.0])})
    conditions = pd.Series([0] * 10 + [1] * 10)
    out = normalize_by_condition(df, conditions, ["s"])
    means = out.groupby(conditions)["s"].mean()
    assert means.abs().max() == pytest.approx(0.0, abs=1e-9)
    np.testing.assert_allclose(out["s"].iloc[:10], out["s"].iloc[10:])


def test_degradation_from_baseline_is_zero_while_healthy_and_signed_upward() -> None:
    # İki motor: ilk 3 döngü sağlıklı (sabit), sonra s_up artar, s_down azalır.
    rows = []
    for unit in (1, 2):
        for cycle in range(1, 7):
            drift = max(0, cycle - 3)
            rows.append((unit, cycle, 10.0 + drift, 50.0 - 2 * drift))
    df = add_cycles_to_failure(pd.DataFrame(rows, columns=["unit", "cycle", "s_up", "s_down"]))
    dev = degradation_from_baseline(df, ["s_up", "s_down"], n_baseline=3)
    assert list(dev.columns) == ["s_up", "s_down"]
    healthy = df["cycle"] <= 3
    assert (dev[healthy] == 0.0).all().all()
    # İşaret, bozulma yönü pozitif olacak şekilde çevrilir: iki sensör de sona doğru artar.
    last = df["cycles_to_failure"] == 0
    assert (dev[last] > 0).all().all()
