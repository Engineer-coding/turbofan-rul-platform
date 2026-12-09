from collections.abc import Iterator

import pytest
from pyspark.sql import SparkSession

from rul.spark import get_spark


@pytest.fixture(scope="session")
def spark() -> Iterator[SparkSession]:
    """Tüm test oturumu boyunca paylaşılan tek SparkSession."""
    session = get_spark("rul-tests")
    yield session
    session.stop()
