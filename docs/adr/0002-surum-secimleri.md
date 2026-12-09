# ADR-0002: Araç ve kütüphane sürümleri

- **Tarih:** 2026-12-09
- **Durum:** Kabul edildi

## Bağlam

Spark, Delta Lake, Java ve Python sürümleri birbirine sıkı bağlıdır; yanlış eşleşme çalışma
zamanında sınıf bulunamadı hatalarına yol açar. Ayrıca yerel ortamın Databricks serverless
ortamına (ADR-0003) yakın olması istenir.

## Karar

| Bileşen | Sürüm | Gerekçe / kaynak |
|---|---|---|
| Python | 3.12 (uv ile 3.12.x) | Databricks serverless ortamı Python 3.12.3 |
| Java | OpenJDK 17 | Spark 4.x'in desteklediği LTS sürüm; Windows'taki Java 25 desteklenmiyor |
| PySpark | **4.2.0** (sabit) | `delta-spark` 4.4.1'in Maven pom'u (`delta-spark_2.13-4.4.1.pom`) `spark-sql_2.13` **4.2.0**'a bağlı; PyPI'daki en yeni PySpark 4.3.0 bu Delta sürümüyle uyumlu değil. Databricks'teki Spark da 4.2.0 |
| delta-spark | **4.4.1** (sabit) | Spark 4.2 için en güncel Delta sürümü |
| pandas | `>=2.2,<3` | PySpark 4.2 pandas 3'ü tam desteklemiyor (FutureWarning ve tip farkları) |
| MLflow sunucusu | 3.18.1 (`ghcr.io/mlflow/mlflow:v3.18.1`) | Güncel kararlı sürüm; Postgres için `psycopg[binary]`, S3 için `boto3` eklenmiş imaj |
| Postgres | 16.16 | MLflow arka uç deposu; uzun destekli sürüm, imaj etiketi tam sürümle sabit |
| RustFS | 1.0.7 | S3 uyumlu artefakt deposu (bkz. ADR-0001) |
| uv | 0.13.x | Ortam ve kilit dosyası (`uv.lock`) yönetimi |
| ruff / mypy / pytest | `uv.lock` içinde | Kalite araçları; pre-commit ruff 0.17.6 |
| GitHub Actions | checkout v7, setup-java v6, setup-uv v10.4.2, cache v6 | setup-uv kısa (`v10`) etiket yayımlamıyor, tam sürüm sabitlendi |

Spark ve Delta sürümleri `pyproject.toml`'da tam sürümle (`==`) sabitlenir; diğerleri
`uv.lock` ile kilitlenir ve CI `uv sync --locked` kullanır.

## Alternatifler

- **PySpark 4.3.0:** Uyumlu bir delta-spark sürümü henüz yok.
- **Spark 3.5 + Delta 3.x:** Daha olgun ama Databricks'teki Spark 4.2 ile davranış farkı (ANSI
  modu varsayılanları, Spark Connect) yaratır.
- **Java 21:** Spark 4 ile çalışır, fakat CI ve dokümantasyon tek sürümde (17) toplandı.

## Sonuçlar

- Spark yükseltmesi her zaman Delta sürümüyle birlikte yapılmalı; önce delta-spark pom'undaki
  `spark-sql` bağımlılığı kontrol edilir.
- Databricks MLflow'u (3.12.0) yerel sunucudan eskidir; Databricks'e giden kodda ortak API
  kullanılır (ADR-0003).
- Spark 4 Ivy önbelleği `~/.ivy2.5.2` altındadır; CI önbelleği bu yolu kullanır.
