# Aşama 0: Proje iskeleti — tasarım

Tarih: 2026-12-09 · Durum: onaylandı

## Amaç ve neden

P7 (turbofan RUL öngörücü bakım + MLOps) projesinin temelini kurmak. Sonraki tüm aşamalar
bu iskeletin üstüne yazılır; kalite kontrolleri baştan kurulursa her değişiklik otomatik
denetlenir. Proje bir öğrenme ve portföy projesidir: kullanıcı her adımı kendisi uygular,
Claude anlatır ve kontrol eder.

## Kabul ölçütleri (plandan)

1. `docker compose up` (veya `make up`) ile MLflow arayüzü açılıyor.
2. Yerel Spark bir Delta tablosuna yazıp okuyabiliyor (otomatik testle kanıtlanır).
3. GitHub Actions CI yeşil.
4. Ek: Databricks Free Edition sınırları kontrol edildi ve bir ADR'ye yazıldı.

## Hedef dışı

- Databricks'e kod dağıtımı, Terraform (Aşama 8).
- Veri indirme ve işleme (Aşama 1–2).
- Ayrı Spark kümesi konteyneri.

## Yaklaşımlar (geliştirme ortamı)

| Yaklaşım | Artı | Eksi | Karar |
|---|---|---|---|
| WSL2 Ubuntu | Spark/Delta Linux'ta sorunsuz; CI (ubuntu-latest) ile aynı ortam; Docker Desktop WSL entegrasyonu | Linux terminali öğrenmek gerekir | **Seçildi** |
| Dev container | En iyi yeniden kurulabilirlik | Her komut konteynerden geçer, öğrenme ve hata ayıklama dolaylı | — |
| Yerel Windows | Ek kurulum yok | `winutils.exe` / `HADOOP_HOME` sorunları, CI'dan farklı ortam | Elendi |

## Kararlar

| Konu | Karar | Gerekçe |
|---|---|---|
| Konum | `~/projects/turbofan-rul-platform` (WSL dosya sistemi), VS Code Remote-WSL | `/mnt/c` üzerinden erişim yavaş, izin sorunları |
| GitHub | Public repo, `gh repo create` | Portföy |
| Python | 3.12, uv ile sabit (`.python-version`) | Databricks serverless ortamıyla uyumlu |
| Spark | PySpark 4.x + delta-spark (eşleşen sürüm) + OpenJDK 17 (apt) | Databricks Free Edition Spark 4 kullanır; Java 25 Spark tarafından desteklenmez. Kesin sürümler Delta uyumluluk tablosundan doğrulanır |
| Spark çalışma şekli | Süreç içi `local[*]` | Tek makinede küme gereksiz karmaşıklık. **PDF'ten sapma** (PDF Compose içinde Spark diyor) → ADR-001 |
| Docker Compose | RustFS (S3 uyumlu artefakt deposu), Postgres (MLflow backend store), MLflow tracking server | Model registry gerçek bir veritabanı ister; RustFS S3'ün yerel karşılığı, Databricks/S3'e geçiş yalnızca yapılandırma. **Değişiklik (2026-12-09):** MinIO'nun Docker imajları artık yayımlanmıyor; RustFS (Apache-2.0, aynı portlar, yerleşik kova oluşturma) seçildi. Alternatifler: SeaweedFS, Garage, yerel volume → ADR-001'e yazılacak |
| Kalite | ruff (lint + format), mypy strict, pytest, pre-commit | CLAUDE.md kuralları otomatik uygulanır |
| CI | GitHub Actions: uv kurulumu, ruff, mypy, pytest (Java 17 ile Spark+Delta duman testi dahil) | "CI yeşil" ve "Delta yaz/oku" ölçütlerini otomatik kanıtlar |
| Komutlar | `Makefile`: `up`, `down`, `test`, `lint`, `fmt` | "Tek komut" hedefinin başlangıcı |
| Gizli bilgiler | `.env` (git'e girmez) + `.env.example` (girer) | MinIO/Postgres parolaları repoya girmez |
| Dokümanlar | `CLAUDE.md`, `README.md`, `docs/adr/` (ADR-001 ortam + yerel Spark, ADR-002 sürümler, ADR-003 Databricks Free Edition sınırları) | Kararlar gerekçeleriyle izlenebilir |
| Klasör yapısı | PDF bölüm 7 ile aynı; boş paketler `__init__.py` ile | Sonraki aşamalar yerini bilir |

## Databricks Free Edition sınır kontrolü

Hesap açılır (kullanıcı kendisi açar), şu sorular resmi dokümantasyondan ve hesap içinden
yanıtlanıp ADR-003'e yazılır: hangi compute (yalnızca serverless mı), Spark/Python sürümü,
Workflows (Jobs) iş ve eşzamanlılık sınırları, Structured Streaming desteği (hangi trigger'lar),
MLflow ve Unity Catalog model registry erişimi, Terraform provider ile kullanılabilirlik,
günlük/kota sınırları. Sonuç: hangi aşama Databricks'te, hangisi yalnızca yerelde gösterilecek.

## Builder'a bırakılanlar

Tam paket sürümleri (uyumluluk doğrulanarak), Compose servis isimleri ve portları,
ruff kural seçimi ayrıntıları.
