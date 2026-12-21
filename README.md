# GeoFire-DSS 5.1

**CBS Tabanlı Dinamik Yangın Risk Analizi ve Kaynak Optimizasyon Karar Destek Sistemi**

Beytullah Hurmanlı · Dokuz Eylül Üniversitesi · Yönetim Bilişim Sistemleri · YBS 3015

## Başlatma

Windows üzerinde Git ve Python 3.12 veya daha yeni bir sürüm gerekir. İlk kurulum için PowerShell'de şu komutları çalıştırın.

```powershell
git clone https://github.com/Hurmanl/GeoFire-DSS.git "$HOME\GeoFire-GitHub"
& "$HOME\GeoFire-GitHub\GitHub_Baslat.cmd"
```

Sonraki açılışlarda **GitHub_Baslat.cmd** dosyasına çift tıklayın. Bu dosya GitHub'daki main dalını denetler. Yalnız **E** ile onay verdiğinizde yeni sürüme geçer. **H** ile mevcut sürümü açar. Yerel kod değişiklikleri veya farklı bir dal varsa güncellemeyi atlar. GitHub kontrolü olmadan çalışmak için **Turkiye_Baslat.cmd** dosyasını açın. Sunucuyu kapatmak için terminalde Ctrl+C kullanın.

İlk kurulumda internet gerekir. Ayarlarınızı yalnızca yerel `.streamlit/secrets.toml` içinde tutun. Git ile sürüm güncellemek MySQL tablolarınızı değiştirmez.

Alternatif olarak proje dizininde bir sanal ortam açıp aşağıdaki komutları çalıştırın.

```shell
python -m pip install -r requirements.txt
python kontrol.py
python -m streamlit run GeoFire_TR.py --server.port 8504 --server.address 127.0.0.1
```

[Arayüz](http://127.0.0.1:8504) · [Kurulum ve sunum provası](KURULUM.txt) · [ER diyagramı](GeoFire_ER.pdf)

## Karar soruları

- Genel Bakış, 81 merkezdeki puanları ve seçilen il merkezinin 6–12 aylık geçmişini gösterir. Uzun dönem görünümü bir tahmin değildir.
- Genel Bakış’taki risk haritasında düşük (0–24,99), orta (25–49,99) ve yüksek (50–100) risk sınıflarını seçebilir, bir il veya ilçe merkezine odaklanabilirsiniz. Bu filtreler yalnızca haritayı etkiler.
- Kaynak Optimizasyonu, planlanabilir kapasiteyi ve hedef dağılımı karşılaştırır. Türkiye görünümünde kapasite OGM'nin 2026 toplamları (1.953 arazöz, 28.065 personel) ile, ilçe görünümünde bu toplamın ile düşen model payı ile başlar. İl envanteri resmî olarak yayımlanmadığından merkezlerdeki hazır sayılar boş gelir. Hazır kaynaklar girilirse merkezdeki hedef açığını hesaplar. Yaz ve kış karşılaştırması ile yerel geçmiş kararın bağlamını açıklar.
- Senaryo Analizi üç adımdır: senaryoyu seçin, sonucu tek cümlelik özet ve üç kartta görün, ardından riski en çok değişen 10 merkezi ve kaynak kaymasını inceleyin. Hazır senaryolar geçmişte yaşanmış saatlerin gerçek ERA5 kaydıdır (Open-Meteo arşivi): 28 Temmuz 2021 12.00 (Manavgat yangınının başladığı saat), 30 Temmuz 2026 14.00 (rüzgârlı yangın dalgası), bir yıl önce bugün 14.00 veya seçtiğiniz gün ve saat. Bu kayıtlar internet gerektirir. **Elle değişim** varsayımsaldır. Kayıtta geçmiş senaryoların dört değeri merkezlerdeki ortalama farktır.
- Kayıtlı Planlar, kaydettiğiniz dağılım ve senaryoları canlı hava verisine ihtiyaç duymadan açar. Merkezleri risk puanı, araç veya personel sayısına göre inceleyebilir ve CSV indirebilirsiniz.
- Yıllara Göre Analiz, OGM toplamlarını, il verisini ve aylık ERA5 göstergelerini ayrı işler.
- Raporlar, dört sayfalık Excel çalışma kitabını ve ER diyagramını sunar. Senaryo ve tarihsel karşılaştırmalar kendi sayfalarından CSV olarak indirilebilir. Kaynak dağılımı Excel raporunda ve Kayıtlı Planlar ekranında bulunur.

## Stratejik Karar Merkezi

Bu sayfa yalnızca arşivi ve seçilen Türkiye planını okur. İlçe seçiminden bağımsızdır. Ek kurulum veya şema değişikliği gerekmez.

- **Önleme** ekranında 2022–2024 il kayıtlarının yıllık ortalaması ve her iki geçişte de artan illerin mutlak artışı ayrı sıralanır. Dört ilin üç yıllık olay dizisi eksiktir. Eksik değerler sıfıra çevrilmez. Yangın nedenleri il bazında bilinmediğinden bu liste yerel incelemeye öncelik verir. Mevsim grafiği 2023–2025 il merkezi puanlarının aylık ortalamasıdır.
- **Örnek senaryo** ulusal kayıt yoksa veya MySQL okunamıyorsa otomatik açılır. Kayıtlı planlar varsa Türkiye planı listesinden de seçilebilir. OGM'nin 2026 yangın sezonu Türkiye toplamları (1.953 arazöz, 28.065 personel) iki gerçek dönemin ERA5 aylık ortalama risk puanlarına göre dağıtılır: Kasım 2026 (son tam ay) ve Temmuz 2026 (sezon zirvesi). Toplamlar Tarım ve Orman Bakanlığı açıklamasından alınmıştır. İl sayıları resmî dağılım değil, model önerisidir. Örnek il envanteri içermez ve veritabanına yazılmaz.
- **Kaynak açıkları** ekranı için Kaynak Optimizasyonu'nda Türkiye genelinde hazır araç ve personel sayılarını girip planı kaydedin. Açık, kayıtlı hedef ile hazır sayı arasındaki pozitif farktır. Senaryoda, aynı envanter üzerinden ilk hedefe göre açığın ne kadar büyüdüğü de gösterilir. Envanter ve dağılımlar ayrı planlar arasında birleştirilmez.
- **Dört bölge** ekranında seçilen kaynak ile üç yıllık olay verisi birlikte bulunan iller karşılaştırılır. İki eksen de karşılaştırılan illerin medyanında ayrılır. Eşitlik alt gruptadır. Geçici girişler yalnızca bu ekran içindir. Gerçek filo konumu, ihtiyaç veya aktarılabilir kapasite bu grafikten tek başına belirlenemez.

Çevrimdışı kontroller için `python -m unittest test_strateji` ve `python kontrol.py` çalıştırın.

## Plan kaydı için MySQL 8.4

Bu adım yerel MySQL sunucusunda `mysql_kur.py` ile kurulmuş **geofire_dss** arşivini kullanır. İlk kurulumda uygulama bağımlılıklarını yükledikten sonra proje klasöründe `.\.venv\Scripts\python.exe mysql_kur.py` çalıştırın. Arşiv zaten kuruluysa tekrar içe aktarmayın. GeoFire'ı kapatıp PowerShell'de şu komutları çalıştırın.

```powershell
Set-Location "$HOME\GeoFire-GitHub"
git pull --ff-only origin main
.\.venv\Scripts\python.exe plan_kur.py
```

MySQL root parolasını yalnızca yerel isteme girin. Komut arşiv sayılarını ve [Planlar.sql](Planlar.sql) dosyasını kontrol eder, dört tablo ekler. Mevcut yerel `geofire_okur` hesabına sadece bu dört tabloda SELECT ve INSERT verir. Arşivin okuma izinleri değişmez. Kurulum sonunda dört tabloya yapılan deneme yazımı geri alınır. Otomatik kayıt numaralarında boşluk olabilir. Kurulum yeniden çalıştırılabilir. Yalnızca testi tekrarlamak için `.\.venv\Scripts\python.exe plan_kur.py --test` kullanın.

**BAŞARILI** mesajından sonra `.\Turkiye_Baslat.cmd` ile uygulamayı açın. phpMyAdmin'de **geofire_dss → Tasarımcı** bölümünü yenileyin. Gerçek veri tabloları ve tetikleyicilerle birlikte tam kurulumda 14 tablo, 13 dış anahtar ve 2 tetikleyici bulunur.

| Tablo | Bir satırın anlamı |
|---|---|
| planlar | Bir hesaplamanın adı, kapsamı, toplam araç ve personeli, hava verisi kaynağı ve kayıt zamanı |
| senaryolar | Bir senaryonun şablonu ve dört meteorolojik değişimi |
| optimizasyon_sonuclari | Bir planın tek merkezdeki ilk hava değerleri, önceliği, ilk ve son risk puanları ile kaynak önerileri |
| kaynak_envanteri | O planda bir merkez için girilen hazır araç veya personel sayıları |

**Kaynak Optimizasyonu** ekranında toplam kapasiteyi girin. Merkez seçerek bilinen hazır sayıları yazın ve **Planı kaydet** düğmesine basın. Hazır sayılar aynı oturum ve aynı merkez seçimi için taslakta kalır. Boş alan bilinmeyen değerdir, sıfır ise o kaynağın bulunmadığını belirtir. Hazır sayılar, planlanabilir toplamın içinde kabul edilir. Bir merkezdeki açık, önerinin hazır sayıyı aşan kısmıdır.

**Senaryo Analizi** ekranında parametreleri düzenleyip **Senaryoyu kaydet** düğmesine basın. **Raporlar** ekranından mevcut koşulların dağılımını da kaydedebilirsiniz. Uygulama yalnızca kayıt düğmesiyle yazar. Aynı ad, girdiler ve sonuçlarla tekrar gönderilen kayıt çoğaltılmaz. Planlar ortak yerel veritabanında saklanır. Bilgisayarınızdaki kayıtlar GitHub'a gönderilmez.

## Gerçek kaynaklı ek tablolar

Plan tablolarından sonra `.\.venv\Scripts\python.exe gercek_kur.py` çalıştırın. Komut [Gercek_Veri.sql](Gercek_Veri.sql) dosyasını denetler, üç tablo ekler ve `geofire_okur` hesabına yalnızca okuma izni verir. Arşiv ve plan tablolarına dokunmaz. Tekrar çalıştırılabilir. Kayıtlar `veri/` klasöründeki CSV dosyalarıyla birebir karşılaştırılır. Yalnızca denetim için `--test` kullanın.

| Tablo | Kayıt | Anlam ve kaynak |
|---|---:|---|
| ulusal_kapasite | 4 | 2026 arazöz (1.953), ilk müdahale aracı (2.766), iş makinesi (878) ve personel (28.065) · Tarım ve Orman Bakanı açıklaması |
| senaryo_gunu | 2 | Hazır senaryo saatleri: 28.07.2021 12.00 Manavgat yangını (Başsavcılık açıklaması), 30.07.2026 14.00 rüzgârlı yangın dalgası (TRT Haber) |
| ornek_hava | 81 | Çevrimdışı yedek olarak kullanılan 19.12.2026 00.45 TSİ Open-Meteo kaydı, il başına |

Uygulama kapasite toplamlarını ve senaryo günlerini aynı CSV dosyalarından okur. `python kontrol.py` CSV, SQL ve uygulama değerlerinin eşleştiğini denetler.

## Tetikleyiciler (trigger)

`gercek_kur.py` sonrasında `.\.venv\Scripts\python.exe tetikleyici_kur.py` çalıştırın. [Tetikleyici.sql](Tetikleyici.sql) phpMyAdmin SQL sekmesinde de çalışır.

| Tetikleyici | Ne zaman | Ne yapar |
|---|---|---|
| planlar_kapasite_kontrol | `planlar` BEFORE INSERT | Toplam araç veya personel, `ulusal_kapasite` tablosundaki en güncel Türkiye toplamını (1.953 arazöz, 28.065 personel) aşarsa kaydı reddeder. CHECK kısıtı başka tabloya bakamadığı için kural tetikleyiciyle yazıldı. |
| planlar_gunluk | `planlar` AFTER INSERT | Her yeni planı kaydeden hesap, kapsam, toplamlar ve veritabanı saatiyle `plan_gunlugu` tablosuna yazar. Uygulama hesabının bu tabloya yazma izni yoktur, günlük yalnızca tetikleyiciyle oluşur. |

Kurulum, uygulama hesabıyla 1.954 araçlı bir planın reddedildiğini ve normal bir planın günlüğe yazıldığını dener, sonra denemeyi geri alır. Kaydetme formu kuralı gösterir. Reddedilen planda uygulama Türkçe uyarı verir. Kayıtlı Planlar ekranı günlük satırını gösterir.

## Salt okunur arşiv ve veri sözlüğü

Alternatif olarak yalnızca arşiv için [GeoFire.sql](GeoFire.sql) bir kez phpMyAdmin üzerinden içe aktarılabilir. `.streamlit/ornek.toml` dosyasını `.streamlit/secrets.toml` adıyla kopyalayarak bağlantıyı yapılandırın. Yalnız SELECT izni yeterlidir. Parolayı paylaşmayın. MySQL/MariaDB kullanıldığında altı arşiv tablosu buradan okunur. Yerel CSV yedeği ile aynı şema kullanılır. Uygulama arşive veri yazmaz.

| Tablo | Kayıt | Anlam |
|---|---:|---|
| kaynak | 7 | Veri yayını ve URL |
| il | 81 | İBBS kodu, adı ve merkez koordinatları |
| aylik_risk | 3.807 | İl ve ay başına ortalama puan, toplam saat ve ≥50 puanlı saat |
| il_yangin | 324 | 2021–2024 döneminde il ve yıl başına olay sayısı ve hektar |
| neden | 4 | Ulusal OGM neden grupları |
| turkiye_yangin | 20 | 2021–2025 döneminde yıl ve neden başına olay sayısı ve hektar |

## Veri üretimi ve sınırlar

- [OGM](https://www.ogm.gov.tr/tr/e-kutuphane/resmi-istatistikler) il tabloları yıllık yayınlardaki iki sütun grubunun il koduna göre birleştirilmesiyle oluşturuldu. Kısa çizgiler eksik değerdir. Ulusal seri OGM 2025 faaliyet raporunun 16 ve 17. tablolarına dayanır. İndirme adresleri [kaynak.csv](veri/kaynak.csv) içindedir.
- [Open-Meteo, ERA5](https://open-meteo.com/en/docs/historical-weather-api) verisinden 01.01.2023–30.11.2026 tarihleri arasında Europe/Istanbul saat diliminde her il merkezine ait 34.320 kayıt işlendi. Saatlik sıcaklık, bağıl nem, rüzgâr hızı ve yağış `risk_hesapla` fonksiyonuna gönderildi. Aylık tablodaki puan, iki ondalığa yuvarlanan saatlik skorların dört ondalıklı ortalamasıdır. Yüksek payı = 100 × yüksek puanlı saat sayısı / toplam saat. Dönemlere kendi takvim saatleriyle bakılır. Yaz ve kış karşılaştırması 2023–2025 takvim yıllarındaki haziran–ağustos ile aralık, ocak ve şubat aylarına dayanır.
- [Open-Meteo](https://open-meteo.com/en/docs) model çıktıları istasyon gözlemi sayılmaz. Güncel ve saatlik yağışın zaman aralıkları farklı olabilir. Sabit örneğin kaynağı 19.12.2026 saat 00.45 TSİ tarihli ulusal uygulama dışa aktarımıdır. Veriler Open-Meteo atfıyla kullanılmıştır. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- [Türkiye API](https://turkiyeapi.dev/api/v1/provinces), [GeoNames TR](https://download.geonames.org/export/dump/TR.zip) (CC BY 4.0, ad eşleştirmesi ve koordinat yuvarlama), [OpenStreetMap katkıcıları](https://www.openstreetmap.org/copyright). İzmir pilotundaki 10 nokta korunmuştur. Merkez noktaları il ve ilçe sınırlarını göstermez.
- Puanlar deneysel göstergelerdir. Geçmiş olay sayısı ve mevsim bilgisi bugünkü puana eklenmez. Başlangıç kapasitesi ulusal toplamdır. Bakım, izin ve rezervleri düşüp gerçek kullanılabilir envanteri girin. Model tüm kapasiteyi dağıtır, personel ve aracı bağımsız çözer. Yol süresi, ekip bileşimi, istasyon, rezerv ve maliyet kısıtları dahil değildir. Sonuçlar resmî uyarı veya otomatik sevk planı olarak kullanılmamalıdır.
