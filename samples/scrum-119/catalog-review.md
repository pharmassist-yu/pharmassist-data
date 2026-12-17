# SCRUM-133 katalog incelemesi

Kapsam, SCRUM-119 veri setindeki 20 üründür. S06 kapsam kararı için ertelendi. S12, S10 ürününün eski belge sürümüdür. S01–S22 arasındaki kimlikleri yeniden numaralandırmayın.

```powershell
python source/p13b_extraction/catalog_review_queue.py --pdf-dir samples/pdf > catalog-review-queue.local.json
```

Kuyruk kaynak kayıtlarındaki URL, belge tarihi, erişim tarihi ve özeti saklar. Yerel PDF varsa SHA-256 karşılaştırması yapar. Yerel belge eksikliği veya uyuşmazlık inceleme gerektirir. SHA-256 eşleşmesi kayıt ile dosya arasındaki bağı doğrular. PDF'lerin yeniden dağıtım koşulları netleşene kadar yalnızca referansları paylaşın.

TİTCK ile iletişime geçecek proje veri sahibi için talep metni:

> Üniversite bitirme projemiz PharmAssist kapsamında ekli listedeki 20 ürüne ait KÜB ve KT belgelerinin kontrollü biçimde indirilip yerelde saklanması, ürün kimliği ve bileşiminin doğrulanması, etken ve yardımcı madde adları ile miktarlarının kaynak atfıyla uygulama veritabanında kullanılması için geçerli koşulları bildirmenizi rica ederiz. Belgelerden kısa kaynak alıntılarının ekip içi inceleme paketinde saklanması ve türetilmiş alanların açık kaynak depoda veya uygulama API'sinde yayımlanması ayrı ayrı mümkün müdür? İzin, atıf, saklama süresi ve istek sıklığı koşullarını belirtmenizi rica ederiz.

Erişim ve kullanım koşulları belirlendiğinde mevcut P-13b indiricisi ile KÜB/KT çiftleri edinilir ve çıkarıcı çalıştırılır. Ek altı ürünün URL'leri `new_source_documents.csv` içindedir. İnceleyen kişi her ürün için ad, güç, form, KÜB 2 ve 6.1 ile KT bileşimini karşılaştırır. Kaynak sayfası, miktar ve birim, tuz/hidrat ifadesi, normalleştirilmiş ad ve çözülemeyen farklar kaydedilir. Boş veya okunamayan bölüm tekrar incelemeye kalır. Bağımsız inceleyen kişi onay tarihini ve kararını kaydeder. Yalnızca onaylanan satırlar kontrollü backend içe aktarma aracına verilir.

For supported-sample retrieval after the access and usage review, run the downloader with the original manifest, then run it again with `--manifest samples/scrum-119/new_source_documents.csv`. Both commands use the same cache. The downloader stores retrieval time and SHA-256 alongside each completed download. Extract both manifests into separate local output folders with `kub_extract.py --manifest PATH --pdf-dir samples/pdf --out LOCAL_DIR`. The extractor records the 1-based PDF page of each detected KÜB section heading. Review output remains PENDING_REVIEW.
