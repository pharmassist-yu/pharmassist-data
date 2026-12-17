# SCRUM-133 katalog incelemesi

Kapsam, SCRUM-119 veri setindeki 20 üründür. S06 kapsam kararı için ertelendi. S12, S10 ürününün eski belge sürümüdür. S01–S22 arasındaki kimlikleri yeniden numaralandırmayın.

```powershell
python source/p13b_extraction/catalog_review_queue.py --pdf-dir samples/pdf | Set-Content -Encoding utf8 catalog-review-queue.local.json
```

Kuyruk kaynak kayıtlarındaki URL, belge tarihi, erişim tarihi ve özeti saklar. Yerel PDF varsa SHA-256 karşılaştırması yapar. Yerel belge eksikliği veya uyuşmazlık inceleme gerektirir. SHA-256 eşleşmesi kayıt ile dosya arasındaki bağı doğrular. PDF'lerin yeniden dağıtım koşulları netleşene kadar yalnızca referansları paylaşın.

[20 ürünlük kaynak listesi](titck-supported-products.csv) resmî KÜB ve KT belge adreslerini içerir.

Yerel inceleme için mevcut P-13b indiricisi ile herkese açık KÜB/KT çiftleri edinilir ve çıkarıcı çalıştırılır. Ek altı ürünün URL'leri `new_source_documents.csv` içindedir. İnceleyen kişi her ürün için ad, güç, form, KÜB 2 ve 6.1 ile KT bileşimini karşılaştırır. Kaynak sayfası, miktar ve birim, tuz/hidrat ifadesi, normalleştirilmiş ad ve çözülemeyen farklar kaydedilir. Boş veya okunamayan bölüm tekrar incelemeye kalır. Bağımsız inceleyen kişi onay tarihini ve kararını kaydeder. Yalnızca onaylanan satırlar kontrollü backend içe aktarma aracına verilir.

Yerel incelemede yalnızca desteklenen 20 ürün işlenir. Depo kökünden çalıştırın.

```powershell
python source/p13b_extraction/catalog_review_queue.py --pdf-dir samples/pdf --download-manifest | Set-Content -Encoding utf8 catalog-manifest.local.csv
python source/p13b_extraction/download_samples.py --manifest catalog-manifest.local.csv
python source/p13b_extraction/kub_extract.py --manifest catalog-manifest.local.csv --pdf-dir samples/pdf --out catalog-extraction.local
```

İndirici her tamamlanan PDF için yerel alım zamanını ve SHA-256 özetini yazar. Çıkarıcı algılanan KÜB bölüm başlığının 1 tabanlı PDF sayfasını kaydeder. Çıkarım PENDING_REVIEW durumunda kalır.

## Kaynak çapraz kontrolü

17 Aralık 2026 tarihinde S01 PAROL 500 mg tablet için resmî KÜB ve KT çevrimiçi görüntülendi. KÜB sayfa 1 bölüm 1–3 ve KT sayfa 1 ürün adı, form ve tablet başına 500 mg parasetamol bilgisinde uyumlu. KÜB sayfa 9 bölüm 6.1 ile KT sayfa 1 aynı dört yardımcı maddeyi listeliyor. Bu kayıt, belge içeriğinin çapraz kontrolüdür. Yerel dosya özetleri SCRUM-119 kayıtlarıyla eşleşti. Bağımsız bileşim onayı bekliyor.

- [S01 KÜB](https://titck.gov.tr/storage/Archive/2020/kubKtAttachments/T%C4%B0TCK%20Onayl%C4%B1%20K%C3%9CB%20PAROL%20500%20MG%20TB.pdf_db56edeb-d5f3-43be-8604-4770b34cc62f.pdf)
- [S01 KT](https://titck.gov.tr/storage/Archive/2020/kubKtAttachments/T%C4%B0TCK%20Onayl%C4%B1%20KT%20PAROL%20500%20MG%20TB.pdf_7ba04d1d-47e3-4e69-9fbc-440eff063819.pdf)

### S07 ve S08 varyant kontrolü

S08 için resmî KÜB sayfa 1, bölüm 1–3 ve KT sayfa 1 ürün adında, film kaplı tablet formunda ve 875 mg/125 mg bileşiminde uyumlu. KT dosya adında 825 geçmesine rağmen belge başlığı ve miktarlar S08 ile eşleşiyor. KÜB sayfa 15 bölüm 6.1 ve KT sayfa 1 yardımcı madde listeleri de eşleşiyor. Kayıt bağımsız onay bekliyor.

- [S08 KÜB](https://titck.gov.tr/storage/Archive/2024/kubKtAttachments/TTCKOnaylKBAUGMENTN875MG_25_12_2024.pdf#page=15)
- [S08 KT](https://titck.gov.tr/storage/Archive/2024/kubKtAttachments/TTCKOnaylKTAUGMENTN825_25_12_2024.pdf#page=1)

S07 için kayıtlı adreslerin içeriği ilk denemede alınamadı. TİTCK arama dizini aynı belge yollarını kurumun www adresinde döndürdü. KÜB sayfa 1 ve KT sayfa 1, 500 mg/125 mg gücü ve film kaplı tablet formunda uyumlu. KÜB sayfa 16 bölüm 6.1 kaplama bileşeninde dimetikon 500 yazarken KT sayfa 1 genel adı kullanıyor. Ayrıca KÜB bölüm 2, S07 ve S08 için sodyum nişasta glikolat miktarını farklı bildiriyor. İncelemede bu ürün farkları ve kaynak terminolojisi korunmalı. www adresindeki dosyaların kayıtlı SHA-256 özetleriyle eşleşmesi ve bağımsız onay bekliyor.

- [S07 KÜB](https://www.titck.gov.tr/storage/Archive/2024/kubKtAttachments/TTCKOnaylKBAUGMENTN500_25_12_2024.pdf#page=16)
- [S07 KT](https://www.titck.gov.tr/storage/Archive/2024/kubKtAttachments/TTCKOnaylKTAUGMENTN500_25_12_2024.pdf#page=1)

### S02 ve S03 form ve kombinasyon kontrolü

S02 oral süspansiyonun ürün kimliği ve 5 mL başına 120 mg parasetamol bilgisi KÜB sayfa 1 ve KT sayfa 1 ile uyumlu. KÜB sayfa 12 bölüm 6.1 ile KT sayfa 1 aynı 10 yardımcı maddeyi listeliyor. Süspansiyon bileşimi tablet kayıtlarına taşınmadı.

- [S02 KÜB](https://www.titck.gov.tr/storage/Archive/2026/kubKtAttachments/TTCKOnaylKBPAROLSSP_16_07_2026.pdf#page=12)
- [S02 KT](https://www.titck.gov.tr/storage/Archive/2026/kubKtAttachments/TTCKOnaylKTPAROLSSP_16_07_2026.pdf#page=1)

S03 PAROL PLUS tabletin üç etken maddesi ve 250/150/50 mg miktarları iki belgenin ilk sayfasında uyumlu. KÜB sayfa 20 bölüm 6.1, povidon derecesini ve etil alkolün üretim sırasında buharlaştığını belirtir. KT sayfa 1 genel povidon ve etil alkol adlarını verir. Son üründeki etil alkol durumu ve normalleştirilmiş kayıt bağımsız incelemeye bırakıldı.

- [S03 KÜB](https://www.titck.gov.tr/storage/Archive/2026/kubKtAttachments/TTCKOnaylKBPAROLPLUSTB_000c47f6-e368-4446-95d6-340cf8fbdfe4.pdf#page=20)
- [S03 KT](https://www.titck.gov.tr/storage/Archive/2026/kubKtAttachments/TTCKOnaylKTPAROLPLUSTB_18fbf98b-f02f-457d-814f-71f25acc5f4a.pdf#page=1)

## İnceleme paketi

PDF, indirme makbuzu, çıkarım ve SCRUM-119 belge özetlerini karşılaştırıp uzman inceleme tablolarını oluşturmak için:

    python source/p13b_extraction/prepare_catalog_review.py --fixtures samples/scrum-119 --pdf-dir samples/pdf --extraction catalog-extraction.local --output samples/pdf/catalog-review

Etken madde karşılaştırması ad, miktar ve birimi kapsar. Miktar bazını, tuz/hidrat bilgisini ve KT uyumunu inceleyen kişi doğrular. Yardımcı madde standart adı ve üst terimi inceleme öncesinde boş kalır. Uzman, kaynak satırını ve kararını ürün bazında kaydeder. Ham PDF ve aday paket Git dışında saklanır.

### Yerel çıkarım karşılaştırması

SCRUM-119 ile aynı 20 ürün ve 40 belge özeti doğrulandı. Ürün başına etken madde adı, miktarı ve birimi, üç ayrıştırma düzeltmesinden sonra 20 kayıtta da SCRUM-119 ile eşleşti. 175 yardımcı madde adayının 157'si KT çıkarımında doğrudan metin eşleşmesi verdi. Aşağıdaki 18 satır bağımsız incelemeye yönlendirildi.

| Örnek | Satır | İnceleme notu |
| --- | ---: | --- |
| S02 | 1 | Yardımcı madde adı KT'de satır sonundan bölünüyor. |
| S03 | 2 | KÜB povidon derecesini ve etil alkol için üretim açıklamasını belirtiyor. Bunları ayrı kaynak bilgisi olarak koruyun. |
| S10 | 2 | Sorbitol için KÜB ek nitelik veriyor. Boya adındaki boşluk farkı gözden geçirilmeli. |
| S13, S14 | 2 | Laktozun kaynağı iki belgede farklı ifadelerle belirtiliyor. Ürün farkları korunmalı. |
| S16 | 7 | Kelime sırası, yazım ve kaplama bileşeninin derecesi farklılıkları var. |
| S19 | 1 | E kodu KÜB satırında var. |
| S21 | 2 | Belgeler farklı terminoloji kullanıyor. Standart ad eşlemesi incelemede karara bağlanmalı. |
| S22 | 1 | pH ayarı açıklamasının sözcük sırası farklı. |

Metin eşleşmesi, farmasötik eşdeğerlik veya bağımsız onay anlamına gelmez. Uzman kararı için üretilen CSV'de kimlik, kaynak ve sayfa korunur. Test amaçlı dry-run dosyası bütün adayları PENDING_REVIEW olarak taşıdığından backend aracı dosyayı reddeder. Bu kontrol yeni bileşenler için DB yazımı yapmaz.

Bağımsız inceleme tamamlandığında aynı hazırlama komutuna --reviewed-csv yolunu ekleyin. Bütün adayların kararı, inceleyen ve tarihi girilmiş olmalı. Araç kaynak kimliği, özet ve metin alanlarında değişiklik kabul etmez. Onaylanan satırların standart adları da doldurulmalıdır. Geçerli incelemeden sonra excipient-reviewed-import.csv üretilir. Mevcut inceleme ve dışa aktarım dosyalarının üzerine yazılmaz.
