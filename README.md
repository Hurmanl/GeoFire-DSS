# GeoFire-DSS

**CBS Tabanlı Dinamik Yangın Risk Analizi ve Kaynak Optimizasyon Karar Destek Sistemi**

Beytullah Hurmanlı · Dokuz Eylül Üniversitesi · Yönetim Bilişim Sistemleri · YBS 3015

GeoFire-DSS, Türkiye’nin 81 il merkezindeki meteorolojik koşulları karşılaştırır. Kullanıcı belirlediği araç ve personel kapasitesinin puanlara göre nasıl dağıldığını haritada inceleyebilir. İlçe detayına geçildiğinde dağılım seçili noktalar için yeniden hesaplanır.

## Kurulum

Python 3.12 veya daha yeni bir sürümle proje klasöründe PowerShell açın.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run GeoFire_TR.py --server.port 8504
```

[Uygulamayı açın](http://localhost:8504). Windows’ta sonraki açılışlar için Turkiye_Baslat.cmd kullanılabilir. Meteoroloji, arşiv ve harita hizmetleri internet bağlantısı gerektirir.

## Örnek inceleme

1. Risk haritasında il merkezlerinin puanlarını ve hava verilerini inceleyin.
2. Kaynak optimizasyonunda kapasite belirleyip önerilen dağılımı kontrol edin.
3. Senaryo analizinde sıcaklık veya nemi değiştirerek puan ve tahsis farklarını karşılaştırın.
4. Yıl karşılaştırmasında bir konum ve iki yıl seçin. Aynı takvim saatleri eşleştirilir ve 29 Şubat dışarıda bırakılır.
5. Güncel verileri Excel, senaryo sonuçlarını CSV olarak indirin.

## Model ve sınırlar

Sıcaklık, düşük nem, rüzgâr ve yağış azlığı için normalize edilen puanlara sırasıyla %35, %30, %25 ve %10 ağırlık verilir. SciPy MILP çözücüsü araç ve personel için ayrı ayrı çalışır. Kapasitenin tamamını dağıtırken oransal hedeflerden toplam mutlak sapmayı en aza indirir.

Bu akademik prototipte katsayılar deneyseldir. Puanlar yangın çıkma olasılığı veya resmî uyarı olarak yorumlanamaz. Merkez noktaları il yüzeyini temsil etmez. Önerilerde yol süresi ve ekip kısıtları bulunmaz. Saatlik eşik takibi ekran yenilendiğinde çalışır.

## Kaynaklar

- [Open-Meteo](https://open-meteo.com/) ve [ERA5 arşivi](https://open-meteo.com/en/docs/historical-weather-api)
- [Türkiye API](https://turkiyeapi.dev/api/v1/provinces) ile il merkezleri ve ilçe adları
- [GeoNames Türkiye](https://download.geonames.org/export/dump/TR.zip) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · İlçe merkezleri adlara göre eşleştirildi ve koordinatlar yuvarlandı. İzmir pilotundaki 10 nokta korundu.
- [OpenStreetMap katkıcıları](https://www.openstreetmap.org/copyright)
