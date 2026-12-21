"""İl geçmişi ile tek bir ulusal planın karşılaştırılması. Veritabanına yazmaz."""
from pathlib import Path

import pandas as pd

YILLAR = [2022, 2023, 2024]
AYLAR = "Oca Şub Mar Nis May Haz Tem Ağu Eyl Eki Kas Ara".split()
# OGM 2026 yangın sezonu Türkiye toplamları. Kaynak: veri/ulusal_kapasite.csv = MySQL ulusal_kapasite.
# İl dağılımı resmî değildir. Örnekteki il sayıları model önerisidir.
_KAPASITE = pd.read_csv(Path(__file__).resolve().parent / "veri" / "ulusal_kapasite.csv")
_KAPASITE = _KAPASITE[_KAPASITE.yil == 2026].set_index("kalem").adet.astype(int)
ARAZOZ_2026 = int(_KAPASITE["arazoz"])
PERSONEL_2026 = int(_KAPASITE["personel"])
TOPLAM_KAYNAK = ("Tarım ve Orman Bakanlığı · OGM 2026 yangın sezonu: "
                 f"{ARAZOZ_2026:_} arazöz, {PERSONEL_2026:_} yangınla mücadele personeli").replace("_", ".")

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


ILK_AY, SEZON_AY = "2026-11-01", "2026-07-01"
ILK_AD, SEZON_AD = "Kasım 2026", "Temmuz 2026"


def ornek_dagilim(aylar):
    """Gerçek ERA5 aylık ortalama puanlarıyla iki dağılım: son tam ay ve 2026 yangın sezonu.
    Kapasite OGM 2026 toplamıdır. Hazır stok üretmez."""
    from optimization import kaynak_optimizasyonu

    sonuc = None
    for onek, ay in (("ilk_", ILK_AY), ("onerilen_", SEZON_AY)):
        m = aylar.loc[aylar.ay == pd.Timestamp(ay), ["il", "puan"]]
        if len(m) != 81 or m.il.nunique() != 81 or m.puan.isna().any():
            raise ValueError("Arşivde 81 il için " + ay[:7] + " kaydı gerekli.")
        d = kaynak_optimizasyonu(m.rename(columns={"il": "Ilce", "puan": "Risk_Skoru"})
                                 .astype({"Risk_Skoru": float}), ARAZOZ_2026, PERSONEL_2026).set_index("Ilce")
        if sonuc is None:
            sonuc = pd.DataFrame(index=d.index)
        sonuc[onek + "arac"] = d.Onerilen_Arac
        sonuc[onek + "personel"] = d.Onerilen_Personel
    return sonuc
