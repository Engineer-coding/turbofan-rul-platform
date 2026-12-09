"""Delta Lake destekli SparkSession oluşturma."""

from delta import configure_spark_with_delta_pip
from pyspark.sql import SparkSession

DELTA_EXTENSION = "io.delta.sql.DeltaSparkSessionExtension"
DELTA_CATALOG = "org.apache.spark.sql.delta.catalog.DeltaCatalog"


def get_spark(app_name: str = "rul", *, local: bool = True) -> SparkSession:
    """Delta destekli bir SparkSession döndürür.

    local=True: bu makinede tüm çekirdeklerle, Delta jar'larını pip/Maven ile yükleyerek
    çalışır (geliştirme ve testler).
    local=False: Databricks gibi Delta'nın hazır olduğu ortam; varsa etkin oturum kullanılır,
    hiçbir Spark ayarı değiştirilmez (serverless/Spark Connect bunlara izin vermez).
    """
    if not local:
        active = SparkSession.getActiveSession()
        return active if active is not None else SparkSession.builder.getOrCreate()

    builder = (
        SparkSession.builder.appName(app_name)
        .master("local[*]")
        .config("spark.sql.extensions", DELTA_EXTENSION)
        .config("spark.sql.catalog.spark_catalog", DELTA_CATALOG)
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.ui.enabled", "false")
        # Delta günlüğü varsayılan 50 bölümle okunur; tek makinede küçük veride bu gereksiz yük.
        .config("spark.databricks.delta.snapshotPartitions", "2")
    )
    return configure_spark_with_delta_pip(builder).getOrCreate()
