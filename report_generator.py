from io import BytesIO
import pandas as pd
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.utils import get_column_letter
def excel_raporu(hava,risk,kaynak):
    cikti=BytesIO()
    ozet=pd.DataFrame({"Gösterge":["Proje","Geliştirici","Pilot Bölge","İzlenen İlçe Sayısı","Ortalama Risk Skoru","En Riskli İlçe","Kritik İlçe Sayısı","Toplam Araç","Toplam Personel","Veri Zamanı","Veri Kaynağı","Model Türü"],"Değer":["GeoFire-DSS","Beytullah Hurmanlı","İzmir",len(risk),round(risk["Risk_Skoru"].mean(),2),risk.iloc[0]["Ilce"],int((risk["Risk_Seviyesi"]=="Kritik").sum()),int(kaynak["Onerilen_Arac"].sum()),int(kaynak["Onerilen_Personel"].sum()),str(hava["Veri_Zamani"].iloc[0]),"Open-Meteo","Deneysel akademik karar destek modeli"]})
    with pd.ExcelWriter(cikti,engine="openpyxl") as writer:
        for df,name in [(ozet,"Yönetici Özeti"),(hava,"Meteorolojik Veriler"),(risk,"Yangın Risk Analizi"),(kaynak,"Kaynak Optimizasyonu")]:
            df.to_excel(writer,sheet_name=name,index=False)
        risk_renkleri={"Düşük":"C6EFCE","Orta":"FFEB9C","Yüksek":"F8CBAD","Kritik":"FFC7CE"}
        for sayfa in writer.book.worksheets:
            sayfa.freeze_panes="A2"; sayfa.auto_filter.ref=sayfa.dimensions
            for hucre in sayfa[1]:
                hucre.fill=PatternFill(fill_type="solid",fgColor="17365D")
                hucre.font=Font(color="FFFFFF",bold=True)
                hucre.alignment=Alignment(horizontal="center")
            for kolon in sayfa.columns:
                genislik=max(len(str(hucre.value)) if hucre.value is not None else 0 for hucre in kolon)
                sayfa.column_dimensions[get_column_letter(kolon[0].column)].width=min(genislik+5,65)
            for satir in sayfa.iter_rows(min_row=2):
                for hucre in satir:
                    if str(hucre.value) in risk_renkleri:
                        hucre.fill=PatternFill(fill_type="solid",fgColor=risk_renkleri[str(hucre.value)])
    cikti.seek(0)
    return cikti.getvalue()
