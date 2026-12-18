import numpy as np
def risk_seviyesi(skor):
    if skor<25:return "Düşük"
    elif skor<50:return "Orta"
    elif skor<75:return "Yüksek"
    return "Kritik"
def risk_hesapla(veri):
    veri=veri.copy()
    veri["Sicaklik_Risk"]=np.clip((veri["Sicaklik"]-10)/35*100,0,100)
    veri["Nem_Risk"]=np.clip(100-veri["Nem"],0,100)
    veri["Ruzgar_Risk"]=np.clip(veri["Ruzgar"]/60*100,0,100)
    veri["Yagis_Risk"]=np.clip(100-veri["Yagis"]*20,0,100)
    veri["Risk_Skoru"]=(veri["Sicaklik_Risk"]*.35+veri["Nem_Risk"]*.30+veri["Ruzgar_Risk"]*.25+veri["Yagis_Risk"]*.10).round(2)
    veri["Risk_Seviyesi"]=veri["Risk_Skoru"].apply(risk_seviyesi)
    veri["Renk"]=veri["Risk_Seviyesi"].map({"Düşük":"green","Orta":"yellow","Yüksek":"orange","Kritik":"red"})
    return veri.sort_values("Risk_Skoru",ascending=False)
