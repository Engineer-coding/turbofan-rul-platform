# CLAUDE.md

Turbofan RUL platformu: NASA C-MAPSS verisiyle uçak motorlarının kalan faydalı ömrünü (RUL)
tahmin eden, Medallion (Bronze/Silver/Gold) Delta katmanları, MLflow, servis, izleme ve
orkestrasyon içeren uçtan uca bir MLOps projesi. Dokümanlar ve commit mesajları Türkçedir.

## Ortam

- Geliştirme WSL2 Ubuntu 24.04'te yapılır; komutlar WSL içinde repo kökünden çalıştırılır.
- Python 3.12 (uv), Java 17. Spark süreç içinde (`local[*]`) çalışır: `rul.spark.get_spark()`.
- Compose servisleri: RustFS (S3, :9000, konsol :9001), Postgres 16 (yalnızca iç ağ), MLflow (:5000).
- Sürüm kararları: `docs/adr/0002-surum-secimleri.md`. Databricks sınırları: `docs/adr/0003-*`.

## Komutlar

| Komut | İş |
|---|---|
| `uv sync` | Bağımlılıkları `uv.lock`'a göre kur |
| `make lint` | ruff check, ruff format --check, mypy (strict) |
| `make fmt` | ruff ile düzelt ve biçimlendir |
| `make test` | Birim testleri (`integration` işaretliler hariç) |
| `make up` / `make down` | Compose servislerini başlat (sağlıklı olana kadar bekler) / durdur |
| `make clean` | Servisleri ve volume'ları sil (veri kaybı!) |
| `make test-integration` | MLflow + RustFS gidiş-dönüş testi (`make up` gerekir) |

## Değişmez kurallar

1. **Bronze'a dönüşüm yazılmaz.** Bronze ham veriyi olduğu gibi (yalnızca alım meta verisiyle)
   saklar; temizleme Silver'da, özellikler Gold'da yapılır.
2. **Özellik mühendisliği kodu yalnızca `src/rul/features/` altındadır.** Eğitim, servis ve akış
   aynı fonksiyonları çağırır (eğitim–servis tutarlılığı).
3. **Veri yalnızca motor (unit) bazında bölünür.** Aynı motorun döngüleri hem eğitim hem
   doğrulama/test kümesine düşemez; satır bazlı rastgele bölme yasaktır (sızıntı).
4. **Notebook'lar yalnızca EDA içindir** ve `src/rul` fonksiyonlarını çağırır; üretim mantığı
   notebook'ta yazılmaz.
5. **Gizli değerler yalnızca `.env`'de (ve CI'da GitHub Secrets'ta) tutulur.** `.env` okunmaz,
   yazdırılmaz, commit'lenmez; yeni değişkenler `.env.example`'a örnek değerle eklenir.
6. Streaming kodu `Trigger.AvailableNow()` ile yazılır (Databricks Free Edition kısıtı, ADR-0003).
7. Önemli mimari kararlar `docs/adr/` altına şablona (`0000-sablon.md`) uygun ADR olarak yazılır.

## Çalışma düzeni

- Her aşama için issue → `asama-N-...` dalı → PR (`Closes #N`) → CI yeşil → merge.
- Kod `src/` düzenindedir; yeni kod mypy strict ve ruff kurallarından geçmelidir.
- Testler `tests/` altında; Compose gerektiren testler `@pytest.mark.integration` ile işaretlenir.
