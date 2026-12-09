# Aşama 0: Proje iskeleti — uygulama planı

> **Uygulama şekli:** Öğrenerek yapma. Her görevde Claude önce kavramı anlatır, kullanıcı adımları
> kendisi uygular, görev sonundaki **Kontrol noktası**nda Claude çıktıları/dosyaları inceler.
> Bir sonraki göreve kontrol noktası geçilmeden başlanmaz. Adımlar `- [ ]` ile işaretlenir.

**Hedef:** WSL2'de, kalite kontrolleri ve CI'ı çalışan, Spark+Delta'yı yerelde çalıştırabilen,
Docker Compose ile MLflow (Postgres + MinIO) ayağa kaldıran `turbofan-rul-platform` reposu.

**Mimari:** Kod WSL dosya sisteminde, uv ile yönetilen Python 3.12 ortamında çalışır. Spark süreç
içinde (`local[*]`) Delta eklentisiyle açılır. MLflow sunucusu Compose içinde; meta veriyi
Postgres'e, artefaktları MinIO'ya (S3) yazar. GitHub Actions aynı kontrolleri her push/PR'da koşar.

**Teknolojiler:** WSL2 Ubuntu 24.04, OpenJDK 17, uv, Python 3.12, PySpark 4.x, delta-spark,
MLflow 3.x, Docker Compose, MinIO, Postgres 16, ruff, mypy, pytest, pre-commit, GitHub Actions, make.

**Tasarım:** `docs/superpowers/specs/2026-12-09-asama0-iskelet-design.md`

## Genel kısıtlar

- Repo konumu: `~/projects/turbofan-rul-platform` (WSL içinde; `/mnt/c` altında **değil**).
- Python `3.12`, `.python-version` ile sabit. Java `17` (Java 25 Spark'ta çalışmaz).
- PySpark ve delta-spark sürümleri Delta'nın uyumluluk tablosuna göre **eşleşen** sürümlere sabitlenir.
- Gizli değerler yalnızca `.env` içinde; `.env` git'e girmez, `.env.example` girer.
- Postgres portu host'a açılmaz (yalnızca Compose ağı içinde).
- Kod `src/rul/` altında (src layout); testler `tests/` altında.
- Her aşama: bir GitHub issue, ayrı dal (`asama-0-iskelet`), PR.

## İnceleme odağı (testlerin kaçırabileceği hatalar)

1. **Yanlış Java:** `JAVA_HOME` veya `PATH` Java 25'i gösterirse Spark açılmaz veya anlamsız hata
   verir → `get_spark` testi Spark'ın gerçekten açıldığını ve sürümün 4 ile başladığını doğrular (Görev 4).
2. **Delta jar'ları indirilemiyor:** İlk çalıştırmada Maven'dan indirme yapılır; CI'da her seferinde
   indirmek yavaş → CI'da `~/.ivy2.5.2` (Spark 4'ün Ivy klasörü) önbelleklenir (Görev 6).
3. **Artefaktlar MinIO yerine konteyner diskine yazılıyor:** MLflow yanlış yapılandırılırsa arayüz
   çalışır ama artefakt kaybolur → entegrasyon testi dosyanın MinIO kovasında olduğunu doğrular (Görev 5).
4. **`.env` yanlışlıkla commit'leniyor:** → `.gitignore` + pre-commit `detect-private-key`;
   Görev 2'de `git check-ignore .env` ile doğrulanır.
5. **`make down` verileri siliyor:** `down -v` kullanılırsa MLflow geçmişi gider → `down` volume
   silmez; ayrı `make clean` hedefi (Görev 5).

---

### Görev 1: WSL geliştirme ortamı

**Kavram:** WSL2 içinde gerçek bir Linux çalışır. Spark Linux için yazılmıştır; CI da Ubuntu'da
koşar. Burada kurduğumuz her şey (Java, uv, git) Windows'takilerden **ayrı** kopyalardır.

- [ ] **1.1** Ubuntu'yu aç (`wsl -d Ubuntu-24.04`), `sudo apt update && sudo apt upgrade -y`.
- [ ] **1.2** Java 17: `sudo apt install -y openjdk-17-jdk`. `~/.bashrc` sonuna
  `export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64` ekle, `source ~/.bashrc`.
- [ ] **1.3** uv: resmi kurulum betiğiyle (`curl -LsSf https://astral.sh/uv/install.sh | sh`).
- [ ] **1.4** git kimliği (`git config --global user.name/user.email`), `sudo apt install -y make`,
  GitHub CLI (`gh`) kurulumu ve `gh auth login`.
- [ ] **1.5** Docker Desktop → Settings → Resources → WSL integration → Ubuntu-24.04 açık.
  Bellek WSL2 arka ucunda `%UserProfile%\.wslconfig` ile belirlenir (mevcut: `memory=10GB`, yeterli).
- [ ] **1.6** VS Code'a "WSL" eklentisini kur; Ubuntu'dan `code .` ile açılabildiğini gör.

**Kontrol noktası:** Şu komutların çıktısını gönder:
`java -version`, `echo $JAVA_HOME`, `uv --version`, `git --version`, `gh auth status`,
`docker run --rm hello-world | head -3`, `make --version | head -1`.
Beklenen: Java 17, `JAVA_HOME` 17'yi gösteriyor, docker hello-world çalışıyor.

---

### Görev 2: Repo, uv projesi ve klasör yapısı

**Kavram:** uv, Python sürümünü, sanal ortamı ve bağımlılıkları tek araçta yönetir.
`uv.lock` dosyası herkesin birebir aynı paketleri kurmasını sağlar (yeniden kurulabilirlik).
src layout, testlerin kurulu paketi kullanmasını garanti eder.

**Dosyalar:**
- Oluştur: `pyproject.toml`, `.python-version`, `uv.lock`, `.gitignore`, `.env.example`,
  `README.md` (kısa), `src/rul/__init__.py`, PDF bölüm 7'deki alt paketler
  (`pipelines`, `features`, `models`, `evaluation`, `serving`, `monitoring`, `decision`) her biri `__init__.py` ile,
  `notebooks/`, `workflows/`, `infra/terraform/`, `deploy/`, `dashboard/`, `tests/`, `docs/adr/`
  (boş klasörler için `.gitkeep`).
- Taşı: Bu tasarım ve plan dosyalarını `docs/superpowers/specs/` ve `docs/superpowers/plans/` altına.

- [ ] **2.1** `mkdir -p ~/projects && cd ~/projects`, `uv init --package --python 3.12 turbofan-rul-platform`,
  paket adını `rul` olacak şekilde düzenle (`src/rul/`).
- [ ] **2.2** Klasör yapısını oluştur.
- [ ] **2.3** `.gitignore`: Python standardı + `.env`, `.venv/`, `spark-warehouse/`, `metastore_db/`,
  `derby.log`, `mlruns/`, `data/`.
- [ ] **2.4** `.env.example`: `MINIO_ROOT_USER`, `MINIO_ROOT_PASSWORD`, `POSTGRES_USER`,
  `POSTGRES_PASSWORD`, `POSTGRES_DB` (değerler örnek). Kopyalayıp `.env` oluştur, gerçek parolalar yaz.
- [ ] **2.5** `git init -b main`, ilk commit, `gh repo create turbofan-rul-platform --public --source . --push`.
- [ ] **2.6** `gh issue create --title "Aşama 0: Proje iskeleti"`, sonra `git switch -c asama-0-iskelet`.

**Kontrol noktası:** `tree -L 3 -a -I '.git|.venv'`, `git check-ignore .env` (çıktı `.env` olmalı),
`git log --oneline`, repo linki.

---

### Görev 3: Kalite araçları (ruff, mypy, pytest, pre-commit)

**Kavram:** ruff kod stilini ve hataya açık kalıpları yakalar; mypy tipleri kontrol eder;
pytest testleri koşar; pre-commit bunları her `git commit` öncesinde otomatik çalıştırır.
Bunları şimdi kurmak, ileride Claude'un veya senin yazdığın her satırın denetlenmesi demek.

**Dosyalar:**
- Değiştir: `pyproject.toml` (`[dependency-groups] dev`, `[tool.ruff]`, `[tool.mypy]`, `[tool.pytest.ini_options]`)
- Oluştur: `.pre-commit-config.yaml`, `Makefile`, `tests/test_smoke.py`

**Arayüzler:**
- Üretir: `rul.__version__: str` ; Make hedefleri `lint`, `fmt`, `test`.

- [ ] **3.1** `uv add --dev ruff mypy pytest pre-commit`.
- [ ] **3.2** `pyproject.toml`: ruff `line-length = 100`, `target-version = "py312"`, kural setleri
  `E, F, I, B, UP, SIM, N`; mypy `strict = true`, `python_version = "3.12"`;
  pytest `testpaths = ["tests"]`, `markers = ["integration: Compose servisleri gerektirir"]`,
  `addopts = "-m 'not integration'"`.
- [ ] **3.3** Başarısız test yaz:

```python
# tests/test_smoke.py
import rul


def test_package_has_version() -> None:
    assert isinstance(rul.__version__, str)
    assert rul.__version__ != ""
```

- [ ] **3.4** `uv run pytest` → FAIL (`__version__` yok).
- [ ] **3.5** `src/rul/__init__.py` içinde `__version__`'ı `importlib.metadata.version("rul")` ile tanımla.
- [ ] **3.6** `uv run pytest` → PASS.
- [ ] **3.7** `Makefile`: `lint` (`ruff check` + `ruff format --check` + `mypy src tests`), `fmt`
  (`ruff format` + `ruff check --fix`), `test` (`pytest`). Hepsi `uv run` ile.
- [ ] **3.8** `.pre-commit-config.yaml`: `pre-commit-hooks` (`trailing-whitespace`, `end-of-file-fixer`,
  `check-yaml`, `check-added-large-files`, `detect-private-key`), ruff (check + format), mypy
  (yerel hook, `uv run mypy`). `uv run pre-commit install`.
- [ ] **3.9** `make lint && make test` yeşil, commit.

**Kontrol noktası:** `make lint` ve `make test` çıktısı, `pyproject.toml` ve `.pre-commit-config.yaml`.
Ek deneme: bir dosyaya kullanılmayan `import os` ekleyip commit etmeyi dene → pre-commit engellemeli.

---

### Görev 4: Spark + Delta yaz/oku

**Kavram:** Delta Lake, Parquet dosyalarının üstüne bir işlem günlüğü (`_delta_log`) ekler; bu sayede
ACID yazma ve "zaman yolculuğu" (eski sürümü okuma) mümkün olur. Spark'ın Delta'yı tanıması için
iki ayar ve Delta jar'ları gerekir; `configure_spark_with_delta_pip` jar'ları otomatik ekler.

**Dosyalar:**
- Oluştur: `src/rul/spark.py`, `tests/conftest.py`, `tests/test_spark_delta.py`
- Değiştir: `pyproject.toml` (bağımlılıklar, gerekiyorsa `delta.*` için mypy `ignore_missing_imports`)

**Arayüzler:**
- Üretir: `get_spark(app_name: str = "rul", *, local: bool = True) -> pyspark.sql.SparkSession`
  — Delta eklentisi açık; `spark.sql.extensions = io.delta.sql.DeltaSparkSessionExtension`,
  `spark.sql.catalog.spark_catalog = org.apache.spark.sql.delta.catalog.DeltaCatalog`;
  `local=True` iken `master("local[*]")`, `spark.sql.shuffle.partitions = 4`, `spark.ui.enabled = false`.
- Üretir: pytest fixture `spark` (scope `session`) `tests/conftest.py` içinde.

- [ ] **4.1** Delta sürüm uyumluluk tablosunu oku; eşleşen `pyspark` ve `delta-spark` sürümlerini seç,
  `uv add "pyspark==X" "delta-spark==Y"`. Seçimi ve kaynağını not al (ADR-002 için).
- [ ] **4.2** Başarısız testleri yaz:

```python
# tests/test_spark_delta.py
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
```

- [ ] **4.3** `uv run pytest tests/test_spark_delta.py -v` → FAIL (`get_spark` / fixture yok).
- [ ] **4.4** `get_spark`'ı ve `spark` fixture'ını yaz (fixture sonunda `spark.stop()`).
- [ ] **4.5** Testler → PASS (ilk çalıştırma jar indirdiği için yavaş olabilir).
- [ ] **4.6** `make lint` yeşil, commit.

**Kontrol noktası:** `src/rul/spark.py`, `tests/conftest.py`, test çıktısı, seçilen sürümler ve kaynağı.

---

### Görev 5: Docker Compose ile MLflow + Postgres + MinIO

**Kavram:** MLflow iki şey saklar: meta veri (deney, parametre, metrik, model kayıtları) → Postgres;
artefaktlar (model dosyaları, grafikler) → MinIO kovası. `--serve-artifacts` ile istemci MinIO'ya
doğrudan değil MLflow sunucusu üzerinden yazar, böylece istemcinin S3 parolasına ihtiyacı olmaz.

**Dosyalar:**
- Oluştur: `deploy/docker-compose.yml`, `deploy/mlflow/Dockerfile`, `tests/integration/test_mlflow_roundtrip.py`
- Değiştir: `Makefile` (`up`, `down`, `clean`, `test-integration`), `pyproject.toml` (dev: `mlflow`, `boto3`)

**Kararlar:**
- Servisler: `minio` (9000 API, 9001 konsol), `minio-init` (`mc` ile `mlflow` kovasını oluşturup çıkar),
  `postgres` (16, port **açılmaz**, adlandırılmış volume, healthcheck `pg_isready`),
  `mlflow` (5000; `depends_on` ile postgres healthy + minio-init completed).
- `deploy/mlflow/Dockerfile`: resmi MLflow 3.x imajı + `psycopg2-binary` + `boto3`.
- MLflow komutu: `--backend-store-uri postgresql://…@postgres:5432/…`, `--artifacts-destination s3://mlflow`,
  `--serve-artifacts`, `--host 0.0.0.0`; ortamda `MLFLOW_S3_ENDPOINT_URL=http://minio:9000` ve MinIO
  kimlik bilgileri `.env`'den.
- `make up` = `docker compose -f deploy/docker-compose.yml --env-file .env up -d --build`;
  `down` volume silmez; `clean` = `down -v`.

- [ ] **5.1** Entegrasyon testini yaz:

```python
# tests/integration/test_mlflow_roundtrip.py
import os
from pathlib import Path
import boto3, mlflow, pytest

pytestmark = pytest.mark.integration


def test_run_logged_and_artifact_lands_in_minio(tmp_path: Path) -> None:
    mlflow.set_tracking_uri("http://localhost:5000")
    mlflow.set_experiment("asama0-smoke")
    f = tmp_path / "hello.txt"
    f.write_text("merhaba")
    with mlflow.start_run() as run:
        mlflow.log_param("p", 1)
        mlflow.log_metric("rmse", 12.3)
        mlflow.log_artifact(str(f))

    got = mlflow.get_run(run.info.run_id)
    assert got.data.metrics["rmse"] == 12.3

    s3 = boto3.client(
        "s3",
        endpoint_url="http://localhost:9000",
        aws_access_key_id=os.environ["MINIO_ROOT_USER"],
        aws_secret_access_key=os.environ["MINIO_ROOT_PASSWORD"],
    )
    keys = [o["Key"] for o in s3.list_objects_v2(Bucket="mlflow").get("Contents", [])]
    assert any(k.endswith(f"{run.info.run_id}/artifacts/hello.txt") for k in keys)
```

- [ ] **5.2** Compose dosyası ve Dockerfile'ı yaz, `make up`.
- [ ] **5.3** `docker compose ps` → tüm servisler `healthy`/`running`, `minio-init` `exited (0)`.
  Tarayıcıda `http://localhost:5000` (MLflow) ve `http://localhost:9001` (MinIO konsolu) açılıyor.
- [ ] **5.4** `make test-integration` (`.env`'i yükleyip `pytest -m integration`) → PASS.
- [ ] **5.5** `make down && make up` → önceki run MLflow arayüzünde hâlâ görünüyor (veri kalıcı).
- [ ] **5.6** commit.

**İpucu:** MLflow 3'te arayüz "Invalid Host header" / 403 verirse sunucunun izin verilen host ayarına bak.

**Kontrol noktası:** compose dosyası, `docker compose ps`, entegrasyon test çıktısı, MLflow arayüzünde
`asama0-smoke` deneyinin ekran görüntüsü (Claude tarayıcıyla da kontrol edebilir).

---

### Görev 6: GitHub Actions CI

**Kavram:** CI, "benim bilgisayarımda çalışıyor"u "her temiz makinede çalışıyor"a çevirir.
Her push ve PR'da sıfırdan bir Ubuntu makinesi açılır, bağımlılıklar `uv.lock`'tan kurulur, kontroller koşar.

**Dosyalar:** Oluştur: `.github/workflows/ci.yml`

**Kararlar:**
- Tetikleyiciler: `push` (main) ve `pull_request`.
- Adımlar: `actions/checkout`, `actions/setup-java` (temurin, 17), `astral-sh/setup-uv` (önbellek açık),
  `actions/cache` ile `~/.ivy2.5.2`, `uv sync --locked`, `make lint`, `make test`.
- Entegrasyon testleri CI'da **koşmaz** (marker ile hariç).
- Süre hedefi: 10 dakikanın altında.

- [ ] **6.1** Workflow'u yaz, push et.
- [ ] **6.2** `gh run watch` → yeşil. Kırmızıysa logu oku, düzelt.
- [ ] **6.3** Bilerek kır: bir testi `assert False` yap, push et → CI kırmızı. Geri al → yeşil.

**Kontrol noktası:** `ci.yml`, yeşil run linki, kırmızı→yeşil denemesinin run linkleri.

---

### Görev 7: Databricks Free Edition sınır kontrolü

**Kavram:** Plan kodun hem Databricks'te hem yerelde çalışmasını istiyor. Free Edition'ın neye izin
verdiğini şimdi bilmek, ileride bir aşamanın "orada çalışmıyor" diye takılmasını önler.

- [ ] **7.1** Free Edition hesabını **kendin** aç (parola ve doğrulama sende kalır).
- [ ] **7.2** Resmi dokümantasyondan ve hesap içinden şu soruları yanıtla, her yanıtın kaynağını not al:
  compute türü (yalnızca serverless mı), Spark ve Python sürümü, Jobs/Workflows sınırları,
  Structured Streaming desteği ve trigger kısıtları, MLflow ve Unity Catalog model registry,
  Terraform provider ile kullanılabilirlik, kota/kullanım sınırları.
- [ ] **7.3** Hesapta küçük bir notebook'ta `spark.range(5).write.format("delta").saveAsTable(...)` dene.
- [ ] **7.4** Sonuçları ADR-003'e yaz (Görev 8): her aşama için "Databricks'te / yalnızca yerelde".

**Kontrol noktası:** Doldurulmuş soru listesi ve kaynak linkleri. (Claude `deep-research` veya
tarayıcıyla kaynakları çapraz kontrol eder.)

---

### Görev 8: CLAUDE.md, ADR'ler, README ve PR

**Kavram:** ADR (Architecture Decision Record) bir kararı, alternatiflerini ve gerekçesini kısa bir
dosyada kaydeder. CLAUDE.md, Claude Code'un bu repoda uyacağı kuralları tutar.

**Dosyalar:** Oluştur: `CLAUDE.md`, `docs/adr/0001-wsl-ve-yerel-spark.md`, `docs/adr/0002-surum-secimleri.md`,
`docs/adr/0003-databricks-free-edition-sinirlari.md`. Değiştir: `README.md`.

- [ ] **8.1** ADR şablonu: Başlık, Tarih, Durum, Bağlam, Karar, Alternatifler, Sonuçlar.
- [ ] **8.2** ADR-001 (WSL + süreç içi Spark, PDF'ten sapma ve nedeni), ADR-002 (Python/Java/Spark/Delta/MLflow
  sürümleri + uyumluluk kaynağı), ADR-003 (Görev 7 sonuçları).
- [ ] **8.3** `CLAUDE.md`: amaç; komutlar (`make up/down/test/lint/fmt/test-integration`); değişmez kurallar
  (Bronze'a dönüşüm yazılmaz, özellik kodu yalnızca `src/rul/features/`, motor bazlı bölme dışında veri bölme
  yasak, notebook'lar yalnızca EDA ve `src/` fonksiyonlarını çağırır, gizli değerler yalnızca `.env`).
  İstersen `/init` çıktısını taslak olarak kullan.
- [ ] **8.4** README: tek paragraf amaç, ön koşullar (WSL, Docker, Java 17, uv), kurulum (`uv sync`, `cp .env.example .env`,
  `make up`, `make test`), CI rozeti.
- [ ] **8.5** `gh pr create` (issue'yu `Closes #1` ile bağla), CI yeşil, merge.

**Kontrol noktası (aşama kabulü):** PR linki. Claude `/code-review` çalıştırır ve kabul ölçütlerini kontrol eder:
MLflow arayüzü açılıyor · Delta yaz/oku testi geçiyor · CI yeşil · ADR-003 Databricks sınırlarını içeriyor.
