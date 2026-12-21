"""Kullanıcı isteğiyle plan kaydetme ve kayıtlı sonuçları canlı API olmadan inceleme."""
import hashlib

import pandas as pd
import pymysql
import streamlit as st

import plan_depo as depo

ERRORS = (pymysql.MySQLError, OSError, KeyError, ValueError, TypeError, RuntimeError)


def problem(exc):
    code = exc.args[0] if isinstance(exc, pymysql.MySQLError) and exc.args else None
    if code in (1142, 1146, 1143) or isinstance(exc, FileNotFoundError):
        st.info("Plan kaydı için proje klasöründe MySQL plan kurulumunu çalıştırın.")
        st.code(r".\.venv\Scripts\python.exe plan_kur.py", language="powershell")
    else:
        st.warning("Plan arşivine erişilemedi. MySQL bağlantısını ve izinleri kontrol edin."
                   + (f" Hata kodu {code}." if isinstance(code, int) else ""))


def taslak(city, names):
    key = (city, tuple(sorted(names)))
    return st.session_state.setdefault("envanter_taslaklari", {}).setdefault(key, {})


def hazir_girdisi(city, names, name, mid, right):
    draft = taslak(city, names)
    previous = draft.get(name, (None, None))
    # Streamlit sayfa değişiminde alanları temizler. Ayrı taslak girilen sayıları korur.
    scope = hashlib.sha256(str((city, tuple(sorted(names)), name)).encode()).hexdigest()[:20]
    fields = []
    for box, label, hint, old, limit in zip((mid, right), ("Merkezde hazır araç", "Merkezde hazır personel"),
                                             ("Adet girin", "Kişi girin"), previous, (50000, 500000)):
        fields.append(box.number_input(label, min_value=0, max_value=limit, value=old,
                                       placeholder=hint, key=label + scope))
    if fields == [None, None]:
        draft.pop(name, None)
    else:
        draft[name] = tuple(fields)
    return fields


@st.fragment
def kaydet(city, a, p, origin, weather, result, scenario=None, report=False):
    kind = "Senaryo" if scenario else "Dağılım"
    key = "report" if report else kind
    draft = taslak(city, result.Ilce)
    with st.container(border=True):
        st.markdown("**Senaryoyu kaydet**" if scenario else "**Dağılımı kaydet**")
        st.caption(f"{city} · {len(result)} merkez · {a:,} araç · {p:,} kişi · {origin}".replace(",", "."))
        if draft:
            with st.expander(f"Hazır sayısı girilen merkezler ({len(draft)})"):
                records = [(n, v, k) for n, (v, k) in sorted(draft.items())]
                st.dataframe(pd.DataFrame(records, columns=["Merkez", "Hazır araç", "Hazır personel"]),
                             hide_index=True, width="stretch")
                st.caption("Sayıları Kaynak Optimizasyonu ekranında değiştirebilirsiniz.")
        else:
            st.caption("Hazır sayısı girilmedi. Öneriler ve toplam kapasite kaydedilecek.")
        for idx, total, label in [(0, a, "araç"), (1, p, "personel")]:
            if sum(row[idx] or 0 for row in draft.values()) > total:
                st.warning(f"Girilen hazır {label} toplamı kapasiteyi aşıyor. Kaydetmeden önce sayıları düzeltin.")
                return
        default = f"{city} · " + (scenario[0] if scenario else kind)
        try:
            depo.hazir()
        except ERRORS as exc:
            problem(exc)
            return
        if depo.kural_aktif():
            st.caption("Veritabanı kuralı · Türkiye kapasitesini (1.953 arazöz, 28.065 personel) aşan planlar "
                       "tetikleyiciyle reddedilir. Her kayıt plan_gunlugu tablosuna otomatik yazılır.")
        with st.form("plan_" + key, border=False):
            name = st.text_input("Kayıt adı", placeholder=default, max_chars=100)
            save = st.form_submit_button("Senaryoyu kaydet" if scenario else "Planı kaydet",
                                         type="primary", icon=":material/save:")
        if save:
            try:
                payload = depo.paket(name.strip() or default, city, a, p, origin, weather, result, draft, scenario)
                pid, new = depo.kaydet(*payload)
            except pymysql.MySQLError as exc:
                if exc.args and exc.args[0] == 1644 and "GEOFIRE_KAPASITE" in str(exc.args[-1]):
                    st.error("Veritabanı kaydı reddetti (planlar_kapasite_kontrol tetikleyicisi). "
                             "Bir plan Türkiye'nin 2026 kapasitesini aşamaz: 1.953 arazöz ve 28.065 personel. "
                             "Toplamı düşürüp tekrar kaydedin.")
                else:
                    st.warning("Kayıt doğrulanamadı. Tekrar denemeden önce Kayıtlı Planlar’ı kontrol edin.")
                    problem(exc)
            except ERRORS as exc:
                st.warning("Kayıt doğrulanamadı. Tekrar denemeden önce Kayıtlı Planlar’ı kontrol edin.")
                problem(exc)
            else:
                msg = "MySQL’e kaydedildi" if new else "Aynı kayıt zaten var"
                st.success(f"{msg} · #{pid} · Kayıtlı Planlar’dan açabilirsiniz.")


def gecmis(preview, download):
    st.title("Kayıtlı Planlar")
    st.caption("MySQL’de saklanan sonuçlar · Kayıt ve meteoroloji saatleri Türkiye saatidir.")
    try:
        items = depo.liste()
    except ERRORS as exc:
        problem(exc)
        return
    if not items:
        st.info("Henüz kayıt yok. Kaynak Optimizasyonu veya Senaryo Analizi ekranından bir plan kaydedin.")
        return
    kind = st.radio("Kayıt türü", ["Tümü", "Dağılım", "Senaryo"], horizontal=True)
    if kind != "Tümü":
        items = [r for r in items if bool(r["sablon"]) == (kind == "Senaryo")]
    if not items:
        st.info("Bu türde kayıt bulunmuyor.")
        return
    options = {r["plan_id"]:r for r in items}
    def label(pid):
        r = options[pid]
        return f"#{pid} · {r['ad']} · {r['kapsam']} · {r['kayit_zamani']}"
    pid = st.selectbox("Kaydı aç", list(options), format_func=label)
    r = options[pid]
    try:
        raw = depo.detay(pid)
    except ERRORS as exc:
        problem(exc)
        return
    if not raw:
        st.warning("Bu plan için merkez sonucu bulunamadı.")
        return
    d = pd.DataFrame(raw)
    for col in ("ilk_puan", "risk_puani", "sicaklik", "nem", "ruzgar", "yagis"):
        d[col] = pd.to_numeric(d[col])
    for col in ("arac", "personel"):
        d["hazir_"+col] = d["hazir_"+col].astype("Int64")
        d["acik_"+col] = (d["onerilen_"+col] - d["hazir_"+col]).clip(lower=0)
    d["fark"] = (d.risk_puani-d.ilk_puan).round(2)
    d["yuzde"] = (100*d.fark/d.ilk_puan.where(d.ilk_puan!=0)).round(2)
    unit = "il" if r["kapsam"] == "Türkiye" else "ilçe"
    st.caption(f"{r['veri_kaynagi']} · İlk veri zamanı {d.veri_zamani.min()} · {r['kapsam']}")
    log = depo.gunluk(pid)
    if log:
        st.caption(f"Veritabanı günlüğü · Kaydeden hesap {log['hesap']} · Veritabanı saati {log['kayit_zamani']} "
                   "· planlar_gunluk tetikleyicisi yazdı")
    elif log == {}:
        st.caption("Veritabanı günlüğü · Bu plan tetikleyici kurulmadan önce kaydedildi.")
    for box, title, value in zip(st.columns(3), ("Merkez", "Toplam araç", "Toplam personel"),
                                 (len(d), r["toplam_arac"], r["toplam_personel"])):
        box.metric(title, value)
    if r["sablon"]:
        with st.container(border=True):
            st.markdown("**Senaryo değişimleri**")
            ek = " (ortalama fark)" if str(r["sablon"]).startswith("Geçmiş kayıt") else ""
            st.write(f"Şablon: {r['sablon']}{ek} · Sıcaklık {r['sicaklik_farki']:+} °C · "
                     f"Nem {r['nem_farki']:+} puan · Rüzgâr {r['ruzgar_farki']:+} km/h · "
                     f"Yağış {r['yagis_farki']:+} mm")
            st.write(f"Ortalama risk puanı: {d.ilk_puan.mean():.2f} → {d.risk_puani.mean():.2f}".replace(".",","))
    with st.container(border=True):
        st.markdown("**Kayıt anındaki dağılım**")
        preview(d.rename(columns={"merkez":"Ilce","oncelik":"Oncelik_Sirasi","seviye":"Risk_Seviyesi",
                                  "risk_puani":"Risk_Skoru","onerilen_arac":"Onerilen_Arac",
                                  "onerilen_personel":"Onerilen_Personel"}), unit)
    cols = {"oncelik":"Sıra","il":"İl","merkez":"Merkez","ilk_puan":"İlk puan","risk_puani":"Puan",
            "fark":"Fark","yuzde":"Değişim (%)","seviye":"Risk","hazir_arac":"Hazır araç",
            "ilk_arac":"İlk araç","onerilen_arac":"Önerilen araç","acik_arac":"Araç açığı",
            "hazir_personel":"Hazır personel","ilk_personel":"İlk personel",
            "onerilen_personel":"Önerilen personel","acik_personel":"Personel açığı",
            "veri_zamani":"Veri zamanı","sicaklik":"İlk °C","nem":"İlk nem (%)",
            "ruzgar":"İlk rüzgâr (km/h)","yagis":"İlk yağış (mm)"}
    if unit == "il":
        cols.pop("merkez")
    if not r["sablon"]:
        for col in ("ilk_puan", "fark", "yuzde", "ilk_arac", "ilk_personel"):
            cols.pop(col)
    shown = d[list(cols)].rename(columns=cols)
    st.markdown("**Merkez bazında sonuçlar**")
    st.caption("Boş alanlar bilinmeyen değerleri gösterir. Hazır sayı yoksa açık hesaplanmaz.")
    st.dataframe(shown, hide_index=True, width="stretch")
    download(shown, f"GeoFire_plan_{pid}.csv", "Kayıtlı sonuçları indir", key="plan_csv")
