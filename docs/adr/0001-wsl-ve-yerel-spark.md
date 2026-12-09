# ADR-0001: WSL2 geliştirme ortamı, süreç içi Spark ve RustFS

- **Tarih:** 2026-12-09
- **Durum:** Kabul edildi

## Bağlam

P7 planı yerel ortam için Docker Compose ile ayrı bir Spark kümesi, MinIO, Postgres ve MLflow
öngörüyor. Geliştirme makinesi Windows 11; Windows'taki Java 25 Spark tarafından desteklenmiyor
ve Spark'ın Windows'ta çalışması ek araçlar (`winutils`) gerektiriyor. Aşama 0 sırasında
MinIO'nun Docker imajlarının artık yayımlanmadığı da ortaya çıktı.

## Karar

1. **Geliştirme WSL2 Ubuntu 24.04 içinde yapılır.** Repo Linux dosya sisteminde
   (`~/projects/turbofan-rul-platform`) durur; Java 17 ve uv WSL'e kurulur. Bellek
   `%UserProfile%\.wslconfig` ile ayarlanır.
2. **Spark ayrı bir küme konteyneri olarak değil, Python süreci içinde (`local[*]`) çalışır.**
   `rul.spark.get_spark()` Delta eklentisiyle yerel oturumu kurar; testler ve CI aynı yolu
   kullanır. Bu, PDF'teki Compose içi Spark kümesinden bilinçli bir sapmadır.
3. **S3 uyumlu depolama için MinIO yerine RustFS kullanılır** (Apache-2.0, aynı 9000/9001
   portları, yerleşik kova oluşturma). Compose yalnızca RustFS, Postgres ve MLflow içerir.

## Alternatifler

- **Windows'ta doğrudan çalışmak:** Java sürüm çakışması, `winutils` ve yol sorunları; CI
  (Linux) ile davranış farkı.
- **Compose içinde Spark master/worker:** Tek makinede ölçek kazancı yok; daha fazla bellek,
  daha yavaş test döngüsü ve sürücü–küme sürüm eşleşmesi sorunu.
- **MinIO:** Resmi imajlar Docker Hub ve quay.io'da artık güncellenmiyor/çekilemiyor.
- **SeaweedFS, Garage:** Çalışır, fakat kova oluşturma ve yapılandırma RustFS'ten daha zahmetli.
- **Yerel volume (S3'süz):** MLflow artefakt deposunun bulut benzeri davranışını sınamamızı engeller.

## Sonuçlar

- Testler CI ile aynı ortamda (Linux, Java 17) koşar; `make test` yaklaşık 30 sn sürer
  (ilk Delta yazımı JVM ısınması nedeniyle ~17 sn).
- Spark UI kapalı ve shuffle bölüm sayısı düşük tutulur; büyük veriyle ölçek denemesi
  Databricks'te yapılır (bkz. ADR-0003).
- Windows tarafından dosyalara `\\wsl.localhost\Ubuntu-24.04\...` yoluyla erişilir;
  komutlar WSL içinde çalıştırılır.
- RustFS daha genç bir projedir; sorun çıkarsa yalnızca Compose servisi değişir, kod
  S3 API'sine bağlı olduğu için etkilenmez.
