"""python kontrol.py — çevrimdışı veri ve model tutarlılığı denetimleri."""
import pandas as pd
from arsiv import ROOT,read_tables,season
from risk_analysis import risk_hesapla
from optimization import kaynak_optimizasyonu
from scenario_analysis import senaryo_analizi
from report_generator import excel_raporu
from io import BytesIO
from plan_depo import paket
def check():
    il,causes,months,sources=read_tables()
    assert len(months)==3807 and months.saat.sum()==81*34320
    assert causes.groupby('yil').adet.sum().tolist()==[2793,2160,2579,3797,3224]
    assert causes.groupby('yil').hektar.sum().tolist()==[139503,12799,15520,27485,81473]
    assert il.groupby('yil').adet.sum().tolist()==[2793,2160,2579,3797]
    assert all(len(a)==47 for _,a in months.groupby('il'))
    assert tuple(round(v,2) for v in season(months,'Adana'))==(33.68,0.05)
    h=pd.read_csv(ROOT/'veri'/'ornek_an.csv')
    r=risk_hesapla(h)
    assert r.iloc[0].Ilce=='Yalova' and r.iloc[-1].Ilce=='Manisa'
    assert len(r)==81 and round(r.Risk_Skoru.mean(),2)==20.29
    for v,p in [(0,0),(1,5),(40,150),(20,100)]:
        d=kaynak_optimizasyonu(r,v,p)
        assert d.Onerilen_Arac.sum()==v and d.Onerilen_Personel.sum()==p
        assert (d[['Onerilen_Arac','Onerilen_Personel']]>=0).all().all()
    assert (d.Onerilen_Arac==0).sum()==61
    for args,y in [((25,-50,40,0),67.06),((-5,20,-10,5),2.90),((0,0,0,0),20.29)]:
        z=senaryo_analizi(h,*args)
        assert round(z.Risk_Skoru.mean(),2)==y
    # MySQL veya ağ olmadan kayıt öncesi veri eşleştirmesi.
    args=("İzmir kontrolü","Türkiye",20,100,"Sabit örnek",h,d)
    key, plan=paket(*args, {"Adana": (0, None), "Yalova": (None, 1)})
    assert len(plan[2])==81 and len(plan[3])==2
    assert ("Adana","Adana",0,None) in plan[3]
    assert key==paket(*args, {"Yalova": (None, 1), "Adana": (0, None)})[0]
    assert key!=paket(*args)[0]
    try:
        paket(*args, {"Adana": (20, None), "İzmir": (1, None)})
    except ValueError:
        pass
    else:
        raise AssertionError("Envanter kapasiteyi aşıyor.")
    book=pd.ExcelFile(BytesIO(excel_raporu(h,r,d)))
    assert len(book.sheet_names)==4 and len(book.parse(3))==81
    print('Veri, kapasite, senaryo, plan ve Excel kontrolleri geçti.')
if __name__=='__main__':check()
