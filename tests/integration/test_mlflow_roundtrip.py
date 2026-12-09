"""Compose servisleri (MLflow, Postgres, RustFS) ayaktayken çalışır: `make test-integration`."""

import os
from pathlib import Path

import boto3
import mlflow
import pytest

pytestmark = pytest.mark.integration

TRACKING_URI = "http://localhost:5000"
S3_ENDPOINT = "http://localhost:9000"
BUCKET = "mlflow"


def test_run_logged_and_artifact_lands_in_object_store(tmp_path: Path) -> None:
    mlflow.set_tracking_uri(TRACKING_URI)
    mlflow.set_experiment("asama0-smoke")
    artifact = tmp_path / "hello.txt"
    artifact.write_text("merhaba")

    with mlflow.start_run() as run:
        mlflow.log_param("p", 1)
        mlflow.log_metric("rmse", 12.3)
        mlflow.log_artifact(str(artifact))

    got = mlflow.get_run(run.info.run_id)
    assert got.data.params["p"] == "1"
    assert got.data.metrics["rmse"] == 12.3

    s3 = boto3.client(
        "s3",
        endpoint_url=S3_ENDPOINT,
        aws_access_key_id=os.environ["STORAGE_ACCESS_KEY"],
        aws_secret_access_key=os.environ["STORAGE_SECRET_KEY"],
    )
    # Yalnızca bu çalıştırmanın önekini listele: kova dolsa da (1000+ nesne) sonuç tek sayfadır.
    prefix = f"{run.info.experiment_id}/{run.info.run_id}/"
    listing = s3.list_objects_v2(Bucket=BUCKET, Prefix=prefix)
    keys = [obj["Key"] for obj in listing.get("Contents", [])]
    assert any(k.endswith(f"{run.info.run_id}/artifacts/hello.txt") for k in keys), keys
