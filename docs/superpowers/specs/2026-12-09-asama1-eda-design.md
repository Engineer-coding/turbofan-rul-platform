# Aşama 1: Keşifsel veri analizi (EDA) ve veri kartı — tasarım

- **Tarih:** 2026-12-09
- **Durum:** Taslak (onay bekliyor; builder kontrolünden geçti)
- **Kaynak:** P7 Uygulama Planı, Aşama 1 (sayfa 6) ve "2. Veri" bölümü

## Amaç ve neden

NASA C-MAPSS'in dört alt kümesini (FD001–FD004) inceleyip bulguları `docs/data_card.md`
"veri kartı"na yazmak. Aşama 2'nin tüm ön işleme kararları (hangi sensörler atılacak, RUL üst
sınırı, koşula göre normalizasyon) bu bulgulara dayanacak. Kararları veriyle gerekçelendirmek
Data Scientist mülakatlarında en çok ölçülen beceri olduğu için **yorumları ve kararları
kullanıcı yazar**; Claude kodu, grafikleri ve notebook iskeletini hazırlar, yazılan yorumları
inceler (doğruluk, eksik, grafikle desteklenme).

## Hedefler

1. `docs/data_card.md` oluşur; içindeki **her ön işleme kararı en az bir grafikle** desteklenir
   (PDF kabul ölçütü).
2. İncelenen konular (PDF): sensör dağılımları, sabit sensörler, motor ömrü dağılımı, bozulma
   eğilimleri, çalışma koşullarının kümelenmesi. Ek olarak koşula göre normalizasyonun etkisi ve
   RUL üst sınırı gerekçesi (Aşama 2 kararlarını doğrudan besledikleri için).
3. Veri kartındaki her grafik tek komutla (`make figures`) yeniden üretilebilir.
4. Veri okuma kodu `src/rul/` altında, testli ve Aşama 2'de yeniden kullanılabilir.

## Hedef dışı

- Bronze/Silver/Gold tabloları, Delta yazımı, Spark (Aşama 2).
- Model eğitimi, özellik mühendisliği kodu (`src/rul/features/` bu aşamada boş kalır).
- N-CMAPSS (Aşama 9 genişletmesi).

## Başarısızlık sayılacaklar (çalışsa bile)

- Grafiği olmayan bir karar veya kararı olmayan bir grafik bölümü.
- **Test kümesine bakılarak verilen karar.** Kararlar yalnızca eğitim (`train_FD00x`) verisinden
  çıkarılır; test ve `RUL_FD00x` dosyaları yalnızca betimleme amacıyla (ör. test motorlarının
  kesilme noktası dağılımı) gösterilebilir ve veri kartında bu açıkça belirtilir.
- Notebook'ta üretim mantığı (okuma, hesaplama fonksiyonu tanımı) bulunması: notebook yalnızca
  `rul` paketini çağırır, sonuçları gösterir ve yorum hücrelerini taşır (CLAUDE.md kural 4).
- Notebook çıktılarının (hücre çıktısındaki görseller, büyük tablolar) git'e girmesi.
  (`docs/figures/*.png` bunun dışındadır: veri kartının parçasıdır ve commit'lenir.)

## Kısıtlar

- Yerel WSL ortamı, Python 3.12, uv; mypy strict ve ruff kuralları yeni kod için de geçerli.
- CI veriyi indirmez: testler küçük sentetik veriyle çalışır.
- Ham veri `data/` altında (gitignore'da) durur; repoya girmez.
- Veri indirmeden önce kullanıcıdan dosya adı, kaynak ve boyutla onay alınır.

## Yaklaşımlar

| Yaklaşım | Artı | Eksi |
|---|---|---|
| **A. Yerel Jupyter + pandas + matplotlib (seçildi)** | Hızlı keşif; kod/grafik tekrarlanabilir; git ve CI ile uyumlu; CLAUDE.md kuralına birebir uyar | EDA'da Spark kullanılmaz |
| B. Databricks notebook + PySpark | PDF yığınına yakın | Free Edition dış internet kısıtı, kota tüketimi, git/CI bağı zayıf; 160 bin satır için gereksiz |
| C. Yalnızca betik (`make eda`) | En tekrarlanabilir | Keşif (kurcalama) zor; PDF notebook istiyor |

Kullanıcı A'yı seçti.

## Tasarım

### Veri edinme

- Kaynak: NASA PCoE Data Set Repository, öğe 6
  `https://phm-datasets.s3.amazonaws.com/NASA/6.+Turbofan+Engine+Degradation+Simulation+Data+Set.zip`.
  Atıf: A. Saxena ve K. Goebel (2008), "Turbofan Engine Degradation Simulation Data Set",
  NASA Prognostics Data Repository, NASA Ames Research Center.
- `make data`: zip'i `data/raw/` altına indirir, içindeki (gerekirse iç içe) arşivi açar ve
  `data/raw/cmapss/` altında 12 dosyayı bırakır: `train_FD00{1..4}.txt`, `test_FD00{1..4}.txt`,
  `RUL_FD00{1..4}.txt` (+ readme). Komut idempotent: dosyalar varsa yeniden indirmez.
- İlk indirmeden sonra zip'in SHA-256 özeti repoya (ör. `data.sha256` veya Makefile içinde)
  yazılır; sonraki indirmelerde doğrulanır.
- İndirme ve açma mantığı Python'da (`rul.data.download`), Makefile yalnızca çağırır.

### Paket yapısı (yeni)

```text
src/rul/data/
  __init__.py
  cmapss.py      # şema ve okuma
  download.py    # indirme + açma + özet doğrulama
  config.py      # configs/preprocessing.toml okuyucu
configs/preprocessing.toml   # kullanıcının ön işleme kararları (Aşama 2 de okur)
src/rul/eda/
  __init__.py
  stats.py       # saf hesaplar (DataFrame → DataFrame/Series); testli
  plots.py       # matplotlib Figure döndüren çizim fonksiyonları
  figures.py     # `python -m rul.eda.figures`: veri kartı grafiklerini docs/figures/ altına yazar
notebooks/01_eda.ipynb
docs/data_card.md
docs/figures/*.png
```

- **Şema tek yerde:** `cmapss.py` içinde `COLUMNS = ["unit", "cycle", "setting_1".."setting_3",
  "s_1".."s_21"]` ve `SUBSETS = ("FD001", "FD002", "FD003", "FD004")`. Aşama 2'deki Spark Bronze
  kodu aynı sütun listesini kullanır.
- **Okuma fonksiyonları (pandas):** `load_train(subset)`, `load_test(subset)`,
  `load_test_rul(subset)`; dosyalar boşlukla ayrılmış, sondaki boş sütunlar atılır, tipler
  `unit`/`cycle` int, diğerleri float. Veri klasörü parametre ile verilebilir
  (varsayılan `data/raw/cmapss`).
- **stats.py** (örnek kapsam): sensör başına std/benzersiz değer sayısı ve "sabit" bayrağı
  (eşik builder'ın kararı, veri kartında yazılır); motor ömrü (`max(cycle)` motor başına);
  eğitim satırları için kalan döngü (`max_cycle - cycle`, EDA amaçlı, kırpılmamış);
  çalışma koşulu kümeleri (FD002/FD004 için `setting_1..3` üzerinde KMeans, k seçimi grafikle);
  koşula göre z-normalizasyon (EDA amaçlı, karşılaştırma grafiği için).
  Not: Silver'daki üretim RUL etiketi ve normalizasyon Aşama 2'de `src/rul/` içinde ayrıca
  yazılır; EDA yardımcıları bilinçli olarak basit tutulur.
- **plots.py:** her fonksiyon `matplotlib.figure.Figure` döndürür (dosyaya yazmaz); başlık,
  eksen etiketleri ve birimler Türkçe.

### Notebook (`notebooks/01_eda.ipynb`)

Bölümler; her biri grafik(ler) + "**Senin yorumun / kararın**" markdown hücresiyle biter:

1. Veriye genel bakış (satır/motor sayıları, eksik değer, tipler; alt kümeler tablosu)
2. Sensör dağılımları ve sabit sensörler (alt küme bazında)
3. Motor ömrü dağılımı (eğitim) + test motorlarının kesilme noktası (yalnızca betimleme)
4. Bozulma eğilimleri: sensör değeri ~ kalan döngü (örnek motorlar + ortalama eğri)
5. Çalışma koşullarının kümelenmesi (FD002/FD004; settings saçılım grafiği, küme sayısı)
6. Koşula göre normalizasyonun etkisi (önce/sonra, aynı sensör)
7. RUL üst sınırı gerekçesi (bozulmanın başladığı bölge; 125 gibi bir değerin veriyle tartışılması)
8. Karar özeti → veri kartına aktarılır

Notebook hücreleri yalnızca `rul.data` / `rul.eda` fonksiyonlarını çağırır.

### Kapsam: dört alt küme, kararlar gerektiğinde alt kümeye özel

Dört alt kümenin hepsi incelenir (PDF; Aşama 2 hattı da dördünde çalışacak). Grafikler alt
kümeleri yan yana panellerde gösterir; kullanıcı her bölüm için **tek yorum** yazar ve alt
kümeler arasındaki farkı orada tartışır. Kararlar, veri gerektiriyorsa alt kümeye özeldir
(ör. sabit sensör listesi FD001/FD003 ile FD002/FD004'te farklı olabilir), değilse ortaktır.
*(Claude'un kararı: iş yükünü 4 katına çıkarmadan farkları görünür kılar.)*

### Kararların saklanması: `configs/preprocessing.toml`

Kullanıcının notebook'ta verdiği sayısal/listesel kararlar (atılacak sensörler — alt küme
bazında, RUL üst sınırı, koşul küme sayısı k, sabit sensör eşiği) tek bir makine-okunur
dosyada tutulur: `configs/preprocessing.toml`. `rul.eda.figures` grafikleri bu değerlerle
çizer; Aşama 2 hattı da aynı dosyayı okur, böylece karar elle tekrar girilmez ve kayamaz.
Dosya özellik kodu değil, yapılandırmadır (CLAUDE.md kural 2 ile çelişmez). Okuyucu
`rul.data.config` içinde küçük, testli bir fonksiyondur (`tomllib`). Veri kartının karar
tablosu bu dosyaya bağlantı verir. *(Claude'un kararı.)*

Sonuç olarak `figures.py`, kullanıcı ilgili bölümün kararını verdikten sonra tamamlanır;
kararı gerektirmeyen grafikler (dağılımlar, ömür, kümeler) önce üretilebilir.

### Grafik dosyaları

`docs/figures/*.png` commit'lenir (GitHub'da veri kartı grafiklerle görünür). Boyut:
150 dpi, dosya başına hedef < 300 KB (`check-added-large-files` sınırı 500 KB).
CI'da veri olmadığından güncellik otomatik denetlenmez; PR kontrol listesinde "`make figures`
çalıştırıldı, `git status` temiz" maddesi bulunur. *(Claude'un kararı.)*

### Veri kartı (`docs/data_card.md`)

**Yazım paylaşımı:** betimleyici bölümler (veri setinin tanımı, atıf, alt küme tablosu,
sütun şeması, bilinen sınırlamalar) Claude tarafından yazılır ve kullanıcı gözden geçirir;
**bulgular, yorumlar ve kararlar kullanıcı tarafından** notebook'tan aktarılır, Claude
inceler.

Bölümler: veri setinin tanımı ve atfı · alt küme tablosu · sütun şeması · bilinen sınırlamalar ·
her konu için bulgu (grafik + kullanıcının yorumu) · **Aşama 2 karar tablosu**
(karar | gerekçe | grafik | alt küme). Grafikler `docs/figures/` altındaki PNG'lere bağlanır.

### Araçlar ve bağımlılıklar

- Eklenecek: `matplotlib`, `scikit-learn` (KMeans), `jupyterlab` veya `ipykernel`
  (VS Code için ipykernel yeterli), `nbstripout`.
- pre-commit'e `nbstripout` kancası: notebook çıktıları commit öncesi silinir.
- `make figures`: `uv run python -m rul.eda.figures`; `make data`: indirme.

### Testler

- `tests/test_cmapss.py`: geçici klasöre yazılmış küçük sentetik C-MAPSS biçimli dosyalarla
  okuma (sütun sayısı, tipler, sondaki boş sütunlar).
- `tests/test_eda_stats.py`: sabit sensör tespiti, motor ömrü, kalan döngü, koşula göre
  normalizasyon (bilinen girdi → bilinen çıktı).
- Çizim fonksiyonları için duman testi (Figure dönüyor, hata yok; `Agg` arka ucu).
- İndirme: ağ gerektirmeyen birim testi (yerel zip ile açma ve özet doğrulama).

## Çalışma düzeni

Issue → `asama-1-eda` dalı → PR. Görev sırası (plan ayrıntılandıracak): veri indirme → okuma +
testler → istatistik/çizim fonksiyonları → notebook iskeleti (bölüm bölüm) → **kullanıcı her
bölümün yorumunu yazar, Claude inceler** → veri kartı → `make figures` → PR, CI, `/code-review`.

## Builder'a bırakılanlar

- Sabit sensör eşiği, KMeans'te k seçimi yöntemi (dirsek/siluet), grafik stili (dataviz becerisi).
- SHA-256 özetinin nerede tutulacağı.
- `matplotlib`/`scikit-learn`'ün ana bağımlılık mı yoksa ayrı bir `eda` grubu mu olacağı
  (CI'da mypy'nin `src/rul/eda`'yı denetleyebilmesi şartıyla).
