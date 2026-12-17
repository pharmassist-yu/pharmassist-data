# SCRUM-133 katalog incelemesi

Kapsam, SCRUM-119 veri setindeki 20 üründür. S06 kapsam kararı için ertelendi. S12, S10 ürününün eski belge sürümüdür. S01–S22 arasındaki kimlikleri yeniden numaralandırmayın.

```powershell
python source/p13b_extraction/catalog_review_queue.py --pdf-dir samples/pdf | Set-Content -Encoding utf8 catalog-review-queue.local.json
```

Kuyruk kaynak kayıtlarındaki URL, belge tarihi, erişim tarihi ve özeti saklar. Yerel PDF varsa SHA-256 karşılaştırması yapar. Yerel belge eksikliği veya uyuşmazlık inceleme gerektirir. SHA-256 eşleşmesi kayıt ile dosya arasındaki bağı doğrular. PDF'lerin yeniden dağıtım koşulları netleşene kadar yalnızca referansları paylaşın.

Proje veri sahibi talebe [20 ürünlük kaynak listesini](titck-supported-products.csv) ekleyebilir. TİTCK, bilgi edinme başvuruları için CİMER kanalını belirtir. [TİTCK iletişim sayfası](https://www.titck.gov.tr/iletisim)

Talep metni:

> Üniversite bitirme projemiz PharmAssist kapsamında ekli listedeki 20 ürüne ait KÜB ve KT belgelerinin kontrollü biçimde indirilip yerelde saklanması, ürün kimliği ve bileşiminin doğrulanması, etken ve yardımcı madde adları ile miktarlarının kaynak atfıyla uygulama veritabanında kullanılması için geçerli koşulları bildirmenizi rica ederiz. Belgelerden kısa kaynak alıntılarının ekip içi inceleme paketinde saklanması ve türetilmiş alanların açık kaynak depoda veya uygulama API'sinde yayımlanması ayrı ayrı mümkün müdür? İzin, atıf, saklama süresi ve istek sıklığı koşullarını belirtmenizi rica ederiz.

Erişim ve kullanım koşulları belirlendiğinde mevcut P-13b indiricisi ile KÜB/KT çiftleri edinilir ve çıkarıcı çalıştırılır. Ek altı ürünün URL'leri `new_source_documents.csv` içindedir. İnceleyen kişi her ürün için ad, güç, form, KÜB 2 ve 6.1 ile KT bileşimini karşılaştırır. Kaynak sayfası, miktar ve birim, tuz/hidrat ifadesi, normalleştirilmiş ad ve çözülemeyen farklar kaydedilir. Boş veya okunamayan bölüm tekrar incelemeye kalır. Bağımsız inceleyen kişi onay tarihini ve kararını kaydeder. Yalnızca onaylanan satırlar kontrollü backend içe aktarma aracına verilir.

Kaynak kullanım koşulları belirlendikten sonra yalnızca desteklenen 20 ürünü indirmek ve çıkarmak için depo kökünden çalıştırın.

```powershell
python source/p13b_extraction/catalog_review_queue.py --pdf-dir samples/pdf --download-manifest | Set-Content -Encoding utf8 catalog-manifest.local.csv
python source/p13b_extraction/download_samples.py --manifest catalog-manifest.local.csv
python source/p13b_extraction/kub_extract.py --manifest catalog-manifest.local.csv --pdf-dir samples/pdf --out catalog-extraction.local
```

İndirici her tamamlanan PDF için yerel alım zamanını ve SHA-256 özetini yazar. Çıkarıcı algılanan KÜB bölüm başlığının 1 tabanlı PDF sayfasını kaydeder. Çıkarım PENDING_REVIEW durumunda kalır.

## Kaynak çapraz kontrolü

17 Aralık 2026 tarihinde S01 PAROL 500 mg tablet için resmî KÜB ve KT çevrimiçi görüntülendi. KÜB sayfa 1 bölüm 1–3 ve KT sayfa 1 ürün adı, form ve tablet başına 500 mg parasetamol bilgisinde uyumlu. KÜB sayfa 9 bölüm 6.1 ile KT sayfa 1 aynı dört yardımcı maddeyi listeliyor. Bu kayıt, belge içeriğinin çapraz kontrolüdür. Yerel dosya özeti, yeniden kullanım ve bağımsız onay bekliyor.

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
