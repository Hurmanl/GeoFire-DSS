import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
def kaynak_dagit(risk_skorlari,toplam_kaynak):
    skorlar=np.asarray(risk_skorlari,dtype=float)
    n=len(skorlar)
    if n==0: raise ValueError("İlçe verisi bulunamadı.")
    if toplam_kaynak<0: raise ValueError("Kaynak sayısı negatif olamaz.")
    agirliklar=np.maximum(skorlar,1)
    hedef=agirliklar/agirliklar.sum()*toplam_kaynak
    c=np.concatenate([np.zeros(n),np.ones(n)])
    birim=np.eye(n)
    A=np.vstack([np.concatenate([np.ones(n),np.zeros(n)]),np.hstack([birim,-birim]),np.hstack([-birim,-birim])])
    alt=np.concatenate([[toplam_kaynak],np.full(2*n,-np.inf)])
    ust=np.concatenate([[toplam_kaynak],hedef,-hedef])
    sonuc=milp(c=c,integrality=np.concatenate([np.ones(n),np.zeros(n)]),bounds=Bounds(np.zeros(2*n),np.full(2*n,np.inf)),constraints=LinearConstraint(A,alt,ust))
    if not sonuc.success: raise RuntimeError("Optimizasyon çözülemedi.")
    return np.rint(sonuc.x[:n]).astype(int)
def kaynak_optimizasyonu(veri,toplam_arac=20,toplam_personel=100):
    sonuc=veri.copy()
    sonuc["Onerilen_Arac"]=kaynak_dagit(sonuc["Risk_Skoru"],toplam_arac)
    sonuc["Onerilen_Personel"]=kaynak_dagit(sonuc["Risk_Skoru"],toplam_personel)
    sonuc["Oncelik_Sirasi"]=sonuc["Risk_Skoru"].rank(method="first",ascending=False).astype(int)
    return sonuc.sort_values("Oncelik_Sirasi")
