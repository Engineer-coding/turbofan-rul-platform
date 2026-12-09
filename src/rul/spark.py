"""Delta Lake destekli SparkSession oluşturma."""

from delta import configure_spark_with_delta_pip
from pyspark.sql import SparkSession

DELTA_EXTENSION = "io.delta.sql.DeltaSparkSessionExtension"
DELTA_CATALOG = "org.apache.spark.sql.delta.catalog.DeltaCatalog"


def get_spark(app_name: str = "rul", *, local: bool = True) -> SparkSession:
    """Delta eklentisi açık bir SparkSession döndürür.

    local=True: bu makinede tüm çekirdeklerle çalışır (geliştirme ve testler).
    local=False: master ayarlanmaz; Databricks gibi hazır bir küme ortamı için.
    """
    builder = (
        SparkSession.builder.appName(app_name)
        .config("spark.sql.extensions", DELTA_EXTENSION)
        .config("spark.sql.catalog.spark_catalog", DELTA_CATALOG)
    )
    if local:
        builder = (
            builder.master("local[*]")
            .config("spark.sql.shuffle.partitions", "4")
            .config("spark.ui.enabled", "false")
            # Delta günlüğü varsayılan 50 bölümle okunur; tek makinede küçük veride bu gereksiz yük.
            .config("spark.databricks.delta.snapshotPartitions", "2")
        )
    return configure_spark_with_delta_pip(builder).getOrCreate()
