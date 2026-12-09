# ADR-0003: Databricks Free Edition sınırları ve platform kullanımı

- **Tarih:** 2026-12-09
- **Durum:** Kabul edildi

## Bağlam

P7 planı Aşama 4–8'de Databricks (Delta, Workflows, Streaming, MLflow, Terraform) kullanıyor.
Elimizdeki hesap **Free Edition**. Sınırlarını önceden bilmezsek ilerideki aşamalarda
tasarım geri dönüşü yaşarız.

## Bulgular (resmi dokümantasyon)

Kaynaklar:
[Free Edition limitations](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations) (güncelleme 2026-11-16),
[Serverless compute limitations](https://docs.databricks.com/aws/en/compute/serverless/limitations) (güncelleme 2026-11-23),
[Serverless environment v6](https://docs.databricks.com/aws/en/release-notes/serverless/environment-version/six),
[Streaming triggers](https://docs.databricks.com/aws/en/structured-streaming/triggers).

| Konu | Sınır | Projeye etkisi |
|---|---|---|
| Compute | Yalnızca serverless; özel cluster, init script, cluster kütüphanesi, çoğu Spark ayarı yok | `get_spark(local=False)` Databricks'te hazır `spark`'ı kullanmalı; Delta eklenti ayarları orada gereksiz |
| Spark API | Yalnızca Spark Connect; RDD API, `cache()` (env v5 öncesi), `checkpoint()` yok | Kodda RDD kullanılmayacak |
| Dil / sürüm | Python 3.12.3 (env v5/v6); Scala ve R yok | Yerel Python 3.12 ile uyumlu |
| Kütüphaneler | Notebook kapsamlı `%pip` veya serverless ortam bağımlılıkları; Maven ve JAR (notebook) yok | `rul` paketi wheel olarak ortama eklenecek |
| Jobs | Hesap başına en fazla 5 eşzamanlı görev; tek çalıştırma en fazla 7 gün | Workflows DAG'ı ≤5 paralel görev olacak |
| Streaming | Yalnızca `Trigger.AvailableNow()` (ve eskimiş `Once`); `ProcessingTime` ve `Continuous` yok, tetikleyici belirtilmezse hata | Aşama 6 akışı "mikro-toplu iş" olarak tasarlanacak: her iş çalıştırması birikmiş veriyi işleyip çıkar |
| Pipelines | Tür başına tek aktif pipeline | Lakeflow pipeline'a bağımlı olmayacağız |
| SQL warehouse | 1 adet, 2X-Small | Dashboard sorguları küçük tutulacak |
| Model serving | Aktif uç nokta sayısı sınırlı, GPU yok | Servis yerelde FastAPI ile (Aşama 5); Databricks serving isteğe bağlı |
| Spark ML | Oturum başına 1 GB model önbelleği, model başına 100 MB | LightGBM/PyTorch sürücüde eğitilecek, Spark ML'e bağımlılık yok |
| Depolama | DBFS kısıtlı; Unity Catalog volume ve tabloları kullanılmalı; özel depolama konumu yok | Medallion tabloları `workspace.<şema>.<tablo>`, ham dosyalar volume'da |
| Ağ | Dışarıya internet yalnızca güvenilir alan adlarına | C-MAPSS verisi yerelden volume'a yüklenecek |
| Kota aşımı | Compute gün sonuna (aşırı durumda ay sonuna) kadar kapanır; veri silinmez | Ağır denemeler yerelde, Databricks yalnızca entegrasyon ve gösterim için |
| Yönetim | Tek workspace, tek metastore; hesap konsolu ve hesap düzeyi API yok; SLA yok | Terraform yalnızca workspace düzeyi kaynaklarla sınırlı |

## Hesap içi doğrulama (2026-12-09)

Dokümanların açık bıraktığı maddeler tek hücrelik bir notebook ile denendi:

- [x] Sürümler: **Spark 4.2.0**, **Python 3.12.3**, **MLflow 3.12.0**: yerel Spark (4.2.0) ve
  Python (3.12) ile birebir aynı
- [x] `saveAsTable` ile Delta yazma/okuma (5 satır) ve `DESCRIBE HISTORY` çalışıyor
- [x] `readStream.table(...)` → `trigger(availableNow=True)` → `toTable(...)`, checkpoint
  `/Volumes/workspace/default/chk/...` altında: 5 satır işlendi
- [x] MLflow deney kaydı ve Unity Catalog registry'ye model kaydı
  (`mlflow.set_registry_uri("databricks-uc")`, model adı `workspace.default.asama0_model`).
  UC için model imzası (`signature`) zorunlu.
- [x] Kişisel erişim belirteci (PAT): Settings → Developer → Access tokens altında
  "Generate new token" mevcut; CLI, CI ve Terraform workspace düzeyinde kullanılabilir.

## Karar

1. **Yerel ortam birincil geliştirme ortamıdır.** Databricks Free Edition, aynı `src/rul`
   kodunun bulutta da çalıştığını göstermek için ikincil hedeftir.
2. Akış katmanı her iki ortamda **`Trigger.AvailableNow()`** ile yazılır ve iş olarak
   zamanlanır; `ProcessingTime`/`Continuous` kullanılmaz.
3. Databricks'te tablolar `workspace.<şema>.<tablo>`, checkpoint ve ham dosyalar
   Unity Catalog volume'larında tutulur; DBFS kullanılmaz.
4. Model kaydı Databricks'te Unity Catalog registry'ye yapılır; her model imzasıyla kaydedilir.
5. Kimlik doğrulama PAT ile yapılır; belirteç ve workspace adresi yalnızca `.env` ve
   GitHub Secrets'ta tutulur, repoya yazılmaz.

## Alternatifler

- Databricks ücretli deneme (14 gün): süre sınırlı, sürdürülebilir değil.
- Yalnızca yerel: planın Databricks Workflows/Terraform hedeflerini karşılamaz.

## Sonuçlar

- **Olumlu:** Spark sürümü iki ortamda aynı (4.2.0), bu yüzden yerel testler Databricks
  davranışına yakın. Delta, AvailableNow akışı, MLflow ve UC registry Free Edition'da çalışıyor.
- **Dikkat:** Databricks'teki MLflow (3.12.0) yerel sunucudan (3.18.1) eski. Modeller
  `mlflow` istemci sürümüne duyarlı olabildiğinden, Databricks'e gidecek kodda yalnızca
  3.12'de de bulunan API'ler kullanılacak; Aşama 4'te bu fark yeniden kontrol edilecek.
- **Dikkat:** Databricks'te RDD API, `cache()` ve özel Spark ayarı yok; `src/rul` kodu
  bunlara bağımlı olmayacak. `get_spark(local=False)` Databricks'te hiçbir ayar değiştirmeden
  hazır (etkin) oturumu döndürür.
- **Risk:** Kota aşımında compute gün sonuna kadar kapanır, SLA yoktur. Kabul testleri ve
  CI yerel ortama dayanır; Databricks adımları isteğe bağlı entegrasyon olarak kalır.
