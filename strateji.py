"""İl geçmişi ile tek bir ulusal planın karşılaştırılması. Veritabanına yazmaz."""
import pandas as pd

YILLAR = [2022, 2023, 2024]
AYLAR = "Oca Şub Mar Nis May Haz Tem Ağu Eyl Eki Kas Ara".split()
# OGM 2026 yangın sezonu Türkiye toplamları (Tarım ve Orman Bakanlığı açıklaması).
# İl dağılımı resmî değildir. Örnekteki il sayıları model önerisidir.
ARAZOZ_2026 = 1953
PERSONEL_2026 = 28065
TOPLAM_KAYNAK = ("Tarım ve Orman Bakanlığı · OGM 2026 yangın sezonu: "
                 "1.953 arazöz, 28.065 yangınla mücadele personeli")

GRUPLAR = ["Takviyeyi değerlendir", "Kapasiteyi izle", "Hazırlığı kontrol et", "Destek olanağını incele"]


def gecmis(iller):
    d = iller[iller.yil.isin(YILLAR)]
    adet = d.pivot(index="il", columns="yil", values="adet").reindex(columns=YILLAR)
    alan = d.pivot(index="il", columns="yil", values="hektar").reindex(columns=YILLAR)
    out = adet.copy()
    out["ortalama"] = adet.mean(axis=1, skipna=False)
    out["artis"] = adet[2024] - adet[2022]
    out["surekli"] = (adet[2022] < adet[2023]) & (adet[2023] < adet[2024])
    out["ilk10"] = (adet.rank(ascending=False, method="min") <= 10).sum(axis=1)
    out["alan"] = alan.mean(axis=1, skipna=False)
    out["alan_artis"] = alan[2024] - alan[2023]
    out["seyrek_buyuk"] = (out.ortalama <= out.ortalama.median()) & (out.alan > out.alan.median())
    return out.sort_values("ortalama", ascending=False, kind="stable")


def aylik(aylar, il):
    m = aylar.loc[(aylar.il == il) & aylar.ay.dt.year.isin([2023, 2024, 2025])]
    if m.ay.dt.to_period("M").nunique() != 36 or len(m) != 36 or m.puan.isna().any():
        return None
    return m.groupby(m.ay.dt.month).puan.mean().sort_index()


def eslestir(hist, kayitlar):
    """İlçe kapsamı, plan karışması veya eksik sonuç varsa il toplamı gibi yorumlama."""
    rows = pd.DataFrame(kayitlar)
    if (rows.empty or rows.plan_id.nunique() != 1 or rows.il.duplicated().any()
            or set(rows.il) != set(hist.index) or not rows.merkez.eq(rows.il).all()):
        raise ValueError("Tek bir Türkiye planında her il için bir sonuç gerekli.")
    cols = [a + '_' + b for a in ('hazir','onerilen','ilk') for b in ('arac','personel')]
    return hist.join(rows.set_index('il')[cols].astype('Int64'), validate='1:1')


def karsilastir(data, tur):
    d = data.copy()
    d["hazir"] = d["hazir_" + tur]
    d["hedef"] = d["onerilen_" + tur]
    d["fark"] = d.hedef - d.hazir
    d["acik"] = d.fark.clip(lower=0)
    d["ilk_acik"] = (d["ilk_" + tur] - d.hazir).clip(lower=0)
    d["yeni_acik"] = (d.acik - d.ilk_acik).clip(lower=0)
    return d


def bolgeler(data, tur, *, ornek=False):
    kolon = ("ilk_" if ornek else "hazir_") + tur
    d = data.dropna(subset=["ortalama", kolon]).copy()
    d["miktar"] = d[kolon].astype(int)
    x, y = d.miktar.median(), d.ortalama.median()
    # Eşitlik alt gruptadır. Tek değerli eksende yapay ayrım oluşturulmaz.
    if d.miktar.nunique() > 1 and d.ortalama.nunique() > 1:
        d["grup"] = 2 * (d.ortalama <= y).astype(int) + (d.miktar > x).astype(int)
    return d, x, y


def ornek_dagilim(hava):
    """Arşiv ve 'Sıcak ve kuru hava' hedeflerini eşleştirir. Hazır stok üretmez."""
    from optimization import kaynak_optimizasyonu
    from risk_analysis import risk_hesapla
    from scenario_analysis import senaryo_analizi

    if len(hava) != 81 or hava.Ilce.nunique() != 81:
        raise ValueError("Arşivde 81 il merkezi gerekli.")
    ilk = kaynak_optimizasyonu(risk_hesapla(hava), ARAZOZ_2026, PERSONEL_2026).set_index("Ilce")
    son = senaryo_analizi(hava, 25, -50, 40, 0, ARAZOZ_2026, PERSONEL_2026).set_index("Ilce")
    sonuc = pd.DataFrame(index=ilk.index)
    for t, kolon in (("arac","Onerilen_Arac"),("personel","Onerilen_Personel")):
        sonuc["ilk_"+t] = ilk[kolon]
        sonuc["onerilen_"+t] = son[kolon]
    return sonuc
