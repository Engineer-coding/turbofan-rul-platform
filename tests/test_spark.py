import pytest
from pyspark.sql import SparkSession

import rul.spark


def test_remote_mode_reuses_active_session_without_pip_delta(
    spark: SparkSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Databricks'te oturum hazırdır; Maven/pip Delta ayarları uygulanmamalı."""

    def _fail(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("local=False iken configure_spark_with_delta_pip çağrılmamalı")

    monkeypatch.setattr(rul.spark, "configure_spark_with_delta_pip", _fail)
    assert rul.spark.get_spark(local=False) is spark
