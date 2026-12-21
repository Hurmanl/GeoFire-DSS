"""GeoFire-DSS — Türkiye, premium Streamlit kullanıcı arayüzü."""
from html import escape

import folium
import plan_ekran
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from streamlit_folium import st_folium

from weather_api import tum_ilcelerin_hava_durumu
from risk_analysis import risk_hesapla
from optimization import kaynak_optimizasyonu
from scenario_analysis import senaryo_analizi, gecmis_senaryo
from report_generator import excel_raporu
from strateji import ARAZOZ_2026, PERSONEL_2026

st.set_page_config(page_title="GeoFire-DSS", page_icon=":material/local_fire_department:", layout="wide", initial_sidebar_state="expanded")

# Arayüz zaten Türkçe. Otomatik sayfa çevirisi React metin düğümlerini değiştirebilir.
st.html("""
<script>
(() => {
    const root = document.documentElement;
    root.lang = "tr";
    root.setAttribute("translate", "no");
    root.classList.add("notranslate");
    if (!document.querySelector('meta[name="google"][content="notranslate"]')) {
        const tag = document.createElement("meta");
        tag.name = "google";
        tag.content = "notranslate";
        document.head.appendChild(tag);
    }
})();
</script>
""", unsafe_allow_javascript=True)

BG = "#0D1522"
PANEL = "#142131"
BORDER = "#29394D"
TEXT = "#EEF3F8"
MUTED = "#A4B5C9"
ACCENT = "#F99552"
BLUE = "#76B6E9"
LEVELS = ["Düşük", "Orta", "Yüksek"]
RENKLER = dict(zip(LEVELS, ["#49CE92", "#EAC75A", "#F99552", "#F16472"]))
RANGES = ["0–<25", "25–<50", "50–100"]
ETIKETLER = {
    "Ilce": "İlçe", "Enlem": "Enlem", "Boylam": "Boylam",
    "Sicaklik": "Sıcaklık (°C)", "Nem": "Nem (%)", "Ruzgar": "Rüzgâr (km/h)",
    "Yagis": "Yağış (mm)", "Ruzgar_Yonu": "Rüzgâr yönü (°)", "Veri_Zamani": "Veri zamanı",
    "Risk_Skoru": "Risk skoru", "Risk_Seviyesi": "Risk seviyesi",
    "Onerilen_Arac": "Önerilen araç", "Onerilen_Personel": "Önerilen personel",
    "Oncelik_Sirasi": "Öncelik", "Mevcut_Risk": "Mevcut risk", "Mevcut_Seviye": "Mevcut seviye",
    "Risk_Degisimi": "Risk değişimi (puan)",
    "Sicaklik_Risk": "Sıcaklık puanı", "Nem_Risk": "Nem puanı",
    "Ruzgar_Risk": "Rüzgâr puanı", "Yagis_Risk": "Yağış puanı",
}
RISK_COLS = ["Ilce", "Risk_Skoru", "Risk_Seviyesi", "Sicaklik", "Nem", "Ruzgar", "Yagis"]
RESOURCE_COLS = ["Oncelik_Sirasi", "Ilce", "Risk_Skoru", "Risk_Seviyesi", "Onerilen_Arac", "Onerilen_Personel"]
SCENARIO_COLS = ["Ilce", "Mevcut_Risk", "Risk_Skoru", "Risk_Degisimi", "Mevcut_Seviye", "Risk_Seviyesi", "Onerilen_Arac", "Onerilen_Personel"]
ILCELER = pd.DataFrame({
    "Ilce": ["Menderes","Urla","Seferihisar","Kemalpaşa","Menemen","Torbalı","Bergama","Foça","Karaburun","Selçuk"],
    "Enlem": [38.254,38.322,38.197,38.427,38.607,38.159,39.120,38.670,38.637,37.949],
    "Boylam": [27.134,26.764,26.839,27.417,27.069,27.361,27.180,26.756,26.510,27.368],
})

# Original line icons. The map is geographic data, not a decorative illustration.
ICONS = {
    "fire": '<path d="M12 22c4.4 0 7-3.2 7-7.1 0-4-2.7-6.7-4.5-8.4.1 2.8-1.6 4.1-1.6 4.1C13.4 6 10 2 10 2c.1 4.6-3 7.1-4.2 9.3C2.8 16.6 6 22 12 22Z"/><path d="M12 22c-2.4 0-3.9-1.6-3.9-3.7 0-1.6 1.4-3.5 3.9-5.4 2.5 1.9 3.9 3.8 3.9 5.4 0 2.1-1.5 3.7-3.9 3.7Z"/>',
    "pin": '<path d="M20 10c0 5-8 11-8 11S4 15 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="2.5"/>',
    "pulse": '<path d="M2 12h4l3-7 5 14 3-7h5"/>',
    "alert": '<path d="M12 3 2 20h20L12 3Z"/><path d="M12 9v5m0 3h.01"/>',
    "target": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
    "temp": '<path d="M9 14.6V5a3 3 0 0 1 6 0v9.6a5 5 0 1 1-6 0Z"/><path d="M12 8v9"/><circle cx="12" cy="18" r="1.5"/>',
    "humidity": '<path d="M12 3c3.6 5.1 7 8.7 7 12a7 7 0 0 1-14 0c0-3.3 3.4-6.9 7-12Z"/><path d="M8 15a4 4 0 0 0 4 4"/>',
    "wind": '<path d="M3 8h13a3 3 0 1 0-3-3M2 12h18a2 2 0 1 1-2 2M4 16h9a3 3 0 1 1-3 3"/>',
    "rain": '<path d="M6 15a5 5 0 0 1-.5-10 6.5 6.5 0 0 1 12 2A4 4 0 0 1 18 15H6Z"/><path d="m8 18-1 3m6-3-1 3m6-3-1 3"/>',
    "truck": '<path d="M2 5h12v12H2zM14 10h4l4 4v3h-8"/><circle cx="6" cy="18" r="2" fill="currentColor"/><circle cx="18" cy="18" r="2" fill="currentColor"/>',
    "people": '<circle cx="9" cy="7" r="3"/><path d="M3 21v-3a6 6 0 0 1 12 0v3M17 4a3 3 0 0 1 0 6m1 4a5 5 0 0 1 3 4v3"/>',
    "check": '<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>',
    "file": '<path d="M5 3h9l5 5v13H5zM14 3v6h5M8 13h8M8 17h8"/>',
}
def icon(name, size=20):
    return f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>'

st.markdown("""
<style>
:root {--gf-bg:#0D1522;--gf-panel:#142131;--gf-border:#29394D;--gf-muted:#A4B5C9;--gf-text:#EEF3F8;--gf-accent:#F99552;}
[data-testid="stAppViewContainer"], [data-testid="stMain"] {background:var(--gf-bg);}
[data-testid="stHeader"] {background:var(--gf-bg);}
[data-testid="stSidebar"] {background:#101C2B;border-right:1px solid #29394D;}
[data-testid="stSidebar"] [data-testid="stSidebarContent"] {padding-top:.4rem;}
[data-testid="stSidebar"] [data-testid="stButton"] button {justify-content:flex-start!important;min-height:42px;border-radius:8px;padding:.55rem .7rem;text-align:left;box-shadow:none;}
[data-testid="stSidebar"] [data-testid="stButton"] button[kind="secondary"] {background:transparent;color:#B9C8D9;border-color:transparent;}
[data-testid="stSidebar"] [data-testid="stButton"] button[kind="secondary"]:hover {background:#1D2C3D;border-color:#34485E;color:#FFFFFF;}
[data-testid="stSidebar"] [data-testid="stButton"] button[kind="primary"] {background:#38291F;border:1px solid #765035;color:#FFB77F;}
[data-testid="stSidebar"] [data-testid="stButton"] button[kind="primary"]:hover {background:#463021;}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {gap:.5rem;}
.stMainBlockContainer,.block-container {max-width:1660px;padding:2.5rem 2.1rem 2.5rem;}
[data-testid="stVerticalBlockBorderWrapper"] {border-color:var(--gf-border)!important;}
[data-testid="stVerticalBlockBorderWrapper"] > div {border-color:var(--gf-border)!important;}
[data-testid="stVerticalBlockBorderWrapper"] {background:var(--gf-panel);border-radius:14px;}
[data-testid="stDataFrame"] {border:1px solid var(--gf-border);border-radius:9px;overflow:hidden;}
[data-testid="stMarkdownContainer"] p, [data-testid="stCaptionContainer"] {line-height:1.5;}
[data-testid="stCaptionContainer"] {color:var(--gf-muted);}
.gf-brand {display:flex;gap:12px;align-items:center;padding:8px 0 16px;color:var(--gf-text);}
.gf-brandmark {background:#36271E;border:1px solid #815032;color:#FFB17A;display:grid;place-items:center;width:43px;height:43px;border-radius:12px;flex:none;}
.gf-brand-name {font-weight:760;letter-spacing:-.5px;font-size:20px;line-height:1.1;}
.gf-brand-sub {font-size:11px;color:var(--gf-muted);margin-top:5px;}
.gf-page {margin:0 0 16px;display:flex;align-items:flex-start;justify-content:space-between;gap:16px;}
.gf-page h1 {font-size:clamp(27px,3vw,38px);font-weight:760;line-height:1.13;letter-spacing:-1.1px;padding:0;margin:0;color:var(--gf-text);}
.gf-page p {font-size:14px;color:var(--gf-muted);margin:7px 0 0;max-width:760px;}
.gf-area {white-space:nowrap;display:flex;gap:7px;align-items:center;border:1px solid var(--gf-border);background:#142131;padding:9px 12px;border-radius:8px;color:#CBDAE9;font-size:12px;font-weight:600;}
.gf-area svg {color:#F99552;}
.gf-kpis {display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:0 0 6px;}
.gf-kpi {background:var(--gf-panel);border:1px solid var(--gf-border);border-radius:13px;padding:15px 16px 14px;min-width:0;min-height:117px;box-sizing:border-box;}
.gf-kpi-top {display:flex;align-items:center;justify-content:space-between;gap:8px;color:#B9C8D9;font-size:12px;font-weight:650;line-height:1.3;}
.gf-kpi-icon {display:grid;place-items:center;flex:none;width:33px;height:33px;border-radius:9px;background:#203044;border:1px solid #34485B;}
.gf-kpi-value {font-size:clamp(19px,2.2vw,30px);font-weight:750;letter-spacing:-.7px;line-height:1.2;margin-top:9px;overflow-wrap:anywhere;white-space:normal;font-variant-numeric:tabular-nums;color:var(--gf-text);}
.gf-kpi-value small {font-size:12px;font-weight:550;letter-spacing:0;color:var(--gf-muted);}
.gf-kpi-note {margin-top:7px;font-size:11px;line-height:1.4;color:var(--gf-muted);}
.gf-legend {display:flex;flex-wrap:wrap;gap:7px 15px;margin:0 0 6px;align-items:center;}
.gf-legend-item {display:inline-flex;align-items:center;gap:6px;font-size:11.5px;white-space:nowrap;color:#CED9E6;}
.gf-dot {height:8px;width:8px;border-radius:50%;display:inline-block;flex:none;}
.gf-risk-counts {display:grid;grid-template-columns:repeat(3,1fr);text-align:center;color:var(--gf-text);}
.gf-risk-counts > div + div {border-left:1px solid var(--gf-border);}
.gf-risk-counts .gf-legend-item {font-size:13px;font-weight:600;}
.gf-risk-counts strong {display:block;margin-top:3px;font-size:18px;font-variant-numeric:tabular-nums;}
.gf-preview {max-height:342px;overflow-y:auto;margin:0!important;padding:0 8px 0 0!important;scrollbar-color:#50677F transparent;}
.gf-preview-meta {color:var(--gf-muted);font-size:13px;}
.gf-preview:focus-visible {outline:2px solid var(--gf-accent);outline-offset:2px;}
.gf-preview li {display:grid;grid-template-columns:clamp(78px,27%,155px) minmax(0,1fr) 103px;align-items:center;gap:10px;min-height:38px;margin:0!important;padding:5px 0!important;color:var(--gf-text);font-size:14px;}
.gf-preview li:hover {background:#1B2B3E;}
.gf-preview li span {overflow-wrap:anywhere;}
.gf-preview li div {background:#26374B;border-radius:4px;}
.gf-preview li i {display:block;height:11px;border-radius:4px;}
.gf-preview li strong {text-align:right;font-size:13px;font-variant-numeric:tabular-nums;}
.gf-status {padding:12px;background:#152536;border:1px solid #2C4358;border-radius:10px;line-height:1.5;color:#DCE8F2;font-size:12px;margin:6px 0;}
.gf-status .time {font-size:12px;color:#A4B5C9;margin-top:7px;overflow-wrap:anywhere;}
.gf-eyebrow {font-size:11px;color:#A4B5C9;font-weight:650;letter-spacing:.08em;text-transform:uppercase;margin:8px 0 0;}
.gf-note {color:#B6C5D6;font-size:12px;padding:10px 12px;background:#172435;border-left:3px solid #F99552;border-radius:6px;line-height:1.5;}
.gf-footer {margin:16px 0 0;color:#A4B5C9;border-top:1px solid #29394D;padding-top:10px;font-size:11px;}
@media(max-width:1150px) {.gf-kpis {grid-template-columns:repeat(2,minmax(0,1fr));}}
@media(max-width:700px) {.stMainBlockContainer,.block-container {padding:2rem .9rem;}.gf-page{flex-wrap:wrap;}.gf-kpis{gap:8px;}.gf-kpi {padding:11px;min-height:110px;}.gf-kpi-value {font-size:22px;}.gf-area {padding:6px 8px;}.gf-kpi-icon {width:28px;height:28px;}}
@media(max-width:380px) {.gf-kpis{grid-template-columns:1fr;}}
.gf-decisions {container-type:inline-size;}
.gf-decisions .gf-kpi {display:flex;flex-direction:column;justify-content:space-between;}
.gf-decisions .gf-kpi-value {font-size:clamp(21px,2.08cqw,30px);}
.gf-decisions .gf-kpi-note {font-size:12px;color:#B9C8D9;}
.gf-decisions .gf-kpi-top {font-size:13px;}
@container (min-width:900px) and (max-width:1010px) {
.gf-decisions .gf-kpi {padding:14px 12px;}
.gf-decisions .gf-kpi-top {font-size:12px;}
.gf-decisions .gf-kpi-note {font-size:11.5px;}
}
@container (min-width:900px) {.gf-decisions .gf-kpis {grid-template-columns:repeat(4,minmax(0,1fr));}}
@container (max-width:899px) {.gf-decisions .gf-kpis {grid-template-columns:repeat(2,minmax(0,1fr));}}
@container (max-width:475px) {.gf-decisions .gf-kpis {grid-template-columns:1fr;}}

.sc-results {container-type:inline-size;margin-bottom:6px;}
.sc-grid {display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;}
.sc-card {min-width:0;display:flex;flex-direction:column;background:var(--gf-panel);border:1px solid #304258;border-radius:13px;padding:16px 19px;}
.sc-name {display:flex;align-items:center;gap:9px;color:var(--gf-text);font-size:15px;font-weight:650;}
.sc-name svg {color:#88bfea;}
.sc-values {display:grid;grid-template-columns:1fr auto 1fr;gap:6px;color:#b7c6d8;font-size:13px;margin:15px 0;flex:1;font-variant-numeric:tabular-nums;}
.sc-values div:last-child {text-align:right;}
.sc-values b {display:block;font-size:clamp(19px,2.4cqw,29px);line-height:1.4;letter-spacing:-.5px;color:#edf4ff;}
.sc-values div:first-child b {color:#bed0e4;}
.sc-values span {font-size:20px;margin-top:19px;color:#8fa5bf;}
.sc-values small {font-size:13px;font-weight:600;}
.sc-delta {border-top:1px solid #314357;font-size:14px;font-weight:650;padding-top:10px;}
@container (max-width:710px) {
.sc-grid {grid-template-columns:1fr;gap:9px;}
.sc-card {padding:12px 15px;}
.sc-values {margin:7px 0;}
.sc-delta {padding-top:6px;}
}
</style>
""", unsafe_allow_html=True)

def html(text):
    st.markdown(text, unsafe_allow_html=True)

def fmt(value, digits=1):
    return f"{float(value):,.{digits}f}".replace(",", "_").replace(".", ",").replace("_", ".")

def page_header(title, description):
    html(f'<div class="gf-page"><div><h1>{escape(title)}</h1><p>{escape(description)}</p></div><div class="gf-area">{icon("pin",16)} {city} · {len(ILCELER)} nokta</div></div>')

def kpis(items, *, overview=False):
    cards=[]
    for label, value, unit, note, symbol, color in items:
        cards.append(f'<div class="gf-kpi"><div class="gf-kpi-top"><span>{escape(str(label))}</span><span class="gf-kpi-icon" style="color:{color}">{icon(symbol,19)}</span></div><div class="gf-kpi-value">{escape(str(value))} <small>{escape(str(unit))}</small></div><div class="gf-kpi-note">{escape(str(note))}</div></div>')
    grid = '<div class="gf-kpis">' + "".join(cards) + "</div>"
    html('<section class="gf-decisions" aria-label="Karar göstergeleri">' + grid + '</section>' if overview else grid)

def overview_cards(data, provinces, scope):
    """İlk iki kart seçili merkezleri, son ikisi OGM'nin il kayıtlarını kullanır."""
    from strateji import gecmis

    unit = "il" if scope == "Türkiye" else "ilçe"
    top = data.Risk_Skoru.max()
    leaders = data.loc[data.Risk_Skoru.eq(top)]
    level = leaders.iloc[0].Risk_Seviyesi
    name = leaders.iloc[0].Ilce if len(leaders) == 1 else f"{len(leaders)} {unit} eşit"
    high = int(data.Risk_Seviyesi.eq("Yüksek").sum())
    mid = int(data.Risk_Seviyesi.eq("Orta").sum())
    cards = [
        ("En yüksek risk puanı", name, "", f"{fmt(top,2)} / 100 · {level}", "target", RENKLER[level]),
        ("Yüksek riskli " + unit, high, f"/ {len(data)} {unit}", f"50 puan ve üzeri · {mid} {unit} orta riskte",
         "alert" if high else "check", ACCENT if high else "#49CE92"),
    ]
    hist = gecmis(provinces)
    if scope == "Türkiye":
        # Aynı öncelik kuralı Stratejik Karar Merkezi'nde de kullanılır.
        def first(series):
            best = series[series.eq(series.max())]
            return best.index[0] if len(best) == 1 else f"{len(best)} il eşit"

        rise = hist.loc[hist.surekli, "artis"].dropna()
        area = hist.loc[hist.alan_artis > 0, "alan_artis"].dropna()
        cards.extend([
            ("Farkındalık önceliği", first(rise) if len(rise) else "—", "",
             f"2022–2024 · +{fmt(rise.max(),0)} yangın" if len(rise) else "İki yıl üst üste artış saptanmadı",
             "people", BLUE),
            ("Yanan alanı en çok artan il", first(area) if len(area) else "—", "",
             f"2023–2024 · +{fmt(area.max(),1)} ha" if len(area) else "Artış saptanmadı",
             "fire", ACCENT),
        ])
    else:
        # İl toplamlarını ilçelere paylaştırma.
        r = hist.loc[scope]
        for title, val, digits, suffix, period, symbol, color in [
            ("Yangın sayısı", r.artis, 0, "yangın", "2022–2024", "people", BLUE),
            ("Yanan alan", r.alan_artis, 1, "ha", "2023–2024", "fire", ACCENT),
        ]:
            known = pd.notna(val)
            value = (("+" if val > 0 else "") + fmt(val, digits)) if known else "—"
            cards.append((f"{title} · {scope} ili", value, suffix if known else "",
                          f"{period} · " + ("İl genelinde değişim" if known else "Veri eksik"), symbol, color))
    return cards


def legend():
    html('<div class="gf-legend">' + "".join(f'<span class="gf-legend-item"><span class="gf-dot" style="background:{RENKLER[level]}"></span>{level} · {escape(interval)}</span>' for level,interval in zip(LEVELS,RANGES)) + "</div>")

def note(text):
    html(f'<div class="gf-note">{escape(text)}</div>')

@st.fragment
def report_preview(data, unit):
    metrics = {
        "Risk puanı": ("Risk_Skoru", "Risk puanı (0–100)", None, ""),
        "Araç": ("Onerilen_Arac", "Önerilen araç sayısı", BLUE, " araç"),
        "Personel": ("Onerilen_Personel", "Önerilen personel sayısı", "#B0A2F7", " kişi"),
    }
    choice = st.radio("Grafikte göster", list(metrics), horizontal=True,
                      label_visibility="collapsed", key="report_metric")
    column, title, color, suffix = metrics[choice]
    ordered = data.sort_values([column, "Oncelik_Sirasi"], ascending=[False, True])
    is_risk = column == "Risk_Skoru"
    scale = 100 if is_risk else max(1, ordered[column].max())
    hint = " · Tümünü görmek için kaydırın" if len(ordered) > 9 else ""
    html(f'<div class="gf-preview-meta">{title} · {len(ordered)} {unit}{hint}</div>')
    bars = []
    for row in ordered.itertuples(index=False):
        value = getattr(row, column)
        tint = RENKLER[row.Risk_Seviyesi] if is_risk else color
        label = (f"{fmt(value, 2)} · {row.Risk_Seviyesi}" if is_risk
                 else f"{fmt(value, 0)}{suffix}")
        detail = (f"Öncelik {row.Oncelik_Sirasi} · {row.Ilce} · {fmt(row.Risk_Skoru, 2)} puan"
                  f" · {row.Onerilen_Arac} araç · {row.Onerilen_Personel} kişi")
        bars.append(
            f'<li title="{escape(detail)}"><span>{escape(row.Ilce)}</span>'
            f'<div aria-hidden="true"><i style="width:{100*value/scale:.3f}%;background:{tint}"></i></div>'
            f'<strong>{escape(label)}</strong></li>'
        )
    html(f'<ol class="gf-preview" tabindex="0" aria-label="{title}">{"".join(bars)}</ol>')

def download(data, filename, label="CSV indir", key=None):
    st.download_button(label, data.to_csv(index=False).encode("utf-8-sig"), filename, "text/csv", key=key, icon=":material/download:", width="stretch")

def chart(fig, key, height=315):
    fig.update_layout(
        template="plotly_dark", paper_bgcolor=PANEL, plot_bgcolor=PANEL,
        font=dict(family="Arial, sans-serif", size=12, color=TEXT),
        margin=dict(l=12,r=15,t=12,b=10), height=height,
        legend=dict(orientation="h", yanchor="bottom", y=1.01, x=0, font=dict(size=11, color=MUTED), title=None),
        hoverlabel=dict(bgcolor="#223448",bordercolor="#4A6179",font_color=TEXT),
        colorway=[BLUE,ACCENT,"#49CE92","#EAC75A","#F16472"],
    )
    fig.update_xaxes(gridcolor="#29394D", zerolinecolor="#3D5066", tickfont=dict(color=MUTED), title_font=dict(color=MUTED), automargin=True, showline=False)
    fig.update_yaxes(gridcolor="#29394D", zerolinecolor="#3D5066", tickfont=dict(color=MUTED), title_font=dict(color=MUTED), automargin=True, showline=False)
    st.plotly_chart(fig, theme=None, width="stretch", key=key, config={"displayModeBar":False,"responsive":True})

def ranked_chart(data, key, height=390, *, scrollable=False):
    d=data.sort_values("Risk_Skoru",ascending=False,kind="stable").iloc[::-1]
    fig=go.Figure(go.Bar(
        x=d["Risk_Skoru"],y=d["Ilce"],orientation="h",marker_color=d["Risk_Seviyesi"].map(RENKLER),
        text=[fmt(v,1) for v in d["Risk_Skoru"]],textposition=["inside" if v>=88 else "outside" for v in d["Risk_Skoru"]],insidetextfont=dict(color=BG),outsidetextfont=dict(color=TEXT),cliponaxis=False,
        customdata=d["Risk_Seviyesi"],hovertemplate="%{y}<br>Risk: %{x:.2f}/100<br>%{customdata}<extra></extra>"
    ))
    fig.update_xaxes(range=[0,100],tickvals=[0,25,50,75,100],title="Risk skoru / 100")
    fig.update_yaxes(title=None,showgrid=False)
    fig.update_layout(bargap=.46,showlegend=False)
    if scrollable:
        fig.update_xaxes(fixedrange=True,side="top",title=None)
        fig.update_yaxes(fixedrange=True,dtick=1,type="category")
        with st.container(height=height,border=False):
            chart(fig,key,max(150,30*len(d)+54))
        return
    chart(fig,key,height)

def distribution(data, key, unit):
    counts=data["Risk_Seviyesi"].value_counts().reindex(LEVELS,fill_value=0)
    fig=go.Figure(go.Pie(labels=counts.index.tolist(),values=counts.tolist(),hole=.74,sort=False,
             marker=dict(colors=[RENKLER[v] for v in counts.index],line=dict(color=PANEL,width=3)),
             textinfo="none",hovertemplate="%{label} · %{value} "+unit+" (%{percent})<extra></extra>"))
    fig.add_annotation(text=f"<b>{len(data)}</b><br><span style='font-size:14px;color:{MUTED}'>{unit}</span>",x=.5,y=.5,showarrow=False,font=dict(size=25,color=TEXT))
    fig.update_layout(showlegend=False)
    chart(fig,key,248)
    items = ''.join(
        f'<div title="{escape(interval)} puan"><span class="gf-legend-item">'
        f'<span class="gf-dot" style="background:{RENKLER[level]}"></span>{level}</span>'
        f'<strong>{counts[level]} {unit}</strong></div>'
        for level,interval in zip(LEVELS,RANGES)
    )
    html(f'<div class="gf-risk-counts">{items}</div>')

def map_view(data,key,resources=False,height=420):
    m=folium.Map(location=data[["Enlem","Boylam"]].mean().tolist(),zoom_start=9,tiles=None,control_scale=True,prefer_canvas=True,zoom_snap=0.1,zoom_delta=0.5)
    folium.TileLayer("OpenStreetMap",name="OpenStreetMap",control=True,show=True).add_to(m)
    overlay=folium.FeatureGroup(name="Önerilen kaynaklar" if resources else "Risk göstergeleri",show=True).add_to(m)
    focus_key='focus_'+key+city
    options=['Tüm noktalar']+sorted(data.Ilce.tolist())
    if focus_key in st.session_state and st.session_state[focus_key] not in options:
        st.session_state[focus_key]=options[0]
    focus=st.selectbox('Haritada odaklan',options,key=focus_key)
    for _,i in data.iterrows():
        if key=='scenario_map' and focus!='Tüm noktalar' and focus!=i.Ilce:continue
        district=escape(str(i["Ilce"]))
        level=str(i["Risk_Seviyesi"])
        color=RENKLER.get(level,BLUE)
        loc=[float(i["Enlem"]),float(i["Boylam"])]
        details=f"""<div style="min-width:165px;font-family:Arial;color:#132131">
        <div style="font-weight:700;font-size:15px">{district}</div>
        <div style="margin:7px 0;font-weight:600">Risk: {fmt(i['Risk_Skoru'],2)}/100 · {escape(level)}</div>
        Sıcaklık: {fmt(i['Sicaklik'])} °C<br>Nem: %{fmt(i['Nem'])}<br>
        Rüzgâr: {fmt(i['Ruzgar'])} km/h<br>Yağış: {fmt(i['Yagis'],2)} mm"""
        if "Onerilen_Arac" in data:
            details+=f"<hr>Önerilen araç: {int(i['Onerilen_Arac'])}<br>Önerilen personel: {int(i['Onerilen_Personel'])}"
        if key=='scenario_map':
            details+=f"<hr>Önceki puan: {fmt(i['Mevcut_Risk'],2)}<br>Fark: {i['Risk_Degisimi']:+.2f} puan · {pct(i['Yuzde'])}"
        details+="</div>"
        popup=folium.Popup(details,max_width=285)
        if key=='scenario_map' and national and focus=='Tüm noktalar' and len(data)>14:
            delta=pct(i['Yuzde'])
            folium.CircleMarker(loc,radius=6,color='#112131',weight=1,fill=True,fill_color=('#F45F67' if i.Risk_Degisimi>0 else '#49CE92' if i.Risk_Degisimi<0 else BLUE),fill_opacity=.95,popup=popup,tooltip=f'{district} · {delta}').add_to(overlay)
        elif national and resources:
            value=int(i["Onerilen_Arac"])
            mark=str(value)
            tip=f"{district} · {value} araç · {int(i['Onerilen_Personel'])} personel"
            fg="#FFFFFF" if value else "#B6C4D2"
            bg="#17385A" if value else "#263341"
            size=22 if len(mark)>1 else 18
            badge=f'<div style="box-sizing:border-box;width:{size}px;height:{size}px;display:grid;place-items:center;background:{bg};border:2px solid {color};color:{fg};border-radius:50%;font:700 {11 if resources else 14}px Arial;box-shadow:0 1px 3px #0006">{mark}</div>'
            folium.Marker(loc,tooltip=tip,popup=popup,icon=folium.DivIcon(html=badge,icon_size=(size,size),icon_anchor=(size//2,size//2),class_name="gf-map-marker")).add_to(overlay)
        elif key=="scenario_map":
            change=float(i["Risk_Degisimi"])
            tint="#FF8894" if change>0 else "#70E0B0" if change<0 else "#D1D9E4"
            delta=pct(i['Yuzde'])
            badge=f'<div style="background:#102135;border:2px solid {color};border-radius:8px;text-align:center;color:{tint};font:700 14px/28px Arial">{delta}</div>'
            folium.Marker(loc,tooltip=f"{district} · {fmt(i['Mevcut_Risk'],2)} → {fmt(i['Risk_Skoru'],2)}",popup=popup,icon=folium.DivIcon(html=badge,icon_size=(66,32),icon_anchor=(33,16))).add_to(overlay)
        elif resources:
            amount=int(i["Onerilen_Arac"])
            marker=f'<div style="display:flex;align-items:center;justify-content:center;gap:4px;background:#172D43;color:#EAF3FF;border:2px solid {color};box-shadow:0 1px 5px #0008;border-radius:9px;width:49px;height:31px;font:700 13px Arial">{icon("truck",15)} {amount}</div>'
            folium.Marker(loc,popup=popup,tooltip=f"{district} · {amount} araç",icon=folium.DivIcon(html=marker,icon_size=(49,31),icon_anchor=(24,15),class_name="gf-map-marker")).add_to(overlay)
        else:
            folium.CircleMarker(loc,radius=(4+float(i["Risk_Skoru"])/22 if national else 7+float(i["Risk_Skoru"])/12),color="#263441",weight=2,fill=True,fill_color=color,fill_opacity=.78,popup=popup,tooltip=f"{district} · {fmt(i['Risk_Skoru'],2)}/100 · {escape(level)}").add_to(overlay)
    if focus in set(data.Ilce):
        lat,lon=data.loc[data.Ilce==focus,["Enlem","Boylam"]].iloc[0]
        m.fit_bounds([[lat-.22,lon-.28],[lat+.22,lon+.28]])
        folium.CircleMarker([lat,lon],radius=20,fill=False,weight=3,color="#186CCA",interactive=False).add_to(m)
    elif national: m.fit_bounds([[35.8,25.65],[42.2,44.85]],padding=(14,14))
    elif len(data)>1: m.fit_bounds(data[["Enlem","Boylam"]].values.tolist(),padding=(30,30))
    folium.LayerControl(position="topright",collapsed=True).add_to(m)
    st_folium(m,height=540 if national else height,use_container_width=True,key=key+city+focus+str(hash(data.to_csv(index=False))),returned_objects=[])
    st.caption(f"Haritada {1 if key=='scenario_map' and focus!='Tüm noktalar' else len(data)} {unit} merkezi • Noktalar yaklaşık merkezleri gösterir. Puanlar idari alan ortalaması değildir.")

def analysis_error(prefix, err):
    st.error(f"{prefix}. {err}")
    st.stop()

import requests, calendar
from datetime import date, timedelta, datetime, timezone
from io import BytesIO
from openpyxl import load_workbook
TR=timezone(timedelta(hours=3))
FIELDS=['temperature_2m','relative_humidity_2m','wind_speed_10m','precipitation']
NAMES=['Sicaklik','Nem','Ruzgar','Yagis']
# GeoNames TR CC BY 4.0 + Türkiye API. Administrative seats matched by province and district.
PLACES={"Adana": {"Aladağ": [37.5485, 35.39603], "Ceyhan": [37.02472, 35.8175], "Feke": [37.81446, 35.91233], "İmamoğlu": [37.26506, 35.65717], "Karaisalı": [37.25667, 35.05889], "Kozan": [37.45517, 35.81573], "Pozantı": [37.42778, 34.87167], "Saimbeyli": [37.98632, 36.09056], "Sarıçam": [37.15172, 35.50769], "Seyhan": [36.98747, 35.30592], "Tufanbeyli": [38.26333, 36.22056], "Yumurtalık": [36.76863, 35.78938], "Yüreğir": [36.97439, 35.35916]}, "Adıyaman": {"Besni": [37.69278, 37.86111], "Çelikhan": [38.0256, 38.23665], "Gerger": [38.02807, 39.03418], "Gölbaşı": [37.78361, 37.63667], "Kahta": [37.78552, 38.6237], "Merkez": [37.76441, 38.27629], "Samsat": [37.58194, 38.47417], "Sincik": [38.03645, 38.61257], "Tut": [37.79529, 37.9161]}, "Afyonkarahisar": {"Başmakçı": [37.89722, 30.01167], "Bayat": [38.98306, 30.92472], "Bolvadin": [38.71111, 31.04861], "Çay": [38.59167, 31.02861], "Çobanlar": [38.70139, 30.78278], "Dazkırı": [37.91861, 29.86056], "Dinar": [38.065, 30.16557], "Emirdağ": [39.01972, 31.15], "Evciler": [38.04139, 29.88667], "Hocalar": [38.57824, 29.96768], "İhsaniye": [39.02916, 30.41639], "İscehisar": [38.86194, 30.75028], "Kızılören": [38.25806, 30.15167], "Merkez": [38.75667, 30.54333], "Sandıklı": [38.46472, 30.26946], "Sinanpaşa": [38.74444, 30.24278], "Sultandağı": [38.53111, 31.22806], "Şuhut": [38.53111, 30.54583]}, "Ağrı": {"Diyadin": [39.54056, 43.67135], "Doğubayazıt": [39.54694, 44.08417], "Eleşkirt": [39.79803, 42.67574], "Hamur": [39.60561, 42.985], "Merkez": [39.71467, 43.04015], "Patnos": [39.22493, 42.85693], "Taşlıçay": [39.62966, 43.36878], "Tutak": [39.53854, 42.76587]}, "Amasya": {"Göynücek": [40.39917, 35.525], "Gümüşhacıköy": [40.87306, 35.21472], "Hamamözü": [40.78476, 35.0258], "Merkez": [40.65333, 35.83306], "Merzifon": [40.87333, 35.46306], "Suluova": [40.83129, 35.64788], "Taşova": [40.75972, 36.3225]}, "Ankara": {"Bala": [39.55422, 33.12344], "Beypazarı": [40.1675, 31.92111], "Çamlıdere": [40.48958, 32.47499], "Çubuk": [40.23861, 33.03222], "Elmadağ": [39.92083, 33.23083], "Etimesgut": [39.95328, 32.63285], "Evren": [39.02402, 33.80626], "Gölbaşı": [39.79043, 32.80903], "Haymana": [39.43212, 32.49732], "Kahramankazan": [40.23167, 32.68389], "Kalecik": [40.09722, 33.40833], "Kızılcahamam": [40.46972, 32.65056], "Mamak": [39.94044, 32.91012], "Nallıhan": [40.18593, 31.35179], "Polatlı": [39.57715, 32.14132], "Pursaklar": [40.03203, 32.89528]}, "Antalya": {"Akseki": [37.04861, 31.79], "Alanya": [36.54375, 31.99982], "Demre": [36.24444, 29.985], "Elmalı": [36.73583, 29.91775], "Finike": [36.295, 30.14056], "Gazipaşa": [36.26942, 32.31792], "Gündoğmuş": [36.81107, 32.00004], "İbradı": [37.09694, 31.59917], "Kepez": [36.91579, 30.70782], "Konyaaltı": [36.86644, 30.63031], "Korkuteli": [37.06498, 30.19565], "Kumluca": [36.37028, 30.28694], "Manavgat": [36.78672, 31.44086], "Muratpaşa": [36.89157, 30.76498], "Serik": [36.91748, 31.10463]}, "Artvin": {"Ardanuç": [41.11955, 42.06882], "Arhavi": [41.35121, 41.30456], "Borçka": [41.35792, 41.66579], "Hopa": [41.39046, 41.41966], "Kemalpaşa": [41.48336, 41.5275], "Merkez": [41.18161, 41.82172], "Murgul": [41.28049, 41.56438], "Şavşat": [41.25336, 42.35531], "Yusufeli": [40.82042, 41.53743]}, "Aydın": {"Bozdoğan": [37.67134, 28.31395], "Buharkent": [37.96397, 28.7427], "Çine": [37.61266, 28.05912], "Germencik": [37.87056, 27.60283], "İncirliova": [37.85222, 27.72361], "Karacasu": [37.72816, 28.60569], "Karpuzlu": [37.55861, 27.83528], "Koçarlı": [37.76113, 27.70583], "Köşk": [37.85333, 28.05167], "Kuşadası": [37.86014, 27.25713], "Kuyucak": [37.9133, 28.45917], "Nazilli": [37.91631, 28.32225], "Söke": [37.7482, 27.40614], "Sultanhisar": [37.88989, 28.15436], "Yenipazar": [37.82332, 28.19573]}, "Balıkesir": {"Ayvalık": [39.31927, 26.69341], "Balya": [39.74861, 27.57889], "Bandırma": [40.35222, 27.97667], "Bigadiç": [39.3925, 28.13111], "Burhaniye": [39.50041, 26.97269], "Dursunbey": [39.58596, 28.62568], "Edremit": [39.59611, 27.02444], "Erdek": [40.3996, 27.79348], "Gömeç": [39.39016, 26.84127], "Gönen": [40.1049, 27.65399], "Havran": [39.55833, 27.09833], "İvrindi": [39.58389, 27.48639], "Kepsut": [39.68889, 28.15222], "Manyas": [40.04639, 27.97], "Marmara": [40.58633, 27.55541], "Savaştepe": [39.38319, 27.65612], "Sındırgı": [39.24128, 28.17842], "Susurluk": [39.91361, 28.15778]}, "Bilecik": {"Bozüyük": [39.90778, 30.03667], "Gölpazarı": [40.28472, 30.31722], "İnhisar": [40.04932, 30.38521], "Merkez": [40.14192, 29.97932], "Osmaneli": [40.35722, 30.01417], "Pazaryeri": [39.99395, 29.90424], "Söğüt": [40.0143, 30.18486], "Yenipazar": [40.17833, 30.52]}, "Bingöl": {"Adaklı": [39.2262, 40.48283], "Genç": [38.74773, 40.55343], "Karlıova": [39.29044, 41.00594], "Kiğı": [39.31361, 40.35028], "Merkez": [38.88472, 40.49389], "Solhan": [38.96525, 41.05443], "Yedisu": [39.43277, 40.53368]}, "Bitlis": {"Adilcevaz": [38.79911, 42.73159], "Ahlat": [38.7489, 42.48007], "Güroymak": [38.5758, 42.01558], "Hizan": [38.22498, 42.4183], "Merkez": [38.40115, 42.10784], "Mutki": [38.40624, 41.92018], "Tatvan": [38.49221, 42.28269]}, "Bolu": {"Dörtdivan": [40.72052, 32.06314], "Gerede": [40.80083, 32.19694], "Göynük": [40.40028, 30.78833], "Kıbrıscık": [40.40778, 31.85194], "Mengen": [40.93877, 32.07642], "Merkez": [40.73583, 31.60611], "Mudurnu": [40.473, 31.20755], "Seben": [40.41134, 31.57359], "Yeniçağa": [40.77115, 32.03375]}, "Burdur": {"Ağlasun": [37.64944, 30.53417], "Altınyayla": [36.99722, 29.54579], "Bucak": [37.45917, 30.595], "Çavdır": [37.155, 29.69389], "Çeltikçi": [37.52947, 30.48028], "Gölhisar": [37.1459, 29.50876], "Karamanlı": [37.37301, 29.82308], "Kemer": [37.35222, 30.06306], "Merkez": [37.72028, 30.29083], "Tefenni": [37.30968, 29.77538], "Yeşilova": [37.50806, 29.75472]}, "Bursa": {"Büyükorhan": [39.77102, 28.88614], "Gemlik": [40.43094, 29.15969], "Gürsu": [40.21876, 29.19487], "Harmancık": [39.67611, 29.15528], "İnegöl": [40.07806, 29.51333], "İznik": [40.42861, 29.72111], "Karacabey": [40.21323, 28.3612], "Keles": [39.91361, 29.22944], "Kestel": [40.19828, 29.21237], "Mudanya": [40.37524, 28.8838], "Mustafakemalpaşa": [40.03815, 28.40866], "Nilüfer": [40.21401, 28.91567], "Orhaneli": [39.90333, 28.99056], "Orhangazi": [40.48917, 29.30889], "Osmangazi": [40.19671, 29.05935], "Yenişehir": [40.26444, 29.65306], "Yıldırım": [40.18851, 29.10974]}, "Çanakkale": {"Ayvacık": [39.60111, 26.40472], "Bayramiç": [39.80862, 26.60983], "Biga": [40.22806, 27.24222], "Bozcaada": [39.835, 26.06972], "Çan": [40.03328, 27.05236], "Eceabat": [40.18416, 26.3574], "Ezine": [39.78561, 26.34083], "Gelibolu": [40.40836, 26.67174], "Gökçeada": [40.20107, 25.90902], "Lapseki": [40.34417, 26.68556], "Merkez": [40.15552, 26.41271], "Yenice": [39.93083, 27.25806]}, "Çankırı": {"Atkaracalar": [40.81593, 33.07556], "Bayramören": [40.94329, 33.203], "Çerkeş": [40.81164, 32.89358], "Eldivan": [40.52975, 33.49903], "Ilgaz": [40.92511, 33.62586], "Kızılırmak": [40.34556, 33.98639], "Korgun": [40.73479, 33.51844], "Kurşunlu": [40.84101, 33.26028], "Merkez": [40.59995, 33.6153], "Orta": [40.6242, 33.10928], "Şabanözü": [40.48249, 33.28352], "Yapraklı": [40.75785, 33.77819]}, "Çorum": {"Alaca": [40.16833, 34.8425], "Bayat": [40.64583, 34.26139], "Boğazkale": [40.02191, 34.60947], "Dodurga": [40.85489, 34.80703], "İskilip": [40.73528, 34.47389], "Kargı": [41.13373, 34.48744], "Laçin": [40.77486, 34.88068], "Mecitözü": [40.52, 35.29528], "Merkez": [40.54889, 34.95333], "Oğuzlar": [40.75353, 34.70275], "Ortaköy": [40.27352, 35.25175], "Osmancık": [40.97818, 34.8047], "Sungurlu": [40.1675, 34.37389], "Uğurludağ": [40.44631, 34.45259]}, "Denizli": {"Acıpayam": [37.42385, 29.34941], "Babadağ": [37.80764, 28.85665], "Baklan": [37.97694, 29.60861], "Bekilli": [38.23105, 29.4197], "Beyağaç": [37.23526, 28.89612], "Bozkurt": [37.82417, 29.60972], "Buldan": [38.045, 28.83056], "Çal": [38.08361, 29.39889], "Çameli": [37.07611, 29.34472], "Çardak": [37.82694, 29.66833], "Çivril": [38.30139, 29.73861], "Güney": [38.15444, 29.06778], "Honaz": [37.7573, 29.26996], "Kale": [37.43917, 28.84528], "Merkezefendi": [37.80544, 29.04236], "Pamukkale": [37.7912, 29.10141], "Sarayköy": [37.92448, 28.92516], "Serinhisar": [37.58105, 29.26639], "Tavas": [37.57351, 29.07058]}, "Diyarbakır": {"Bağlar": [37.91375, 40.20584], "Bismil": [37.84514, 40.65931], "Çermik": [38.13538, 39.445], "Çınar": [37.72226, 40.40696], "Çüngüş": [38.20798, 39.28554], "Dicle": [38.36571, 40.0645], "Eğil": [38.25748, 40.07435], "Ergani": [38.26899, 39.75446], "Hani": [38.40741, 40.38578], "Hazro": [38.24903, 40.77129], "Kayapınar": [37.93733, 40.17756], "Kocaköy": [38.28889, 40.49786], "Kulp": [38.49754, 41.00668], "Lice": [38.45821, 40.63888], "Silvan": [38.13708, 41.00817], "Sur": [37.91351, 40.22859], "Yenişehir": [37.94146, 40.13801]}, "Edirne": {"Enez": [40.72472, 26.0825], "Havsa": [41.54898, 26.82207], "İpsala": [40.92115, 26.38273], "Keşan": [40.85525, 26.63266], "Lalapaşa": [41.83951, 26.73561], "Meriç": [41.19183, 26.42097], "Merkez": [41.67719, 26.55597], "Süloğlu": [41.76901, 26.90999], "Uzunköprü": [41.26914, 26.68598]}, "Elazığ": {"Ağın": [38.94383, 38.71499], "Alacakaya": [38.46201, 39.86234], "Arıcak": [38.5634, 40.1248], "Baskil": [38.56866, 38.81634], "Karakoçan": [38.95178, 40.02706], "Keban": [38.7938, 38.73517], "Kovancılar": [38.71882, 39.86268], "Maden": [38.38669, 39.66408], "Merkez": [38.67431, 39.22321], "Palu": [38.69135, 39.91984], "Sivrice": [38.44223, 39.30938]}, "Erzincan": {"Çayırlı": [39.80775, 40.028], "İliç": [39.45654, 38.56474], "Kemah": [39.59606, 39.02329], "Kemaliye": [39.26288, 38.49674], "Merkez": [39.73919, 39.49015], "Otlukbeli": [39.97, 40.01872], "Refahiye": [39.89315, 38.76607], "Tercan": [39.77709, 40.37783], "Üzümlü": [39.70947, 39.70015]}, "Erzurum": {"Çat": [39.61398, 40.97824], "Hınıs": [39.35766, 41.69253], "Horasan": [40.03885, 42.16366], "İspir": [40.47981, 40.99373], "Karaçoban": [39.34364, 42.09918], "Karayazı": [39.69604, 42.14277], "Köprüköy": [39.966, 41.86844], "Narman": [40.34449, 41.86088], "Oltu": [40.53945, 41.98722], "Olur": [40.82165, 42.13055], "Palandöken": [39.88898, 41.28055], "Pasinler": [39.97975, 41.66997], "Pazaryolu": [40.41142, 40.7678], "Şenkaya": [40.55652, 42.34266], "Tekman": [39.64111, 41.50542], "Tortum": [40.28892, 41.54096], "Uzundere": [40.53218, 41.53832], "Yakutiye": [39.89821, 41.26916]}, "Eskişehir": {"Alpu": [39.76903, 30.9606], "Beylikova": [39.68694, 31.20556], "Çifteler": [39.38306, 31.03917], "Günyüzü": [39.38345, 31.80995], "Han": [39.15917, 30.86139], "İnönü": [39.81534, 30.14549], "Mahmudiye": [39.49778, 30.98722], "Mihalgazi": [40.02621, 30.57707], "Mihalıççık": [39.86594, 31.49572], "Odunpazarı": [39.76821, 30.53538], "Sarıcakaya": [40.03686, 30.62675], "Seyitgazi": [39.44472, 30.69472], "Sivrihisar": [39.45037, 31.53409], "Tepebaşı": [39.81091, 30.52551]}, "Gaziantep": {"Araban": [37.42667, 37.689], "İslahiye": [37.025, 36.63056], "Karkamış": [36.83452, 37.9983], "Nizip": [37.00972, 37.79417], "Nurdağı": [37.16821, 36.73623], "Oğuzeli": [36.96572, 37.51339], "Şahinbey": [37.04836, 37.34371], "Şehitkamil": [37.07962, 37.38003], "Yavuzeli": [37.31772, 37.56824]}, "Giresun": {"Alucra": [40.32021, 38.7641], "Bulancak": [40.93805, 38.23148], "Çamoluk": [40.12732, 38.73006], "Çanakçı": [40.91139, 38.98813], "Dereli": [40.7389, 38.44337], "Doğankent": [40.8075, 38.91722], "Espiye": [40.94705, 38.70299], "Eynesil": [41.06436, 39.14274], "Görele": [41.03083, 39.00306], "Güce": [40.8932, 38.7982], "Keşap": [40.91032, 38.5013], "Merkez": [40.91698, 38.38741], "Piraziz": [40.95178, 38.124], "Şebinkarahisar": [40.28833, 38.42361], "Tirebolu": [41.00694, 38.81389], "Yağlıdere": [40.85672, 38.62035]}, "Gümüşhane": {"Kelkit": [40.12682, 39.43424], "Köse": [40.20692, 39.64626], "Kürtün": [40.69516, 39.09468], "Merkez": [40.46001, 39.47176], "Şiran": [40.19064, 39.11747], "Torul": [40.55071, 39.28344]}, "Hakkari": {"Çukurca": [37.24806, 43.61361], "Merkez": [37.57444, 43.74083], "Şemdinli": [37.30514, 44.5742], "Yüksekova": [37.57362, 44.28716]}, "Hatay": {"Altınözü": [36.11554, 36.24827], "Antakya": [36.20655, 36.15722], "Arsuz": [36.41305, 35.89033], "Belen": [36.48866, 36.19489], "Dörtyol": [36.83917, 36.23025], "Erzin": [36.95348, 36.19839], "Hassa": [36.79944, 36.51778], "İskenderun": [36.58718, 36.17347], "Kırıkhan": [36.49939, 36.35755], "Kumlu": [36.36353, 36.45502], "Payas": [36.756, 36.21432], "Reyhanlı": [36.26791, 36.56747], "Samandağ": [36.08012, 35.97603], "Yayladağı": [35.9025, 36.06272]}, "Isparta": {"Aksu": [37.79889, 31.07111], "Atabey": [37.95083, 30.63861], "Gelendost": [38.12083, 31.01528], "Gönen": [37.95639, 30.5114], "Keçiborlu": [37.9425, 30.30222], "Merkez": [37.76444, 30.55222], "Senirkent": [38.10444, 30.54861], "Sütçüler": [37.49737, 30.97727], "Şarkikaraağaç": [38.07944, 31.36639], "Uluborlu": [38.07825, 30.45019], "Yalvaç": [38.29556, 31.17778], "Yenişarbademli": [37.70778, 31.38639]}, "Mersin": {"Anamur": [36.07508, 32.83691], "Çamlıyayla": [37.16652, 34.59296], "Erdemli": [36.60498, 34.30836], "Gülnar": [36.34148, 33.39921], "Mezitli": [36.74541, 34.52256], "Mut": [36.64389, 33.43885], "Silifke": [36.37778, 33.93444], "Tarsus": [36.91766, 34.89277]}, "İstanbul": {"Adalar": [40.86778, 29.13306], "Başakşehir": [41.106, 28.791], "Büyükçekmece": [41.02072, 28.58502], "Çekmeköy": [41.04118, 29.17838], "Pendik": [40.8775, 29.2725], "Silivri": [41.07393, 28.24644], "Şile": [41.17891, 29.61085], "Ümraniye": [41.03291, 29.10137]}, "İzmir": {"Aliağa": [38.79975, 26.97203], "Bayraklı": [38.46717, 27.16384], "Bornova": [38.47921, 27.2399], "Buca": [38.3983, 27.16662], "Çeşme": [38.32614, 26.30574], "Dikili": [39.071, 26.89017], "Foça": [38.6703, 26.75656], "Gaziemir": [38.32392, 27.12918], "Karaburun": [38.6364, 26.51094], "Karşıyaka": [38.45772, 27.1142], "Kemalpaşa": [38.42621, 27.41731], "Kınık": [39.08722, 27.38333], "Kiraz": [38.23056, 28.20444], "Menderes": [38.24963, 27.13429], "Menemen": [38.60754, 27.06938], "Ödemiş": [38.2278, 27.96955], "Seferihisar": [38.1975, 26.83881], "Tire": [38.08877, 27.73508], "Torbalı": [38.182, 27.335], "Urla": [38.32292, 26.76403]}, "Kars": {"Akyaka": [40.74093, 43.61432], "Arpaçay": [40.84522, 43.32747], "Digor": [40.36896, 43.40997], "Kağızman": [40.15669, 43.13424], "Merkez": [40.59825, 43.08548], "Sarıkamış": [40.32769, 42.58705], "Selim": [40.45772, 42.78287], "Susuz": [40.7791, 43.12769]}, "Kastamonu": {"Abana": [41.97858, 34.011], "Ağlı": [41.68602, 33.55383], "Araç": [41.24222, 33.32767], "Azdavay": [41.64267, 33.3], "Bozkurt": [41.95769, 34.01087], "Cide": [41.89211, 33.00439], "Çatalzeytin": [41.95314, 34.21627], "Daday": [41.47866, 33.46667], "Devrekani": [41.60303, 33.83922], "Doğanyurt": [42.00457, 33.46029], "Hanönü": [41.62705, 34.46667], "İhsangazi": [41.20432, 33.55455], "İnebolu": [41.97893, 33.76012], "Küre": [41.80578, 33.71161], "Merkez": [41.37805, 33.77528], "Pınarbaşı": [41.60388, 33.11099], "Seydiler": [41.62005, 33.71815], "Şenpazar": [41.8089, 33.23135], "Taşköprü": [41.5098, 34.21414], "Tosya": [41.01545, 34.04013]}, "Kayseri": {"Akkışla": [39.00222, 36.17381], "Bünyan": [38.8463, 35.86033], "Develi": [38.39056, 35.49222], "Felahiye": [39.09056, 35.56722], "Hacılar": [38.64386, 35.45127], "İncesu": [38.6224, 35.18261], "Kocasinan": [38.74973, 35.47145], "Melikgazi": [38.71928, 35.45305], "Özvatan": [39.1069, 35.69994], "Pınarbaşı": [38.72285, 36.39314], "Sarıoğlan": [39.07694, 35.96671], "Sarız": [38.47917, 36.49898], "Talas": [38.6908, 35.5538], "Tomarza": [38.44722, 35.79917], "Yahyalı": [38.10228, 35.35704], "Yeşilhisar": [38.35232, 35.08873]}, "Kırklareli": {"Babaeski": [41.42809, 27.0966], "Kofçaz": [41.94481, 27.15829], "Lüleburgaz": [41.40173, 27.35746], "Merkez": [41.73508, 27.22521], "Pehlivanköy": [41.34812, 26.92522], "Pınarhisar": [41.6271, 27.51481], "Vize": [41.57629, 27.76732]}, "Kırşehir": {"Akçakent": [39.62278, 34.09583], "Akpınar": [39.45005, 33.96484], "Boztepe": [39.26972, 34.26111], "Çiçekdağı": [39.60694, 34.40861], "Kaman": [39.3575, 33.72389], "Merkez": [39.14583, 34.16389], "Mucur": [39.06147, 34.38286]}, "Kocaeli": {"Çayırova": [40.83444, 29.4], "Derince": [40.75694, 29.81472], "Gebze": [40.80276, 29.43068], "Gölcük": [40.71501, 29.81824], "İzmit": [40.76499, 29.92928], "Kandıra": [41.07, 30.15262], "Karamürsel": [40.69129, 29.61649], "Kartepe": [40.7522, 30.02349], "Körfez": [40.76704, 29.78275]}, "Konya": {"Ahırlı": [37.23874, 32.11881], "Akören": [37.45345, 32.3707], "Akşehir": [38.3575, 31.41639], "Altınekin": [38.30778, 32.86861], "Beyşehir": [37.67735, 31.72458], "Bozkır": [37.18963, 32.24736], "Cihanbeyli": [38.66072, 32.92437], "Çeltik": [39.02444, 31.79056], "Çumra": [37.5732, 32.77446], "Derbent": [38.01422, 32.01639], "Derebucak": [37.39179, 31.50918], "Doğanhisar": [38.1463, 31.67648], "Emirgazi": [37.90222, 33.83722], "Güneysınır": [37.26944, 32.72898], "Hadim": [36.98776, 32.45674], "Halkapınar": [37.43394, 34.18743], "Hüyük": [37.95388, 31.59639], "Ilgın": [38.27917, 31.91389], "Kadınhanı": [38.23972, 32.21139], "Karapınar": [37.71596, 33.55064], "Karatay": [37.86726, 32.52863], "Kulu": [39.09513, 33.07989], "Meram": [37.82985, 32.46777], "Sarayönü": [38.26201, 32.40457], "Selçuklu": [37.8842, 32.49222], "Seydişehir": [37.41926, 31.84527], "Taşkent": [36.9243, 32.49131], "Tuzlukçu": [38.47778, 31.62639], "Yalıhüyük": [37.30077, 32.08548], "Yunak": [38.81418, 31.73223]}, "Kütahya": {"Altıntaş": [39.05972, 30.10917], "Aslanapa": [39.21581, 29.8699], "Çavdarhisar": [39.19344, 29.61915], "Domaniç": [39.80194, 29.60918], "Dumlupınar": [38.85408, 29.9772], "Emet": [39.343, 29.25847], "Gediz": [38.99389, 29.39131], "Hisarcık": [39.25057, 29.23116], "Merkez": [39.42417, 29.98333], "Pazarlar": [38.995, 29.12583], "Simav": [39.0882, 28.97767], "Şaphane": [39.0273, 29.22218], "Tavşanlı": [39.54237, 29.49866]}, "Malatya": {"Akçadağ": [38.33899, 37.97021], "Arapgir": [39.04117, 38.49516], "Arguvan": [38.77375, 38.26328], "Battalgazi": [38.42286, 38.3585], "Darende": [38.54583, 37.50583], "Doğanşehir": [38.08574, 37.87116], "Doğanyol": [38.30746, 39.03431], "Hekimhan": [38.81622, 37.92882], "Kale": [38.41538, 38.77092], "Kuluncak": [38.87656, 37.66279], "Pütürge": [38.19923, 38.86296], "Yazıhan": [38.59292, 38.17327]}, "Manisa": {"Ahmetli": [38.5196, 27.93865], "Akhisar": [38.91852, 27.84006], "Alaşehir": [38.35083, 28.51718], "Demirci": [39.04607, 28.65889], "Gölmarmara": [38.71389, 27.91417], "Gördes": [38.93278, 28.28942], "Kırkağaç": [39.10638, 27.66925], "Köprübaşı": [38.74972, 28.40472], "Kula": [38.54726, 28.64976], "Salihli": [38.48258, 28.14774], "Sarıgöl": [38.23953, 28.69663], "Saruhanlı": [38.73455, 27.56811], "Selendi": [38.74444, 28.86778], "Soma": [39.18554, 27.60945], "Turgutlu": [38.49533, 27.6997]}, "Kahramanmaraş": {"Afşin": [38.24769, 36.91399], "Andırın": [37.57757, 36.35492], "Çağlayancerit": [37.74523, 37.28618], "Ekinözü": [38.05974, 37.18786], "Elbistan": [38.20591, 37.1983], "Göksun": [38.02096, 36.4973], "Nurhak": [37.96366, 37.44047], "Türkoğlu": [37.38649, 36.84262]}, "Mardin": {"Dargeçit": [37.54616, 41.71652], "Derik": [37.36336, 40.26473], "Kızıltepe": [37.18836, 40.57723], "Mazıdağı": [37.47801, 40.48152], "Midyat": [37.41908, 41.33909], "Nusaybin": [37.07028, 41.21465], "Ömerli": [37.39903, 40.95442], "Savur": [37.53544, 40.87876], "Yeşilli": [37.33813, 40.81739]}, "Muğla": {"Bodrum": [37.03833, 27.42917], "Dalaman": [36.76591, 28.8028], "Fethiye": [36.64038, 29.12758], "Kavaklıdere": [37.44463, 28.36276], "Marmaris": [36.855, 28.27417], "Menteşe": [37.11667, 28.26667], "Milas": [37.31639, 27.78389], "Ortaca": [36.83915, 28.76457], "Ula": [37.10491, 28.41667], "Yatağan": [37.34025, 28.14279]}, "Muş": {"Bulanık": [39.08656, 42.27158], "Korkut": [38.7339, 41.78396], "Malazgirt": [39.1465, 42.53536], "Merkez": [38.73163, 41.48482], "Varto": [39.17375, 41.45402]}, "Nevşehir": {"Acıgöl": [38.55028, 34.50917], "Avanos": [38.715, 34.84667], "Derinkuyu": [38.3751, 34.73419], "Gülşehir": [38.74594, 34.62524], "Hacıbektaş": [38.94077, 34.5577], "Kozaklı": [39.22139, 34.85056], "Merkez": [38.625, 34.71222], "Ürgüp": [38.6296, 34.91199]}, "Niğde": {"Altunhisar": [37.99159, 34.37334], "Bor": [37.89056, 34.55889], "Çamardı": [37.83222, 34.98139], "Çiftlik": [38.1758, 34.48535], "Merkez": [37.96583, 34.67935], "Ulukışla": [37.54776, 34.48528]}, "Ordu": {"Akkuş": [40.79306, 37.01639], "Altınordu": [40.98404, 37.87348], "Aybastı": [40.68667, 37.39917], "Çamaş": [40.902, 37.52786], "Çatalpınar": [40.87899, 37.45351], "Çaybaşı": [41.01711, 37.09796], "Fatsa": [41.02886, 37.49977], "Gölköy": [40.68689, 37.61544], "Gülyalı": [40.96153, 38.04937], "Gürgentepe": [40.78995, 37.60073], "İkizce": [41.05833, 37.08028], "Kabadüz": [40.86096, 37.8847], "Kabataş": [40.75, 37.45], "Korgan": [40.82472, 37.34667], "Kumru": [40.87444, 37.26389], "Mesudiye": [40.45446, 37.77353], "Perşembe": [41.06556, 37.77139], "Ulubey": [40.86863, 37.75405], "Ünye": [41.14049, 37.28851]}, "Rize": {"Ardeşen": [41.19064, 40.97935], "Çamlıhemşin": [41.04765, 40.99996], "Çayeli": [41.08609, 40.72213], "Derepazarı": [41.02398, 40.42332], "Fındıklı": [41.269, 41.14002], "Güneysu": [40.9813, 40.60465], "Hemşin": [41.04777, 40.8984], "İkizdere": [40.77484, 40.55227], "İyidere": [41.01192, 40.36185], "Kalkandere": [40.92046, 40.43692], "Merkez": [41.02083, 40.52194], "Pazar": [41.18019, 40.88663]}, "Sakarya": {"Adapazarı": [40.78056, 30.40333], "Akyazı": [40.685, 30.62222], "Arifiye": [40.70036, 30.35076], "Erenler": [40.75504, 30.39344], "Ferizli": [40.94082, 30.48583], "Geyve": [40.5075, 30.2925], "Hendek": [40.79944, 30.74806], "Karapürçek": [40.64194, 30.53944], "Karasu": [41.10442, 30.69664], "Kaynarca": [41.03083, 30.3075], "Kocaali": [41.05336, 30.85278], "Pamukova": [40.5081, 30.16732], "Sapanca": [40.69141, 30.26738], "Serdivan": [40.77376, 30.38006], "Söğütlü": [40.9059, 30.47448], "Taraklı": [40.39694, 30.49278]}, "Samsun": {"Alaçam": [41.60556, 35.59806], "Asarcık": [41.03556, 36.23556], "Ayvacık": [40.99111, 36.63139], "Bafra": [41.56787, 35.90311], "Çarşamba": [41.19889, 36.72194], "Havza": [40.97056, 35.66222], "İlkadım": [41.28732, 36.29046], "Kavak": [41.07833, 36.0425], "Ladik": [40.91056, 35.89194], "Salıpazarı": [41.08398, 36.8304], "Tekkeköy": [41.21167, 36.46], "Terme": [41.20917, 36.97389], "Vezirköprü": [41.14361, 35.45472], "Yakakent": [41.6325, 35.52889]}, "Siirt": {"Baykan": [38.15754, 41.7733], "Eruh": [37.7491, 42.17964], "Kurtalan": [37.92533, 41.68493], "Merkez": [37.9293, 41.94134], "Pervari": [37.93573, 42.54927], "Şirvan": [38.06251, 42.02517], "Tillo": [37.94911, 42.0121]}, "Sinop": {"Ayancık": [41.94472, 34.58611], "Boyabat": [41.46889, 34.76667], "Dikmen": [41.65, 35.26667], "Durağan": [41.41583, 35.05444], "Erfelek": [41.87926, 34.91838], "Gerze": [41.80361, 35.20111], "Merkez": [42.02683, 35.16253], "Saraydüzü": [41.32865, 34.84686], "Türkeli": [41.94764, 34.33861]}, "Sivas": {"Akıncılar": [40.07172, 38.3433], "Altınyayla": [39.27249, 36.75098], "Divriği": [39.371, 38.1137], "Doğanşar": [40.20841, 37.53123], "Gemerek": [39.18342, 36.07189], "Gölova": [40.06194, 38.60667], "Gürün": [38.72225, 37.27097], "Hafik": [39.85639, 37.38639], "İmranlı": [39.87544, 38.11358], "Kangal": [39.23354, 37.39111], "Koyulhisar": [40.30184, 37.82336], "Merkez": [39.74833, 37.01611], "Suşehri": [40.16005, 38.08413], "Şarkışla": [39.35186, 36.40976], "Ulaş": [39.44492, 37.039], "Yıldızeli": [39.86639, 36.59889], "Zara": [39.89778, 37.75833]}, "Tekirdağ": {"Çorlu": [41.16069, 27.80093], "Hayrabolu": [41.21311, 27.10688], "Kapaklı": [41.32912, 27.98064], "Malkara": [40.89105, 26.90201], "Marmaraereğlisi": [40.96907, 27.95503], "Muratlı": [41.17216, 27.4992], "Saray": [41.44249, 27.92062], "Şarköy": [40.61395, 27.11563]}, "Tokat": {"Almus": [40.37583, 36.90444], "Artova": [40.11578, 36.3001], "Başçiftlik": [40.54694, 37.16917], "Erbaa": [40.66889, 36.5675], "Merkez": [40.31389, 36.55444], "Niksar": [40.59167, 36.95167], "Pazar": [40.27652, 36.28347], "Reşadiye": [40.39194, 37.3375], "Sulusaray": [39.99389, 36.08404], "Turhal": [40.3875, 36.08111], "Yeşilyurt": [40.0064, 36.22069], "Zile": [40.30306, 35.88639]}, "Trabzon": {"Akçaabat": [41.02121, 39.57146], "Araklı": [40.93854, 40.05842], "Arsin": [40.95271, 39.92674], "Beşikdüzü": [41.05202, 39.23294], "Çarşıbaşı": [41.08278, 39.38278], "Çaykara": [40.74267, 40.23175], "Dernekpazarı": [40.79658, 40.2446], "Düzköy": [40.87461, 39.41536], "Hayrat": [40.8853, 40.36495], "Köprübaşı": [40.80692, 40.11439], "Maçka": [40.81072, 39.60465], "Of": [40.94055, 40.25918], "Sürmene": [40.90588, 40.12792], "Şalpazarı": [40.93826, 39.19006], "Tonya": [40.88402, 39.28486], "Vakfıkebir": [41.04583, 39.27639], "Yomra": [40.95326, 39.85546]}, "Tunceli": {"Çemişgezek": [39.05539, 38.90754], "Hozat": [39.10029, 39.20816], "Mazgirt": [39.01783, 39.60064], "Merkez": [39.09921, 39.54351], "Nazımiye": [39.17986, 39.82843], "Ovacık": [39.35259, 39.2089], "Pertek": [38.86574, 39.32273]}, "Şanlıurfa": {"Akçakale": [36.71111, 38.9475], "Birecik": [37.02577, 37.97841], "Bozova": [37.3625, 38.52667], "Ceylanpınar": [36.84722, 40.05], "Halfeti": [37.24529, 37.86874], "Harran": [36.86, 39.03139], "Hilvan": [37.58687, 38.95505], "Karaköprü": [37.20361, 38.79944], "Siverek": [37.75503, 39.31667], "Suruç": [36.97612, 38.42533], "Viranşehir": [37.22349, 39.75519]}, "Uşak": {"Banaz": [38.73707, 29.75194], "Eşme": [38.39976, 28.96905], "Karahallı": [38.32083, 29.53028], "Merkez": [38.67351, 29.4058], "Sivaslı": [38.49944, 29.68361], "Ulubey": [38.41987, 29.29129]}, "Van": {"Bahçesaray": [38.1246, 42.79825], "Başkale": [38.04526, 44.01718], "Çaldıran": [39.14317, 43.91068], "Çatak": [38.00293, 43.05243], "Edremit": [38.42069, 43.25889], "Erciş": [39.02587, 43.35964], "Gevaş": [38.2921, 43.10189], "Gürpınar": [38.32372, 43.40991], "Muradiye": [38.98568, 43.7531], "Özalp": [38.65455, 43.98869], "Saray": [38.64691, 44.16116]}, "Yozgat": {"Akdağmadeni": [39.66028, 35.88361], "Aydıncık": [40.12727, 35.28765], "Boğazlıyan": [39.18877, 35.24537], "Çandır": [39.24446, 35.51396], "Çayıralan": [39.30278, 35.64389], "Çekerek": [40.07306, 35.49472], "Kadışehri": [39.99568, 35.79193], "Merkez": [39.82, 34.80444], "Saraykent": [39.69361, 35.51111], "Sarıkaya": [39.49361, 35.37694], "Sorgun": [39.81012, 35.18596], "Şefaatli": [39.5043, 34.7563], "Yenifakılı": [39.21142, 35.00036], "Yerköy": [39.63806, 34.46722]}, "Zonguldak": {"Alaplı": [41.1814, 31.38514], "Çaycuma": [41.42639, 32.07556], "Devrek": [41.21917, 31.95583], "Ereğli": [41.28261, 31.41806], "Gökçebey": [41.30583, 32.14234], "Kilimli": [41.49111, 31.83861], "Kozlu": [41.43194, 31.74583], "Merkez": [41.45139, 31.79305]}, "Aksaray": {"Ağaçören": [38.87484, 33.91674], "Eskil": [38.40167, 33.41306], "Gülağaç": [38.39576, 34.34576], "Güzelyurt": [38.27722, 34.37194], "Merkez": [38.37255, 34.02537], "Ortaköy": [38.73728, 34.03866], "Sarıyahşi": [38.98349, 33.84136], "Sultanhanı": [38.2471, 33.54961]}, "Bayburt": {"Aydıntepe": [40.38325, 40.14272], "Demirözü": [40.16023, 39.89239], "Merkez": [40.25631, 40.22289]}, "Karaman": {"Ayrancı": [37.36127, 33.6883], "Başyayla": [36.75337, 32.68018], "Ermenek": [36.64043, 32.89179], "Kazımkarabekir": [37.23028, 32.95889], "Merkez": [37.18111, 33.215], "Sarıveliler": [36.69759, 32.61673]}, "Kırıkkale": {"Bahşılı": [39.80017, 33.43701], "Balışeyh": [39.91411, 33.72333], "Çelebi": [39.46418, 33.5241], "Delice": [39.95371, 34.02587], "Karakeçili": [39.59417, 33.37778], "Keskin": [39.67306, 33.61361], "Merkez": [39.84528, 33.50639], "Sulakyurt": [40.15733, 33.716], "Yahşihan": [39.85028, 33.45294]}, "Batman": {"Beşiri": [37.91573, 41.2865], "Gercüş": [37.56249, 41.37753], "Hasankeyf": [37.70612, 41.4048], "Kozluk": [38.19118, 41.47775], "Merkez": [37.88738, 41.13221], "Sason": [38.32767, 41.41377]}, "Şırnak": {"Beytüşşebap": [37.56318, 43.16583], "Cizre": [37.33024, 42.18484], "Güçlükonak": [37.46957, 41.90593], "İdil": [37.33481, 41.88944], "Merkez": [37.51393, 42.45432], "Silopi": [37.24379, 42.46345], "Uludere": [37.44074, 42.85236]}, "Bartın": {"Amasra": [41.74633, 32.38633], "Kurucaşile": [41.83781, 32.71621], "Merkez": [41.63583, 32.3375], "Ulus": [41.58417, 32.64139]}, "Ardahan": {"Çıldır": [41.12525, 43.13645], "Damal": [41.34145, 42.8368], "Göle": [40.78746, 42.60603], "Hanak": [41.23344, 42.84037], "Merkez": [41.10871, 42.70222], "Posof": [41.51111, 42.72917]}, "Iğdır": {"Aralık": [39.87278, 44.51917], "Merkez": [39.92371, 44.045], "Tuzluca": [40.03871, 43.65208]}, "Yalova": {"Altınova": [40.69495, 29.50986], "Armutlu": [40.51944, 28.82806], "Çınarcık": [40.64538, 29.1245], "Çiftlikköy": [40.66028, 29.32361], "Merkez": [40.65501, 29.27693], "Termal": [40.60739, 29.17306]}, "Karabük": {"Eflani": [41.42289, 32.95761], "Eskipazar": [40.94298, 32.53091], "Merkez": [41.20488, 32.62768], "Ovacık": [41.07661, 32.91994], "Safranbolu": [41.25083, 32.69417], "Yenice": [41.19962, 32.33133]}, "Kilis": {"Elbeyli": [36.67417, 37.46667], "Merkez": [36.71611, 37.115], "Musabeyli": [36.88639, 36.91861], "Polateli": [36.84137, 37.14407]}, "Osmaniye": {"Düziçi": [37.24216, 36.45484], "Hasanbeyli": [37.12838, 36.54608], "Kadirli": [37.37389, 36.09611], "Merkez": [37.07417, 36.24778], "Sumbas": [37.4513, 36.02349], "Toprakkale": [37.06855, 36.14661]}, "Düzce": {"Akçakoca": [41.08935, 31.12362], "Cumayeri": [40.87389, 30.95091], "Çilimli": [40.89361, 31.04917], "Gölyaka": [40.7769, 30.99587], "Gümüşova": [40.84694, 30.94111], "Kaynaşlı": [40.76917, 31.32211], "Merkez": [40.83889, 31.16389], "Yığılca": [40.95983, 31.44355]}}
IZ=ILCELER.Ilce.tolist()
PLACES['İzmir'].update({r.Ilce:[r.Enlem,r.Boylam] for r in ILCELER.itertuples()})

def weather(points,archive=False,**options):
    host='archive-api.open-meteo.com/v1/archive' if archive else 'api.open-meteo.com/v1/forecast'
    params=dict(latitude=','.join(str(x[1]) for x in points),longitude=','.join(str(x[2]) for x in points),timezone='Europe/Istanbul',**options)
    res=requests.get('https://'+host,params=params,timeout=(6,35))
    res.raise_for_status()
    obj=res.json()
    arr=obj if isinstance(obj,list) else [obj]
    if len(arr)!=len(points): raise ValueError('Eksik konum yanıtı')
    return arr
@st.cache_data(ttl=900,show_spinner=False,max_entries=50)
def now_data(points):
    fields=FIELDS+['wind_direction_10m']
    try:
        items=weather(points,current=','.join(fields))
        rows=[]
        for (name,lat,lon),item in zip(points,items):
            z=item['current']
            rows.append([name,lat,lon]+[z[f] for f in fields]+[z['time']])
        return pd.DataFrame(rows,columns=['Ilce','Enlem','Boylam']+NAMES+['Ruzgar_Yonu','Veri_Zamani'])
    except (requests.RequestException,KeyError,ValueError):
        if len(points)>10: raise
        return tum_ilcelerin_hava_durumu(pd.DataFrame(points,columns=['Ilce','Enlem','Boylam']))

PAGES=[("Genel Bakış","dashboard"), ("Stratejik Karar Merkezi","insights"),
       ("Kaynak Optimizasyonu","local_shipping"),("Senaryo Analizi","tune"),("Yıllara Göre Analiz","calendar_month"),("Kayıtlı Planlar","history"),("Raporlar","description")]
if st.session_state.get("geofire_page") not in dict(PAGES):
    st.session_state.geofire_page="Genel Bakış"

def select_page(page):
    st.session_state.geofire_page=page

CENTERS=[["Adana", 37.00167, 35.32889], ["Adıyaman", 37.76472, 38.27861], ["Afyonkarahisar", 38.75028, 30.55667], ["Ağrı", 39.71944, 43.05056], ["Amasya", 40.64972, 35.83528], ["Ankara", 39.92077, 32.85411], ["Antalya", 36.88414, 30.70563], ["Artvin", 41.18222, 41.81889], ["Aydın", 37.84444, 27.84556], ["Balıkesir", 39.64861, 27.8825], ["Bilecik", 40.14556, 29.97917], ["Bingöl", 38.885, 40.49861], ["Bitlis", 38.39528, 42.12361], ["Bolu", 40.73528, 31.60639], ["Burdur", 37.72111, 30.29056], ["Bursa", 40.18222, 29.06111], ["Çanakkale", 40.15556, 26.41444], ["Çankırı", 40.6, 33.61667], ["Çorum", 40.55056, 34.95556], ["Denizli", 37.77639, 29.08611], ["Diyarbakır", 37.91417, 40.23056], ["Edirne", 41.67083, 26.55556], ["Elazığ", 38.68056, 39.22639], ["Erzincan", 39.75, 39.5], ["Erzurum", 39.90861, 41.27694], ["Eskişehir", 39.77639, 30.52056], ["Gaziantep", 37.06667, 37.38333], ["Giresun", 40.91667, 38.4], ["Gümüşhane", 40.45, 39.48333], ["Hakkari", 37.58333, 43.73333], ["Hatay", 36.2, 36.16667], ["Isparta", 37.76667, 30.55], ["Mersin", 36.8, 34.63333], ["İstanbul", 41.01384, 28.94966], ["İzmir", 38.41885, 27.12872], ["Kars", 40.60833, 43.08333], ["Kastamonu", 41.38889, 33.78222], ["Kayseri", 38.73111, 35.47889], ["Kırklareli", 41.73333, 27.21667], ["Kırşehir", 39.14222, 34.17056], ["Kocaeli", 40.76667, 29.91667], ["Konya", 37.86667, 32.48333], ["Kütahya", 39.41667, 29.98333], ["Malatya", 38.355, 38.305], ["Manisa", 38.61361, 27.42694], ["Kahramanmaraş", 37.58333, 36.93333], ["Mardin", 37.31111, 40.74361], ["Muğla", 37.21667, 28.36667], ["Muş", 38.74444, 41.49611], ["Nevşehir", 38.62444, 34.72306], ["Niğde", 37.96667, 34.68333], ["Ordu", 40.98333, 37.88333], ["Rize", 41.02083, 40.52361], ["Sakarya", 40.76667, 30.41667], ["Samsun", 41.28639, 36.33139], ["Siirt", 37.94444, 41.93333], ["Sinop", 42.02361, 35.15306], ["Sivas", 39.74722, 37.0175], ["Tekirdağ", 40.98333, 27.51667], ["Tokat", 40.31667, 36.55], ["Trabzon", 41, 39.73333], ["Tunceli", 39.11667, 39.53333], ["Şanlıurfa", 37.15, 38.8], ["Uşak", 38.68333, 29.41667], ["Van", 38.5, 43.4], ["Yozgat", 39.81667, 34.81667], ["Zonguldak", 41.45, 31.8], ["Aksaray", 38.36667, 34.03333], ["Bayburt", 40.25, 40.21667], ["Karaman", 37.18333, 33.21667], ["Kırıkkale", 39.85, 33.51667], ["Batman", 37.88333, 41.13333], ["Şırnak", 37.51667, 42.46667], ["Bartın", 41.63333, 32.33333], ["Ardahan", 41.10833, 42.7], ["Iğdır", 39.91667, 44.03333], ["Yalova", 40.65, 29.26667], ["Karabük", 41.2, 32.63333], ["Kilis", 36.71667, 37.11667], ["Osmaniye", 37.06667, 36.25], ["Düzce", 40.83333, 31.16667]]
with st.sidebar:
    html(f'<div class="gf-brand"><div class="gf-brandmark">{icon("fire",27)}</div><div><div class="gf-brand-name">GeoFire-DSS</div><div class="gf-brand-sub">Yangın risk karar desteği</div></div></div>')
    national=st.selectbox('Harita kapsamı',['Türkiye geneli · 81 il','İlçe detayı'],key='scope').startswith('Türkiye')
    if national:
        city='Türkiye'
        points=[tuple(x) for x in CENTERS]
    else:
        city=st.selectbox('İl',sorted(PLACES),key='city')
        options=list(PLACES[city])
        with st.expander('İlçeleri düzenle'):
            selected=st.multiselect('İlçeler',options,default=IZ if city=='İzmir' else options,key='zones_'+city)
        points=[(city+' Merkez' if z=='Merkez' else z,*PLACES[city][z]) for z in selected]
    unit='il' if national else 'ilçe'
    label='İl' if national else 'İlçe'
    ETIKETLER['Ilce']=label
    ILCELER=pd.DataFrame(points,columns=['Ilce','Enlem','Boylam'])
    with st.expander('Kapsam ve veri kaynakları'):
        st.caption('Türkiye görünümünde her il için yaklaşık bir merkez noktası kullanılır. İlçe detayında eşleşen merkezler listelenir.')
        st.markdown('[GeoNames](https://download.geonames.org/export/dump/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [Türkiye API](https://turkiyeapi.dev) · [Open-Meteo](https://open-meteo.com/)')
    for page, symbol in PAGES:
        st.button(page,key="nav_"+symbol,icon=f":material/{symbol}:",width="stretch",type="primary" if st.session_state.geofire_page==page else "secondary",on_click=select_page,args=(page,))
    st.divider()
    if st.button("Verileri güncelle",icon=":material/refresh:",width="stretch",key="refresh"):
        st.cache_data.clear()
    status=st.empty()
    html('<div class="gf-footer">Beytullah Hurmanlı<br>GeoFire-DSS · v5.1 · 2026</div>')

if st.session_state.geofire_page == "Kayıtlı Planlar":
    plan_ekran.gecmis(report_preview, download)
    st.stop()

if st.session_state.geofire_page == "Stratejik Karar Merkezi":
    from strateji_ekran import goster
    goster(chart)
    st.stop()

if not points:
    st.info('En az bir ilçe seçin.')
    st.stop()
from arsiv import ROOT,load_history,season
import numpy as np
try:
    (provinces,causes,monthly,sources),db_status=load_history()
except Exception as e:
    st.error("Arşiv eksik. veri klasörünü ve SQL tablolarını denetleyin.")
    st.stop()
with st.sidebar:
    st.caption('Arşiv • '+db_status)
    if 'kurulamadı' in db_status:st.warning('Bağlantı ayarlarını kontrol edin.')
    if national:
        snapshot=st.toggle('Sabit örnek • 19.12.2026',value=False,help='Sunumdaki sonuçları yeniden üretmek için 00.45 TSİ kaydını kullanır.')
    else:snapshot=False
sayfa=st.session_state.geofire_page
months='Oca Şub Mar Nis May Haz Tem Ağu Eyl Eki Kas Ara'.split()
def pct(v):
    if pd.isna(v):return 'Tanımsız'
    return ('+' if v>0 else '−' if v<0 else '')+'%'+fmt(abs(v),1)
def tag(v):return f'{months[v.month-1]} {v.year}'
def level(d):
    d=d.copy()
    for f in ['Risk_Seviyesi','Mevcut_Seviye']:
        if f in d:d[f]=d[f].replace({'Kritik':'Yüksek'})
    d['Renk']=d.Risk_Seviyesi.map(RENKLER)
    return d
def mini(x,y,title,key,color=BLUE,digits=0,h=255,suffix=''):
    vals=[float(v) if pd.notna(v) else None for v in y]
    st.markdown('**'+title+'**')
    f=go.Figure(go.Bar(x=list(map(str,x)),y=vals,marker_color=color,text=[fmt(v,digits)+suffix if v is not None else '—' for v in vals],textposition='outside',cliponaxis=False,hovertemplate='%{x}<br>%{text}<extra></extra>'))
    f.update_xaxes(type='category',showgrid=False)
    f.update_yaxes(rangemode='tozero',range=[0,max(1,max([v or 0 for v in vals]+[0])*1.24)])
    chart(f,key,h)
def pair(d,x,cols,titles,key):
    for c,col,t,color in zip(st.columns(2),cols,titles,[BLUE,ACCENT]):
        with c,st.container(border=True):mini(d[x],d[col],t,key+col,color,1 if col=='hektar' else 0)
@st.cache_data(show_spinner=False)
def il_payi():
    """2026 Türkiye toplamının Temmuz 2026 ERA5 aylık risk ortalamasına göre il payları (model önerisi)."""
    from strateji import ornek_dagilim
    d=ornek_dagilim(load_history()[0][2])
    return {il:(int(r.onerilen_arac),int(r.onerilen_personel)) for il,r in d.iterrows()}
def sayi(x):
    return f'{int(x):,}'.replace(',','.')
def capacity(key):
    if national:
        v0,p0,kapsam=ARAZOZ_2026,PERSONEL_2026,'Türkiye'
    else:
        (v0,p0),kapsam=il_payi()[city],city
    a,b=st.columns(2)
    v=a.number_input('Planlanabilir araç (arazöz)',0,50000,int(st.session_state.get('fleet_'+kapsam,v0)),key=key+'v_'+kapsam)
    p=b.number_input('Planlanabilir personel',0,500000,int(st.session_state.get('staff_'+kapsam,p0)),key=key+'p_'+kapsam)
    st.session_state['fleet_'+kapsam]=v
    st.session_state['staff_'+kapsam]=p
    if national:
        st.caption(f'Başlangıç değerleri OGM 2026 yangın sezonu Türkiye toplamlarıdır: {sayi(v0)} arazöz ve {sayi(p0)} personel '
                   '(Tarım ve Orman Bakanlığı). Bakım, izin, mevcut görev ve zorunlu rezervleri çıkarıp kalan sayıları girin.')
    else:
        st.caption(f'Başlangıç değerleri {city} için model payıdır: 2026 Türkiye toplamı ({sayi(ARAZOZ_2026)} arazöz, '
                   f'{sayi(PERSONEL_2026)} personel) Temmuz 2026 aylık risk ortalamasına (ERA5) göre 81 ile dağıtıldığında {city} payı '
                   f'{sayi(v0)} arazöz ve {sayi(p0)} personeldir. İl envanteri resmî olarak yayımlanmaz. Yerel sayıyı biliyorsanız değiştirin.')
    return v,p
def pickplace(key):
    if not national:
        st.caption(city+' • Geçmiş veriler il merkezine ve il geneline aittir. İlçe geçmişi olarak kullanılamaz.')
        return city
    return st.selectbox('İl merkezi',sorted(monthly.il.unique()),key=key)
def risk_bars(labels, scores, key):
    """Show comparable scores, with ties determined at the displayed precision."""
    values=[round(float(v),1) for v in scores]
    best=max(values)
    colors=[ACCENT if v==best and best>min(values) else BLUE for v in values]
    fig=go.Figure(go.Bar(
        x=labels, y=values, marker_color=colors, marker_cornerradius=4,
        text=[fmt(v,1) for v in values], textposition='outside',
        textfont=dict(size=14,color=TEXT), cliponaxis=False,
        hovertemplate='%{x}<br>%{text} / 100 puan<extra></extra>'))
    fig.update_layout(showlegend=False,bargap=.35 if len(labels)>2 else .52)
    fig.update_xaxes(type='category',showgrid=False,fixedrange=True,tickangle=0,dtick=1)
    fig.update_yaxes(range=[0,100],tickvals=[0,25,50,75,100],fixedrange=True)
    chart(fig,key,270)
    return values

def history_plot():
    with st.container(border=True):
        a,b,c=st.columns([1.4,1,1])
        with a:place=pickplace('histcity')
        n=b.selectbox('Dönem uzunluğu',range(6,13),index=6,format_func=lambda v:f'{v} ay')
        data=monthly[monthly.il==place].sort_values('ay')
        end=c.selectbox('Son ay',list(data.ay.iloc[n-1:])[::-1],format_func=tag)
        d=data[data.ay<=end].tail(n).copy()
        d['oran']=100*d.yuksek/d.saat
        st.markdown(f'**{place} · Aylık ortalama risk puanı**')
        st.markdown(f"""<style>
        .st-key-monthly_view {{overflow-x:auto}}
        .st-key-monthly_view > div {{min-width:{n*52+44}px}}
        </style>""",unsafe_allow_html=True)
        with st.container(key='monthly_view'):
            scores=risk_bars([tag(t).replace(' ','<br>') for t in d.ay],d.puan,'monthly')
        names='Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık'.split()
        peaks=[f'{names[t.month-1]} {t.year}' for t,v in zip(d.ay,scores) if v==max(scores)]
        if len(peaks)==n:
            st.write(f'Tüm ayların ortalaması **{fmt(max(scores))} puan**.')
        else:
            period=', '.join(peaks[:-1])+' ve '+peaks[-1] if len(peaks)>1 else peaks[0]
            st.write(f'En yüksek ortalama **{fmt(max(scores))} puan** · {period}')
        download(d[['il','ay','puan','oran']].round({'puan': 2, 'oran': 2}),place+'_aylik.csv','Aylık veriyi indir')

def pages(d,key):
    n=len(d)
    if n<=10:return d
    z=st.selectbox('Sıralama aralığı',range(0,n,10),format_func=lambda k:f'{k+1}–{min(k+10,n)} / {n}',key=key)
    return d.iloc[z:z+10]
def years():
    st.markdown('## Yıllara göre analiz')
    mode=st.radio('Kapsam',['Türkiye • OGM','İl • OGM','İl merkezi • ERA5'],horizontal=True)
    if mode.startswith('Türkiye'):
        data=causes.groupby('yil',as_index=False)[['adet','hektar']].sum()
        st.caption('Türkiye • OGM 2025 Faaliyet Raporu, Tablo 16–17 • Alanlar tam hektar olarak yayımlanmıştır.')
    elif 'OGM' in mode:
        place=st.selectbox('İl seçin',sorted(provinces.il.unique()),index=0 if national else sorted(provinces.il.unique()).index(city))
        data=provinces[provinces.il==place]
        st.caption('OGM • 2021–2024 il tabloları. Kaynaktaki kısa çizgiler eksik değer olarak korunur. 2025 il düzeyi bu arşivde yoktur.')
    else:
        place=pickplace('yrplace')
        m=monthly[monthly.il==place].copy()
        m['yil']=m.ay.dt.year
        m['ayno']=m.ay.dt.month
        data=m[['yil']].drop_duplicates()
    ys=sorted(data.yil.unique().tolist())
    a,b=st.columns(2)
    y=b.selectbox('Karşılaştırma yılı',ys[1:][::-1],key='y'+mode)
    x=a.selectbox('Referans yılı',[i for i in ys if i<y][::-1],key='x'+mode)
    if 'ERA5' in mode:
        limit=int(m[m.yil==y].ayno.max())
        lo,hi=st.select_slider('Ortak aylar',range(1,limit+1),value=(1,limit),format_func=lambda v:months[v-1],key='range'+str(limit))
        d=m[m.yil.isin([x,y])&m.ayno.between(lo,hi)].copy()
        d['oran']=d.yuksek/d.saat*100
        f=go.Figure()
        for yr,color in [(x,BLUE),(y,ACCENT)]:
            g=d[d.yil==yr]
            f.add_bar(x=[months[i-1] for i in g.ayno],y=g.oran,name=str(yr),marker_color=color,text=[fmt(t)+'%' for t in g.oran],textposition='auto')
        st.markdown('**50 puan ve üzerindeki saatlerin aylık payı (%)**')
        f.update_yaxes(range=[0,100])
        chart(f,'era_years')
        s=d.groupby('yil')[['yuksek','saat']].sum()
        v=100*s.yuksek/s.saat
        note(f'{place} • {x} %{fmt(v[x])}  ·  {y} %{fmt(v[y])}  ·  Fark {fmt(v[y]-v[x])} yüzde puan. Her ayın kendi saat sayısı esas alınır.')
        download(d,'era5_aylar.csv','Aylık karşılaştırmayı indir')
        return
    r=data.set_index('yil')
    items=[]
    for field,nm,unit_,symbol in [('adet','Yangın sayısı','olay','fire'),('hektar','Yanan alan','ha','pin')]:
        v,u=r.loc[x,field],r.loc[y,field]
        diff=pct((u-v)/v*100) if pd.notna(v) and v!=0 and pd.notna(u) else 'Hesaplanamadı'
        items.extend([(nm+' · '+str(y),fmt(u,0 if field=='adet' else 1) if pd.notna(u) else '—',unit_,'OGM',symbol,BLUE),(nm+' farkı',diff,'',f'{x} → {y}','pulse',ACCENT)])
    kpis(items)
    pair(data,'yil',['adet','hektar'],['Yangın sayısı • adet','Yanan orman alanı • ha'],'yr')
    if mode.startswith('Türkiye'):
        st.markdown('**Yangınlar hangi nedenlerle çıktı?**')
        field=st.radio('Ölçü',['Olay sayısı','Yanan alan (ha)'],horizontal=True)
        f=go.Figure()
        for yr,color in [(x,BLUE),(y,ACCENT)]:
            t=causes[causes.yil==yr]
            v=t['adet' if field=='Olay sayısı' else 'hektar']
            f.add_bar(y=[n.replace(' / dikkatsizlik /',' / dikkatsizlik<br>/') for n in t.neden],x=v,name=str(yr),orientation='h',text=[fmt(z,0) for z in v],textposition='auto',marker_color=color)
        chart(f,'causes')
        data=causes
    download(data,'orman_yanginlari.csv','OGM verilerini indir')
    with st.expander('Veri kaynakları'):
        for row in sources.itertuples():st.markdown(f'[{row.baslik}]({row.url})')
if sayfa=='Yıllara Göre Analiz':
    years()
    st.stop()
origin='Open-Meteo'
try:
    if snapshot:raise ConnectionError()
    hava=now_data(points).copy()
    if set(hava.Ilce)!=set(ILCELER.Ilce) or len(hava)!=len(points) or hava[NAMES].isna().any().any():
        raise ValueError('Eksik veri')
except Exception:
    if not national:
        st.warning('İlçe meteorolojisine erişilemedi. Verileri güncelleyin veya il arşivini inceleyin.')
        history_plot()
        st.stop()
    hava=pd.read_csv(ROOT/'veri'/'ornek_an.csv')
    origin='Open-Meteo • arşiv örneği'
    if not snapshot:st.warning('Canlı bağlantı sağlanamadı. 19 Aralık 2026 saat 00.45 TSİ kaydı gösteriliyor.')
hava['Kapsam']=city
risk=level(risk_hesapla(hava))
stamp=str(hava.Veri_Zamani.min()).replace('T',' ')
status.caption(origin+' • '+stamp+' TSİ')

def support():
    page_header('Kaynak optimizasyonu','Planlanabilir kapasite ve seçili merkezdeki mevcut kaynakları karşılaştırın.')
    with st.container(border=True):
        a,p=capacity('cap')
        d=kaynak_optimizasyonu(risk,a,p)
        left,mid,right=st.columns([1.2,1,1])
        name=left.selectbox('İncelenen '+unit,sorted(d.Ilce.tolist()),key='at'+city)
        vehicle,staff=plan_ekran.hazir_girdisi(city, d.Ilce, name, mid, right)
        st.caption("Farklı merkezler seçerek hazır sayılarını girebilirsiniz. Bilinmeyeni boş bırakın. Kaydetmeden önce toplam kapasiteyi kontrol edin.")
    r=d[d.Ilce==name].iloc[0]
    w=max(r.Risk_Skoru,1)/d.Risk_Skoru.clip(lower=1).sum()
    def gap(title,local,goal,symbol):
        return (title,'—' if local is None else max(0,int(goal)-local),'','Mevcut sayı gerekli' if local is None else f'Hazır {local} · Hedef {int(goal)}',symbol,ACCENT)
    kpis([('Önerilen araç',sayi(r.Onerilen_Arac),'',f'{name} · {sayi(a)} araçtan','truck',BLUE),
        ('Önerilen personel',sayi(r.Onerilen_Personel),'',f'{name} · {sayi(p)} kişiden','people',BLUE),
        gap('Araç açığı',vehicle,r.Onerilen_Arac,'truck'),gap('Personel açığı',staff,r.Onerilen_Personel,'people')])
    note(f'{name} • {fmt(r.Risk_Skoru,2)} puan ({r.Risk_Seviyesi.lower()}) · {len(d)} merkezde {int(r.Oncelik_Sirasi)}. sıra. Ağırlık payı %{fmt(100*w,2)}. Kesirli hedef {fmt(w*a,2)} araç ve {fmt(w*p,2)} kişi. Çözücü tüm merkezlerin toplam sapmasını en aza indirir.')
    st.caption('Açık, hedefin hazır sayıyı aşan kısmıdır. Araç ve personel ayrı hesaplanır. Sevkten önce ekip bütünlüğünü, yol süresini ve diğer merkezlerin rezervini kontrol edin.')
    plan_ekran.kaydet(city,a,p,origin,hava,d)
    with st.container(border=True):
        place=name if national else city
        st.markdown('**'+place+' • Yazın mı, kışın mı daha fazla hazırlık gerekir?**')
        summer,winter=season(monthly,place)
        l,t=st.columns([1,1.25])
        with l:mini(['Yaz','Kış'],[summer,winter],'Yüksek puanlı saatlerin payı','seasons',[ACCENT,BLUE],1,180,'%')
        with t:
            st.markdown('**2023–2025 · İl merkezi**')
            st.write(f'Yaz %{fmt(summer,2)} · Kış %{fmt(winter,2)}')
            if abs(summer-winter)<0.01:st.write('Mevsim önceliği için belirgin bir fark yok.')
            else:st.write(f'{"Yaz" if summer>winter else "Kış"} döneminde pay {fmt(abs(summer-winter),2)} yüzde puan daha yüksek. Bu dönemin vardiya ve izin planını önce inceleyin.')
            st.caption('Haziran–ağustos ile aralık, ocak ve şubat karşılaştırılır. Kadro artışı için yerel iş yükü ve nöbet verisi gerekir.')
        z=provinces[provinces.il==place].sort_values('yil')
        st.caption(f'{place} ili • OGM kayıtları, olay sayısı ve yanan alan. Tarihsel bağlam sağlar, dağıtım ağırlığına katılmaz.')
        pair(z,'yil',['adet','hektar'],['Yangın sayısı','Yanan alan (ha)'],'local')
# Hazır senaryolar geçmişte yaşanmış saatlerin gerçek ERA5 kaydıdır (Open-Meteo arşivi).
# Günler: veri/senaryo_gunu.csv = MySQL senaryo_gunu.
AYLAR_TAM='Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık'.split()
SENARYOLAR={}
for _r in pd.read_csv(ROOT/'veri'/'senaryo_gunu.csv').itertuples():
    _z=datetime.fromisoformat(_r.zaman)
    SENARYOLAR[_r.ad]=(_z.date().isoformat(),_z.hour,f'{_z.day} {AYLAR_TAM[_z.month-1]} {_z.year}, {_z.hour:02d}.00 · {_r.aciklama}')
SENARYOLAR.update({'Geçen yıl bugün':(None,14,'Bir yıl önce bugün, 14.00'),
                   'Tarih seçeceğim':(None,14,'Seçtiğiniz gün ve saat'),
                   'Elle değişim':(None,None,'Sizin girdiğiniz varsayımsal değişim')})
@st.cache_data(ttl=86400,show_spinner='Geçmiş hava kaydı alınıyor…',max_entries=40)
def gecmis_hava(points,gun,saat):
    items=weather(points,archive=True,start_date=gun,end_date=gun,hourly=','.join(FIELDS))
    hedef=f'{gun}T{saat:02d}:00'
    rows=[]
    for (name,lat,lon),item in zip(points,items):
        h=item['hourly']
        i=h['time'].index(hedef)
        rows.append([name,lat,lon]+[h[f][i] for f in FIELDS]+[hedef])
    d=pd.DataFrame(rows,columns=['Ilce','Enlem','Boylam']+NAMES+['Veri_Zamani'])
    if d[NAMES].isna().any().any():raise ValueError('Eksik geçmiş kayıt')
    return d
ORNEK_HAVA='Sıcak ve kuru hava'


def senaryo_kartlari(row):
    """Aynı merkezdeki iki model sonucunu karşılaştırır."""
    cards=[]
    def kart(title, symbol, before, after, change, color, levels=None):
        left,right=levels or ('','')
        cards.append(
            f'<article class="sc-card"><div class="sc-name">{icon(symbol,18)}{title}</div>'
            f'<div class="sc-values"><div>Başlangıç<b>{before}</b>{left}</div>'
            f'<span aria-hidden="true">→</span><div>Senaryo<b>{after}</b>{right}</div></div>'
            f'<div class="sc-delta" style="color:{color}">{change}</div></article>'
        )

    d=row.Risk_Degisimi
    change=f'{fmt(abs(d),2)} puan '+('artış' if d>0 else 'düşüş') if d else 'Puan değişmedi'
    levels=[f'<small style="color:{RENKLER[x]}">{x}</small>' for x in (row.Mevcut_Seviye,row.Risk_Seviyesi)]
    kart('Risk puanı / 100','pulse',fmt(row.Mevcut_Risk,2),fmt(row.Risk_Skoru,2),change,
         ACCENT if d>0 else RENKLER['Düşük'] if d<0 else MUTED,levels)
    for title,symbol,unit_name,old,new in [
        ('Önerilen araç','truck','araç',row.Once_Onerilen_Arac,row.Onerilen_Arac),
        ('Önerilen personel','people','kişi',row.Once_Onerilen_Personel,row.Onerilen_Personel)
    ]:
        delta=int(new)-int(old)
        change=f'{sayi(abs(delta))} {unit_name} daha '+('fazla' if delta>0 else 'az') if delta else 'Öneri değişmedi'
        kart(title,symbol,sayi(old),sayi(new),change,ACCENT if delta>0 else BLUE if delta<0 else MUTED)

    html('<section class="sc-results" aria-label="Merkez karşılaştırması"><div class="sc-grid">'
         +''.join(cards)+'</div></section>')


def senaryo_ayrinti(result, v, k):
    ordered=result.sort_values('Risk_Degisimi',key=lambda z:z.abs(),ascending=False,kind='stable')
    with st.expander('Araç ve personel dağılımındaki değişimler',icon=':material/local_shipping:'):
        st.caption(f'İki planda da toplam {sayi(v)} araç ve {sayi(k)} kişi var. '
                   'Her merkezin payı diğer merkezlerin risk puanlarına da bağlıdır.')
        kayma=result.assign(fa=result.Onerilen_Arac-result.Once_Onerilen_Arac,
                            fp=result.Onerilen_Personel-result.Once_Onerilen_Personel)
        kayma=kayma[(kayma.fa!=0)|(kayma.fp!=0)]
        if kayma.empty:
            st.info('Araç ve personel önerileri tüm merkezlerde aynı kaldı.')
        else:
            kayma=kayma.sort_values(['fa','fp'],key=lambda z:z.abs(),ascending=False,kind='stable')
            def fark(x):
                return f'{int(x):+d}'.replace('-','−') if x else '0'
            tablo=pd.DataFrame({label:kayma.Ilce,
                'Araç (önce → sonra)':[f'{sayi(a)} → {sayi(b)}' for a,b in zip(kayma.Once_Onerilen_Arac,kayma.Onerilen_Arac)],
                'Araç farkı':kayma.fa.map(fark),
                'Personel (önce → sonra)':[f'{sayi(a)} → {sayi(b)}' for a,b in zip(kayma.Once_Onerilen_Personel,kayma.Onerilen_Personel)],
                'Personel farkı':kayma.fp.map(fark)})
            st.dataframe(tablo,hide_index=True,width='stretch')
    graph=st.expander('Risk karşılaştırma grafiği',icon=':material/bar_chart:',on_change='rerun',key='sc_chart')
    if graph.open:
        with graph:
            y0=int(result.Mevcut_Seviye.eq('Yüksek').sum())
            y1=int(result.Risk_Seviyesi.eq('Yüksek').sum())
            st.write(f'**{city}** · Ortalama puan {fmt(result.Mevcut_Risk.mean(),2)} → {fmt(result.Risk_Skoru.mean(),2)}'
                     f' · Yüksek riskli merkez sayısı {y0} → {y1}')
            top=ordered[ordered.Risk_Degisimi.ne(0)].head(10).iloc[::-1]
            if top.empty:
                st.info('Hiçbir merkezde risk puanı değişmedi.')
            else:
                st.caption(f'Puanı en çok değişen {len(top)} merkez · 100 üzerinden')
                f=go.Figure()
                for field,color,nm in [('Mevcut_Risk',BLUE,'Başlangıç'),('Risk_Skoru',ACCENT,'Senaryo')]:
                    f.add_bar(y=top.Ilce,x=top[field],name=nm,orientation='h',marker_color=color,
                              text=[fmt(x,2) for x in top[field]],textposition='outside',cliponaxis=False,
                              hovertemplate='%{y} · '+nm+' %{text} / 100<extra></extra>')
                f.update_layout(barmode='group')
                f.update_xaxes(range=[0,118],tickvals=[0,25,50,75,100])
                chart(f,'scenario_risk',max(190,54*len(top)+64))
    geo=st.expander('Risk değişimini haritada gör',icon=':material/map:',on_change='rerun',key='sc_map')
    if geo.open:
        with geo:
            st.caption('Yüzdeler başlangıç puanına göre değişimi gösterir. Başlangıç sıfırsa yüzde hesaplanamaz.')
            st.caption('Kırmızı artış · Yeşil düşüş · Mavi veya gri aynı puan')
            data=ordered
            if len(ordered)>10 and not st.toggle('Tüm merkezleri göster',key='scenario_all'):
                data=ordered.head(10)
                st.caption('Puan farkına göre ilk 10 merkez gösteriliyor.')
            map_view(data,'scenario_map')


def scenario():
    page_header('Senaryo analizi','Hava değişirse risk puanı ve kaynak önerisi nasıl değişir?')
    presets={ORNEK_HAVA:'Sıcak ve kuru hava · Örnek', 'Elle değişim':'Hava koşullarını kendim ayarlayayım'}
    for name,(day,hour,_) in SENARYOLAR.items():
        if day:
            presets[name]=f'{name} · {date.fromisoformat(day):%d.%m.%Y}'
    presets.update({'Geçen yıl bugün':'Geçen yıl bugün · 14.00','Tarih seçeceğim':'Geçmişten bir tarih ve saat seç'})
    first,second=st.columns(2)
    preset=first.selectbox('1. Hava senaryosu',list(presets),format_func=presets.get,key='sc_weather')
    places=sorted(hava.Ilce)
    if st.session_state.get('sc_place_'+city) not in places:
        st.session_state.pop('sc_place_'+city,None)
    place=second.selectbox('2. '+label+' seçin',places,key='sc_place_'+city,
                           index=places.index(risk.iloc[0].Ilce))
    manual=preset in (ORNEK_HAVA,'Elle değişim')
    if preset==ORNEK_HAVA:
        dt,dh,dw,dp=5,-10,0,0
        st.markdown('Tüm merkezlerde **sıcaklık 5 °C artarsa** ve **nem 10 puan düşerse** ne olur?')
    elif manual:
        st.caption('Tüm merkezlere uygulanacak farkı girin. Sıfır, o koşulu aynı bırakır.')
        a,b=st.columns(2)
        dt=a.slider('Sıcaklık farkı (°C)',-20,40,0,key='t_elle')
        dh=b.slider('Nem farkı (yüzde puan)',-100,100,0,key='h_elle')
        dw=a.slider('Rüzgâr hızı farkı (km/sa)',-60,100,0,key='w_elle')
        dp=b.slider('Yağış farkı (mm)',-20,20,0,key='p_elle')
    else:
        gun,saat,_=SENARYOLAR[preset]
        if preset=='Geçen yıl bugün':
            bugun=datetime.now(TR).date()
            gun=bugun.replace(year=bugun.year-1,day=28 if (bugun.month,bugun.day)==(2,29) else bugun.day).isoformat()
        elif preset=='Tarih seçeceğim':
            a,b=st.columns(2)
            gun=a.date_input('Gün',value=date(2025,7,1),min_value=date(1940,1,1),
                             max_value=datetime.now(TR).date()-timedelta(days=6),format='DD.MM.YYYY',key='senaryo_gun').isoformat()
            saat=b.selectbox('Saat (TSİ)',range(24),index=14,format_func=lambda h:f'{h:02d}.00',key='senaryo_saat')
        st.markdown(f'Her merkezde **{date.fromisoformat(gun):%d.%m.%Y} saat {saat:02d}.00** hava koşulları tekrar yaşanırsa ne olur?')
        try:
            gecmis=gecmis_hava(tuple(points),gun,saat)
        except Exception:
            st.warning('Geçmiş hava verisi alınamadı. Üstten “Sıcak ve kuru hava” örneğini seçebilir veya koşulları kendiniz ayarlayabilirsiniz.')
            return
        dt,dh,dw,dp=[int(round(float((gecmis[n]-hava.set_index('Ilce').loc[gecmis.Ilce,n].values).mean()))) for n in NAMES]

    with st.expander('Toplam araç ve personeli değiştir',icon=':material/tune:'):
        v,k=capacity('scenario')
    if manual:
        result=level(senaryo_analizi(hava,dt,dh,dw,dp,v,k))
        sablon='Örnek · Sıcak ve kuru hava' if preset==ORNEK_HAVA else 'Elle değişim'
    else:
        result=level(gecmis_senaryo(hava,gecmis,v,k))
        sablon=f'Geçmiş kayıt · {gun} {saat:02d}.00'
    result['Yuzde']=100*result.Risk_Degisimi/result.Mevcut_Risk.replace(0,np.nan)
    base=kaynak_optimizasyonu(risk,v,k).set_index('Ilce')
    for field in ['Onerilen_Arac','Onerilen_Personel']:
        result['Once_'+field]=result.Ilce.map(base[field])

    row=result.loc[result.Ilce==place].iloc[0]
    before=hava.loc[hava.Ilce==place].iloc[0]
    st.markdown(f'**{place} · Önce ve sonra**')
    senaryo_kartlari(row)
    st.caption('Araç ve personel sayıları iki koşul için hesaplanan önerilerdir. Gerçek envanteri göstermez.')
    with st.expander(f'{place} için hava koşulları',icon=':material/cloud:'):
        st.caption(f'Başlangıç · {origin} · {stamp} TSİ  |  Senaryo · '
                   +('Varsayımsal değişim' if manual else 'Open-Meteo arşivi'))
        st.dataframe(pd.DataFrame({
            'Koşul':['Sıcaklık (°C)','Nem (%)','Rüzgâr (km/sa)','Yağış (mm)'],
            'Başlangıç':[fmt(before[n],2) for n in NAMES],
            'Senaryo':[fmt(row[n],2) for n in NAMES]}),hide_index=True,width='stretch')
    senaryo_ayrinti(result,v,k)
    with st.expander('Senaryoyu kaydet veya indir',icon=':material/save:'):
        st.caption(f'{city} · {len(result)} merkezin tamamını kapsar.')
        download(result.rename(columns=ETIKETLER),city+'_senaryo.csv','Senaryo sonuçlarını indir')
        plan_ekran.kaydet(city,v,k,origin,hava,result,(sablon,dt,dh,dw,dp))


if sayfa=='Genel Bakış':
    page_header('Genel bakış', f'{origin} · {stamp} TSİ  |  Yangın geçmişi · OGM il kayıtları')
    kpis(overview_cards(risk, provinces, city), overview=True)
    with st.container(border=True):
        st.markdown('**Risk haritası**')
        levels=st.segmented_control('Risk sınıfı',LEVELS,selection_mode='multi',default=LEVELS,label_visibility='collapsed',key='map_levels')
        legend()
        filtered=risk[risk.Risk_Seviyesi.isin(levels)]
        if not levels:st.info('Haritada görmek için en az bir risk sınıfı seçin.')
        elif filtered.empty:st.info('Seçilen risk sınıfında merkez yok.')
        else:
            map_view(filtered,'risk_map',height=465)
    history_plot()
    l,r=st.columns([1.45,1])
    with l,st.container(border=True):
        st.markdown('**Tüm merkezler**')
        st.caption(f'{len(risk)} {unit} · Yüksekten düşüğe risk puanı (0–100)')
        ranked_chart(risk,'ranking',320,scrollable=True)
    with r,st.container(border=True):
        st.markdown('**Risk dağılımı**')
        distribution(risk,'classes',unit)
elif sayfa=='Kaynak Optimizasyonu':
    support()
elif sayfa=='Senaryo Analizi':
    scenario()
elif sayfa=="Raporlar":
    page_header("Raporlar","Seçili koşulları ve belirlediğiniz kaynak kapasitesini tek Excel çalışma kitabında dışa aktarın.")
    with st.container(border=True):
        st.markdown("**Rapor kapsamı · kaynak kapasitesi**")
        arac,personel=capacity("report")
    try:
        resources=kaynak_optimizasyonu(risk,arac,personel)
        file=excel_raporu(hava,risk,resources,source=origin)
        wb=load_workbook(BytesIO(file) if isinstance(file,(bytes,bytearray)) else file)
        for sheet in wb:
            for row in sheet.iter_rows():
                for cell in row:
                    if not isinstance(cell.value,str):continue
                    if sheet.title=='Yönetici Özeti' and row[0].value in ('Pilot Bölge','Bölge','İl','Çalışma Alanı') and cell.column==2:
                        cell.value=city
                    if national and (cell.row==1 or cell.column==1 and sheet.title=='Yönetici Özeti'):
                        cell.value=cell.value.replace('İlçe','İl').replace('Ilce','İl').replace('ilçe','il')
        buf=BytesIO()
        wb.save(buf)
        file=buf.getvalue()
    except Exception as err:
        analysis_error("Excel raporu oluşturulamadı",err)
    kpis([
        ("İzlenen "+unit,len(risk),"","Rapor kapsamı","pin",BLUE),
        ("Ortalama risk",fmt(risk["Risk_Skoru"].mean(),2),"/ 100","Model sonucu","pulse",ACCENT),
        ("Toplam araç",sayi(resources["Onerilen_Arac"].sum()),"","Girilen kapasite","truck",BLUE),
        ("Toplam personel",sayi(resources["Onerilen_Personel"].sum()),"","Girilen kapasite","people",RENKLER["Düşük"]),
    ])
    left,right=st.columns([1.6,1],gap="medium")
    with left,st.container(border=True):
        st.markdown("**Rapor önizleme**")
        report_preview(resources, unit)
    with right,st.container(border=True):
        st.markdown("**Excel çalışma kitabı**")
        for title,detail in [
            ("Yönetici Özeti","Temel göstergeler ve veri kaynağı"),
            ("Meteorolojik Veriler","Sıcaklık, nem, rüzgâr ve yağış"),
            ("Yangın Risk Analizi","Risk skorları ve hesaplama bileşenleri"),
            ("Kaynak Optimizasyonu","Risk ağırlıklı kaynak önerisi"),
        ]:
            html(f'<div style="display:flex;gap:10px;align-items:flex-start;padding:9px 0;border-bottom:1px solid {BORDER};"><span style="color:#49CE92">{icon("file",19)}</span><div><strong>{title}</strong><div style="color:{MUTED};font-size:12px">{detail}</div></div></div>')
        st.download_button("Excel raporunu indir",file,f"GeoFire_{city}_Rapor.xlsx","application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",icon=":material/download:",type="primary",width="stretch",key="excel_dl")
        st.caption("Rapor mevcut koşulları içerir; senaryo sonuçları ayrı CSV dosyası olarak indirilir.")

    plan_ekran.kaydet(city,arac,personel,origin,hava,resources,report=True)

html('<div class="gf-footer">GeoFire-DSS · Akademik karar destek prototipi. Risk skoru doğrulanmış yangın olasılığı değildir.</div>')
if sayfa=='Raporlar':
    with st.expander('Veritabanı • ER diyagramı'):
        st.image(str(ROOT/'veri'/'ER.png'),width='stretch')
        st.download_button('ER diyagramını indir',(ROOT/'GeoFire_ER.pdf').read_bytes(),'GeoFire_ER.pdf','application/pdf')
