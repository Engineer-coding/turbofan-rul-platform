from pathlib import Path

from pyspark.sql import SparkSession


def test_spark_is_version_4(spark: SparkSession) -> None:
    assert spark.version.startswith("4.")


def test_delta_write_read_roundtrip(spark: SparkSession, tmp_path: Path) -> None:
    path = str(tmp_path / "engines")
    df = spark.createDataFrame([(1, 1, 641.82), (1, 2, 642.15)], "unit INT, cycle INT, s2 DOUBLE")
    df.write.format("delta").mode("overwrite").save(path)

    back = spark.read.format("delta").load(path)
    assert back.count() == 2
    assert sorted(r.cycle for r in back.collect()) == [1, 2]
    assert (tmp_path / "engines" / "_delta_log").is_dir()


def test_delta_time_travel(spark: SparkSession, tmp_path: Path) -> None:
    path = str(tmp_path / "t")
    spark.range(3).write.format("delta").save(path)
    spark.range(5).write.format("delta").mode("overwrite").save(path)
    assert spark.read.format("delta").option("versionAsOf", 0).load(path).count() == 3
    assert spark.read.format("delta").load(path).count() == 5
