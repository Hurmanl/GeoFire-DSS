import numpy as np
from risk_analysis import risk_hesapla
from optimization import kaynak_optimizasyonu
def senaryo_analizi(veri,sicaklik_degisim=0,nem_degisim=0,ruzgar_degisim=0,yagis_degisim=0,toplam_arac=20,toplam_personel=100):
    mevcut=risk_hesapla(veri)
    senaryo=veri.copy()
    senaryo["Sicaklik"]=senaryo["Sicaklik"]+sicaklik_degisim
    senaryo["Nem"]=np.clip(senaryo["Nem"]+nem_degisim,0,100)
    senaryo["Ruzgar"]=np.maximum(senaryo["Ruzgar"]+ruzgar_degisim,0)
    senaryo["Yagis"]=np.maximum(senaryo["Yagis"]+yagis_degisim,0)
    yeni_risk=risk_hesapla(senaryo).merge(mevcut[["Ilce","Risk_Skoru","Risk_Seviyesi"]].rename(columns={"Risk_Skoru":"Mevcut_Risk","Risk_Seviyesi":"Mevcut_Seviye"}),on="Ilce",how="left")
    yeni_risk["Risk_Degisimi"]=(yeni_risk["Risk_Skoru"]-yeni_risk["Mevcut_Risk"]).round(2)
    return kaynak_optimizasyonu(yeni_risk,toplam_arac,toplam_personel)

def gecmis_senaryo(veri,gecmis,toplam_arac=20,toplam_personel=100):
    """Şimdiki hava ile geçmişteki gerçek bir saatin kaydını aynı merkezlerde karşılaştırır."""
    if set(veri["Ilce"])!=set(gecmis["Ilce"]) or len(veri)!=len(gecmis):
        raise ValueError("Geçmiş kayıt merkezleri eşleşmiyor.")
    mevcut=risk_hesapla(veri)
    yeni_risk=risk_hesapla(gecmis).merge(mevcut[["Ilce","Risk_Skoru","Risk_Seviyesi"]].rename(columns={"Risk_Skoru":"Mevcut_Risk","Risk_Seviyesi":"Mevcut_Seviye"}),on="Ilce",how="left")
    yeni_risk["Risk_Degisimi"]=(yeni_risk["Risk_Skoru"]-yeni_risk["Mevcut_Risk"]).round(2)
    return kaynak_optimizasyonu(yeni_risk,toplam_arac,toplam_personel)
