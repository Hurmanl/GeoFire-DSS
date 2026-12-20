"""İl geçmişi ile tek bir ulusal planın karşılaştırılması. Veritabanına yazmaz."""
import pandas as pd

YILLAR = [2022, 2023, 2024]
AYLAR = "Oca Şub Mar Nis May Haz Tem Ağu Eyl Eki Kas Ara".split()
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


def bolgeler(data, tur):
    d = data.dropna(subset=["ortalama", "hazir_" + tur]).copy()
    d["hazir"] = d["hazir_" + tur].astype(int)
    x, y = d.hazir.median(), d.ortalama.median()
    # Eşitlik alt gruptadır. Tek değerli eksende yapay ayrım oluşturulmaz.
    if d.hazir.nunique() > 1 and d.ortalama.nunique() > 1:
        d["grup"] = 2 * (d.ortalama <= y).astype(int) + (d.hazir > x).astype(int)
    return d, x, y
