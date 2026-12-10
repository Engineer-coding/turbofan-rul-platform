# Turbofan RUL Platformu

[![CI](https://github.com/Engineer-coding/turbofan-rul-platform/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Engineer-coding/turbofan-rul-platform/actions/workflows/ci.yml)

NASA C-MAPSS turbofan motor verisiyle **kalan faydalı ömür (RUL)** tahmini yapan uçtan uca bir
öngörücü bakım ve MLOps platformu: PySpark + Delta Lake Medallion katmanları, MLflow ile deney
ve model kaydı, LightGBM/PyTorch modelleri ve belirsizlik aralıkları, FastAPI servisi, akış
işleme, izleme (Evidently, Prometheus, Grafana), orkestrasyon ve Terraform ile Databricks.

## Ön koşullar

- Windows'ta **WSL2** (Ubuntu 24.04) veya Linux
- **Docker** (Docker Desktop + WSL entegrasyonu)
- **Java 17** (`JAVA_HOME` ayarlı)
- **uv** (Python 3.12'yi kendisi kurar)

## Kurulum

```bash
git clone https://github.com/Engineer-coding/turbofan-rul-platform.git
cd turbofan-rul-platform
uv sync                      # bağımlılıklar
cp .env.example .env         # ardından .env içindeki parolaları değiştir
make up                      # RustFS + Postgres + MLflow
make test                    # birim testleri (Spark + Delta)
make test-integration        # MLflow ↔ RustFS gidiş-dönüş testi
make data                    # NASA C-MAPSS verisi (data/raw/cmapss/)
make kernel                  # notebook'lar için "Python 3.12 (rul)" kernel'i
```

| Servis | Adres |
|---|---|
| MLflow arayüzü | http://localhost:5000 |
| RustFS konsolu | http://localhost:9001/rustfs/console/index.html |

## Proje yapısı

```text
src/rul/         pipelines · features · models · evaluation · serving · monitoring · decision
tests/           birim ve entegrasyon testleri
deploy/          Docker Compose ve servis imajları
docs/adr/        mimari karar kayıtları
notebooks/       yalnızca keşifsel analiz
workflows/       orkestrasyon tanımları
infra/terraform/ Databricks altyapısı
dashboard/       Streamlit arayüzü
```

Kurallar ve komutların ayrıntısı için [CLAUDE.md](CLAUDE.md), kararlar için [docs/adr](docs/adr).
