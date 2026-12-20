"""Stratejik Karar Merkezi • yalnızca okuma ve yerel görselleştirme."""
from html import escape

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import plan_depo
from arsiv import load_history
from plan_ekran import ERRORS
from strateji import AYLAR, GRUPLAR, aylik, bolgeler, eslestir, gecmis, karsilastir

MAVI, TURUNCU, KIRMIZI, YESIL = "#7BBBF0", "#FF9F58", "#FF8089", "#52D8A4"
RENK = [KIRMIZI, MAVI, "#F3CA60", YESIL]


def sayi(x, n=0):
    return f"{x:,.{n}f}".translate(str.maketrans(",.", ".,"))


def uyari(baslik, metin, renk=TURUNCU):
    st.markdown(f'<div style="background:#172638;border-radius:8px;padding:15px 18px;'
                f'border-left:4px solid {renk};line-height:1.5;color:#D7E3EF;font-size:14px">'
                f'<strong style="color:{renk};font-size:17px;display:block;margin-bottom:4px">'
                f'{escape(baslik)}</strong>{escape(metin)}</div>', unsafe_allow_html=True)


def cubuk(s, renk, birim, n=0):
    if s.empty:
        st.caption("Bu koşulu karşılayan il yok.")
        return
    ceiling = max(1, float(s.max()))
    rows = []
    for il, value in s.items():
        width = 100 * value / ceiling
        rows.append(f'<li><span>{escape(il)}</span><div><i style="width:{width:.3f}%;'
                    f'background:{renk}"></i></div><strong>{sayi(value,n)} {birim}</strong></li>')
    st.markdown('<ol class="gf-preview" tabindex="0">' + ''.join(rows) + '</ol>', unsafe_allow_html=True)


def onleme(hist, aylar, chart):
    artan = hist[hist.surekli].sort_values("artis", ascending=False)
    if not artan.empty:
        r = artan.iloc[0]
        ratio = f" (%{sayi(100*r.artis/r[2022],1)})" if r[2022] else ""
        uyari(f"{r.name} · İki yıl üst üste artış, {sayi(r.artis)} ek yangın{ratio}",
              f"{int(r[2022])} → {int(r[2023])} → {int(r[2024])} yangın. "
              "Sürekli artış gösteren illerde en büyük sayısal artış burada. "
              "Yerel neden kayıtlarını inceleyin ve farkındalık çalışması için bu ili değerlendirin.")
    else:
        st.info("İki yıl üst üste artış gösteren il bulunmuyor.")
    a, b = st.columns(2)
    with a, st.container(border=True):
        st.markdown("**En sık yangın çıkan iller**")
        st.caption("2022–2024 · Yıllık ortalama yangın sayısı")
        cubuk(hist.ortalama.nlargest(5), MAVI, "olay", 1)
    with b, st.container(border=True):
        st.markdown("**Farkındalık için öncelikli iller**")
        st.caption("Her yıl artış · 2024 ile 2022 arasındaki ek yangın sayısı")
        cubuk(artan.artis.head(5), TURUNCU, "ek olay")
    with st.container(border=True):
        st.markdown("**Hangi aylar için hazırlık yapmalı?**")
        il = st.selectbox("İl merkezi", list(hist.index), key="sk_il")
        r = hist.loc[il]
        if pd.isna(r.ortalama):
            st.caption("Yıllık olay sayısı eksik. Bu il üç yıllık sıralamaya alınmadı.")
        else:
            s = " → ".join(sayi(r[y]) for y in (2022, 2023, 2024))
            st.write(f"**{il}** · 2022–2024 döneminde {s} yangın.")
            if r.ilk10 == 3 or r.surekli:
                neden = ("Üç yıl da en fazla yangın kaydı olan ilk 10 il arasında."
                         if r.ilk10 == 3 else "Yangın sayısı iki yıl üst üste arttı.")
                st.write(neden + " Yerel önleme ve eğitim çalışmalarını gözden geçirin.")
        d = aylik(aylar, il)
        if d is not None:
            hot = d.nlargest(3).sort_index().index
            etiket = ", ".join(AYLAR[i-1] for i in hot)
            st.markdown(f"**{etiket}** · Geçmiş puanın en yüksek olduğu üç ay. "
                        "Bu dönemlerden önce vardiya ve bakım planını kontrol edin.")
            fig = go.Figure(go.Scatter(x=AYLAR, y=d.tolist(), mode="lines+markers",
                line=dict(color=MAVI, width=2), marker=dict(size=10,
                color=[TURUNCU if i in hot else MAVI for i in d.index]),
                text=[sayi(x,1) for x in d], hovertemplate="%{x} · %{text} puan<extra></extra>"))
            fig.update_yaxes(range=[0,100], title="Ortalama puan")
            chart(fig, "sk_ay", 220)
            st.caption("ERA5 · 2023–2025 aylık risk puanı / 100. Turuncu noktalar geçmişteki en yüksek üç ortalama. Gelecek tahmini değildir.")
        else:
            st.caption("Üç tam yıl için aylık veri eksik.")
    with st.container(border=True):
        st.markdown("**Yanan alan nerede büyüdü?**")
        st.caption("2024’te 2023’e göre yanan alandaki en büyük artışlar · hektar")
        cubuk(hist.alan_artis[hist.alan_artis > 0].nlargest(5), KIRMIZI, "ha", 1)
        buyuk = hist[hist.seyrek_buyuk].nlargest(3, "alan")
        if not buyuk.empty:
            uyari("Daha az olay, daha geniş yanan alan", ", ".join(buyuk.index) +
                  " illerinde yıllık ortalama olay sayısı il medyanını aşmazken yanan alan medyanın üzerinde. "
                  "Büyük olayların saha raporlarını ve müdahale sürelerini inceleyin.", MAVI)
    with st.expander("İl sıralaması ve seçim ölçütleri"):
        st.write("Önleme listesinde 2022 < 2023 < 2024 koşulunu sağlayan iller, ek olay sayısına göre sıralanır. "
                 "İl bazında neden bilgisi yoktur. Artışın kaynağı veya eğitim eksikliği bu veriden belirlenemez.")
        st.caption("Sayılar orman yüzölçümüne göre düzeltilmemiştir. Eksik yıllar sıfır sayılmaz. "
                   "Olay ve alan medyanları her ölçütün tam verili illerinden hesaplanır.")
        liste = hist[[2022,2023,2024,"ortalama","alan"]].copy()
        liste.columns = ["2022","2023","2024","Yıllık ortalama","Yıllık ortalama (ha)"]
        st.dataframe(liste.round(1).rename_axis("İl"),width="stretch")


def plan_sec():
    try:
        plans = {p['plan_id']:p for p in plan_depo.liste() if p['kapsam']=='Türkiye'}
    except ERRORS:
        st.info("Kayıtlı planlar okunamadı. MySQL bağlantısını ve plan kurulumunu kontrol edin.")
        return None
    if not plans:
        st.info("Türkiye planı bulunamadı. İlçe kayıtları il toplamı olarak kullanılmaz.")
        return None
    def label(pid):
        p = plans[pid]
        tur = "Senaryo" if p["sablon"] else "Dağılım"
        return f"#{pid} · {tur} · {p['ad']} · {p['kayit_zamani']}"
    pid = st.selectbox("Türkiye planı", list(plans), format_func=label, key="sk_plan")
    return plans[pid]


def aciklar(data, plan, tur, chart):
    d = karsilastir(data, tur)
    unit = "araç" if tur == "arac" else "kişi"
    bilinen = d[d.hazir.notna()]
    eksik = bilinen[bilinen.acik > 0].sort_values(["acik","ortalama"], ascending=False)
    ust = bilinen[bilinen.fark < 0].sort_values("fark")
    if not eksik.empty:
        r = eksik.iloc[0]
        yuk = (f"Yılda ortalama {sayi(r.ortalama,1)} yangın. " if pd.notna(r.ortalama)
               else "Üç yıllık olay geçmişi eksik. ")
        uyari(f"{r.name} · Plan hedefine göre {int(r.acik)} {unit} eksik",
              f"{yuk}Hazır {int(r.hazir)}, hedef {int(r.hedef)}. "
              "Yerel sayıları teyit edin ve takviye seçeneklerini inceleyin.", KIRMIZI)
        sik = eksik[eksik.ilk10 == 3]
        if len(sik):
            st.write("**Üç yıl da ilk 10’da olup hedefin altında kalanlar** · " +
                     ", ".join(f"{il} ({int(n)} {unit} eksik)" for il,n in sik.acik.items()))
    elif len(bilinen):
        st.info("Bilinen sayılarda plan hedefine göre açık yok. Hedefin sıfır olması ihtiyaç olmadığı anlamına gelmez.")
    if not bilinen.empty:
        a,b = st.columns(2)
        with a, st.container(border=True):
            st.markdown("**Hedefin altında**")
            cubuk(eksik.acik, KIRMIZI, unit)
        with b, st.container(border=True):
            st.markdown("**Hedefin üzerinde**")
            cubuk(-ust.fark, YESIL, unit)
        st.caption("Hedef üstü kaynak otomatik olarak sevk edilemez. Mesafe, yerel rezerv ve ekip bütünlüğü ayrıca incelenmeli.")
        if plan["sablon"]:
            yeni = bilinen[bilinen.yeni_acik>0].yeni_acik.nlargest(5)
            st.markdown("**Senaryoyla açığı en fazla artan iller**")
            cubuk(yeni, TURUNCU, "ek " + unit)
        il = st.selectbox("Hazır sayı ile hedefi karşılaştır", list(eksik.index) + [x for x in bilinen.index if x not in eksik.index], key="sk_detay_"+tur)
        r = d.loc[il]
        values = {"Hazır":int(r.hazir)}
        if plan["sablon"]:
            values["İlk hedef"] = int(r["ilk_"+tur])
        values["Senaryo hedefi" if plan["sablon"] else "Plan hedefi"] = int(r.hedef)
        fig = go.Figure(go.Bar(x=list(values), y=list(values.values()), text=list(values.values()),
            textposition="outside", marker_color=[MAVI]+[TURUNCU]*(len(values)-1),
            hovertemplate="%{x} · %{y} "+unit+"<extra></extra>"))
        fig.update_yaxes(title=unit.capitalize(), range=[0,max(1,max(values.values()))*1.35],tickformat="d",dtick=1 if max(values.values())<6 else None)
        chart(fig,"sk_karsilastir",225)
        if pd.notna(r.ortalama):
            st.write(f"**{il}** · Yılda ortalama {sayi(r.ortalama,1)} yangın. "
                     f"Plan hedefine göre açık {int(r.acik)} {unit}.")
        if r.hedef==0:
            st.caption("Bu plana göre pay ayrılmadı. Fiilî ihtiyacı ayrıca inceleyin.")
    eksik_veri = d.index[d.hazir.isna()]
    if len(eksik_veri):
        with st.expander(f"Envanter bilgisi eksik · {len(eksik_veri)} il"):
            st.write(", ".join(eksik_veri))
    with st.expander("Tüm iller · Hazır sayı ve hedef"):
        t=d[["ortalama","hazir","hedef","acik"]].copy()
        t.columns=["Yangın / yıl","Hazır","Hedef","Açık"]
        st.dataframe(t.rename_axis("İl"),width="stretch")


def matris(data, tur, chart, planli):
    d,x,y = bolgeler(data,tur)
    ad = "araç" if tur == "arac" else "personel"
    st.markdown(f"**Yangın sıklığı ve hazır {ad} sayısı**")
    st.caption(f"{len(d)} il karşılaştırılabildi. Yalnız üç yıllık olay sayısı ve hazır {ad} sayısı bilinen iller dahil.")
    if "grup" not in d:
        st.info("Dört bölgeyi ayırmak için hem hazır sayıları hem yangın ortalamaları farklı en az iki il gerekli.")
        return
    st.caption(f"Ortanca değerler · {sayi(x,1)} {ad} ve yılda {sayi(y,1)} yangın. "
               "Ortancaya eşit değerler alt grupta. Bu eşikler yalnızca seçilen illeri karşılaştırır.")
    groups = [d[d.grup==i] for i in range(4)]
    if not groups[0].empty:
        il = groups[0].index[0]
        r = d.loc[il]
        uyari(f"{il} · Sık yangın, görece az {ad}",
              f"Yılda ortalama {sayi(r.ortalama,1)} yangın ve {int(r.hazir)} hazır {ad}. "
              "Kapasiteyi inceleyin. Bu karşılaştırma tek başına açık miktarını belirlemez.", KIRMIZI)
    xmax = float(d.hazir.max())*1.09
    ymax = float(d.ortalama.max())*1.09
    xmin, ymin = -0.04*xmax, -0.04*ymax
    fig = go.Figure()
    boxes = [(xmin,x,y,ymax),(x,xmax,y,ymax),(xmin,x,ymin,y),(x,xmax,ymin,y)]
    for i,(g,(left,right,bottom,top)) in enumerate(zip(groups,boxes)):
        fig.add_shape(type="rect", x0=left,x1=right,y0=bottom,y1=top,
                      line_width=0,fillcolor=RENK[i],opacity=.08,layer="below")
        if g.empty:
            continue
        fig.add_trace(go.Scatter(x=g.hazir.tolist(),y=g.ortalama.tolist(),mode="markers",
            name=GRUPLAR[i], text=list(g.index),marker=dict(size=12,color=RENK[i],line=dict(width=1,color="#121F31")),
            hovertemplate="<b>%{text}</b><br>%{y:.1f} yangın / yıl<br>%{x} hazır "+ad+"<extra>"+GRUPLAR[i]+"</extra>"))
    if not groups[0].empty:
        fig.add_annotation(x=int(r.hazir), y=float(r.ortalama), text=r.name, showarrow=False,
                           xanchor="left", xshift=9, font=dict(color=KIRMIZI,size=12),
                           bgcolor="#142131")
    fig.add_vline(x=x,line_color="#9CAFCA",line_width=1,line_dash="dot")
    fig.add_hline(y=y,line_color="#9CAFCA",line_width=1,line_dash="dot")
    fig.update_xaxes(title="Hazır "+ad+" sayısı",range=[xmin,xmax],dtick=1 if xmax<9 else None)
    fig.update_yaxes(title="Yangın / yıl",range=[ymin,ymax])
    fig.update_layout(showlegend=False)
    chart(fig,"sk_matris",350)
    for i, g in enumerate(groups):
        st.markdown(f'<span style="color:{RENK[i]};font-weight:600">● {GRUPLAR[i]} ({len(g)})</span> '
                    f' · {escape(", ".join(g.index)) if len(g) else "—"}',unsafe_allow_html=True)
    if planli:
        aday = groups[3]
        aday = aday[aday.hazir > aday["onerilen_"+tur]]
        if len(aday):
            st.write("**Hedef üstünde ve görece seyrek yangın görülen iller** · " + ", ".join(aday.index))
    st.caption("Gruplar göreli konumu gösterir. Yüksek sayı yeterlilik, düşük sayı yetersizlik kanıtı değildir. "
               "Destek öncesi ulaşım, personel ve rezervleri doğrulayın.")


def gecici(hist):
    st.caption("Geçici karşılaştırma · Girilen sayılar MySQL’e yazılmaz. Bilinmeyeni boş bırakın.")
    names = st.multiselect("Karşılaştırılacak iller", list(hist.ortalama.dropna().index),
                           default=list(hist.ortalama.nlargest(4).index),key="sk_test_iller")
    if not names:
        return None
    edited = {}
    for il in names:
        a,b,c=st.columns([1.1,1,1],vertical_alignment="bottom")
        a.write(f"**{il}**  \n{sayi(hist.at[il,'ortalama'],1)} olay/yıl")
        v=b.number_input("Hazır araç",min_value=0,max_value=50000,value=None,key="sk_v_"+il,placeholder="Bilinmiyor")
        p=c.number_input("Hazır personel",min_value=0,max_value=500000,value=None,key="sk_p_"+il,placeholder="Bilinmiyor")
        edited[il]=(v,p)
    return hist.loc[names].join(pd.DataFrame.from_dict(edited,orient="index",columns=["hazir_arac","hazir_personel"]))


def goster(chart):
    st.title("Stratejik Karar Merkezi")
    st.caption("Türkiye · İl düzeyinde karşılaştırma · Harita ve ilçe filtrelerinden bağımsız")
    try:
        (iller, _, aylar, _), source = load_history()
    except Exception:
        st.error("İl arşivi okunamadı. SQL bağlantısını ve veri klasörünü kontrol edin.")
        return
    hist = gecmis(iller)
    st.sidebar.caption("Arşiv • "+source)
    secim = st.segmented_control("İnceleme", ["Önleme", "Kaynak açıkları", "Dört bölge"],
                                 default="Önleme",key="sk_mod",label_visibility="collapsed") or "Önleme"
    if secim == "Önleme":
        onleme(hist, aylar, chart)
    else:
        test = secim=="Dört bölge" and st.toggle("Geçici sayılarla karşılaştır",key="sk_test")
        plan = None if test else plan_sec()
        if not test and not plan:
            st.write("**Kaynak Optimizasyonu** bölümünde Türkiye genelini seçin. Merkezlere ait hazır sayıları girip "
                     "**Planı kaydet** düğmesine basın. Senaryo kayıtları da karşılaştırılabilir.")
            st.caption("Dört bölge ekranında geçici sayılarla da karşılaştırma yapabilirsiniz.")
            return
        if test:
            data = gecici(hist)
            if data is None:
                return
        else:
            try:
                data = eslestir(hist, plan_depo.detay(plan['plan_id']))
            except ERRORS:
                st.warning("Ulusal planın 81 il sonucu doğrulanamadı. Başka bir kayıt seçin.")
                return
            st.caption(f"{plan['veri_kaynagi']} · {plan['toplam_arac']} araç · {plan['toplam_personel']} kişi · "
                       "Kayıt anındaki kullanıcı beyanı. Canlı filo konumları izlenmez.")
            if plan['sablon']:
                st.caption("Senaryo hedefleri kullanılıyor · "+str(plan['sablon']))
        tur = "arac" if st.radio("Kaynak",["Araç","Personel"],horizontal=True,key="sk_tur",
                                 label_visibility="collapsed")=="Araç" else "personel"
        n = data["hazir_"+tur].count()
        if not test:
            st.caption(f"{n} / {len(data)} ilde hazır sayı kayıtlı. Boş değerler bilinmiyor, sıfır girilen değerler hesaba katılıyor.")
            if not n:
                st.info("Seçili kaynak için envanter yok. Hazır sayıları girip yeni bir Türkiye planı kaydedin.")
        if secim=="Kaynak açıkları":
            aciklar(data,plan,tur,chart)
        else:
            matris(data,tur,chart,not test)
    st.caption(f"OGM · 2022–2024 · {hist.ortalama.count()} ilde üç tam yıl. "
               "Karşılaştırmalar akademik planlama desteğidir. Otomatik sevk yapılmaz.")
