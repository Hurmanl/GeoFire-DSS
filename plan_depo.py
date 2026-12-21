"""MySQL plan arşivi. Bir kayıt = bir hesaplama anı. Zamanlar TSİ."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path
import tomllib

import pymysql

ROOT = Path(__file__).resolve().parent
TSI = timezone(timedelta(hours=3))
TABLOLAR = ("planlar", "senaryolar", "optimizasyon_sonuclari", "kaynak_envanteri")
SONUC = ("plan_id", "il_kodu", "merkez", "oncelik", "veri_zamani", "sicaklik",
         "nem", "ruzgar", "yagis", "ilk_puan", "risk_puani", "seviye",
         "ilk_arac", "ilk_personel", "onerilen_arac", "onerilen_personel")


def ayarlar():
    data = tomllib.loads((ROOT / ".streamlit" / "secrets.toml").read_text(encoding="utf-8-sig"))
    cfg = data.get("mysql", {})
    if (cfg.get("host") not in ("127.0.0.1", "localhost") or
            cfg.get("database") != "geofire_dss" or cfg.get("user") != "geofire_okur"):
        raise ValueError("Yerel GeoFire hesabı bulunamadı.")
    return dict(host="127.0.0.1", port=int(cfg.get("port", 3306)), database="geofire_dss",
                user="geofire_okur", password=cfg["password"])


def baglan():
    return pymysql.connect(**ayarlar(), charset="utf8mb4", connect_timeout=4, read_timeout=12,
                           write_timeout=12, autocommit=False, cursorclass=pymysql.cursors.DictCursor)


def hazir():
    with baglan() as conn, conn.cursor() as cur:
        for table in TABLOLAR:
            cur.execute(f"SELECT plan_id FROM `{table}` LIMIT 0")


def paket(ad, kapsam, arac, personel, kaynak, hava, sonuc, envanter=None, senaryo=None):
    """Orijinal havayı ve sonuçları adla eşleştir. Sıra senaryoya göre değişebilir."""
    ad = ad.strip()
    if not ad or len(ad) > 100:
        raise ValueError("Plan adı 1–100 karakter olmalı.")
    if sonuc.empty or sonuc.Ilce.duplicated().any() or set(sonuc.Ilce) != set(hava.Ilce):
        raise ValueError("Merkez listesi değişti. Analizi yenileyin.")
    inventory = envanter or {}
    if not set(inventory).issubset(set(sonuc.Ilce)):
        raise ValueError("Hazır sayıları seçili merkezlerle eşleşmiyor.")
    for i, total in enumerate((arac, personel)):
        known = [v[i] for v in inventory.values() if v[i] is not None]
        if any(n < 0 for n in known) or sum(known) > total:
            raise ValueError("Hazır araç veya personel sayılarının toplamı kapasiteyi aşıyor.")
    for col, total in (("Onerilen_Arac", arac), ("Onerilen_Personel", personel)):
        if (sonuc[col] < 0).any() or int(sonuc[col].sum()) != total:
            raise ValueError("Dağıtım toplamı kapasiteye uymuyor.")
    obs = hava.set_index("Ilce", verify_integrity=True)
    rows, stocks = [], []
    for r in sonuc.sort_values("Oncelik_Sirasi").itertuples(index=False):
        city = r.Ilce if kapsam == "Türkiye" else kapsam
        z = obs.loc[r.Ilce]
        stamp = datetime.fromisoformat(str(z.Veri_Zamani))
        if stamp.tzinfo:
            stamp = stamp.astimezone(TSI).replace(tzinfo=None)
        weather = [float(z[n]) for n in ("Sicaklik", "Nem", "Ruzgar", "Yagis")]
        if not all(map(math.isfinite, weather)):
            raise ValueError("Eksik meteoroloji değeri var.")
        before = (float(r.Mevcut_Risk), int(r.Once_Onerilen_Arac), int(r.Once_Onerilen_Personel)) if senaryo else (
            float(r.Risk_Skoru), int(r.Onerilen_Arac), int(r.Onerilen_Personel))
        rows.append((city, r.Ilce, int(r.Oncelik_Sirasi), stamp.isoformat(" "), *weather,
                     before[0], float(r.Risk_Skoru), r.Risk_Seviyesi, *before[1:],
                     int(r.Onerilen_Arac), int(r.Onerilen_Personel)))
        v, p = inventory.get(r.Ilce, (None, None))
        if v is not None or p is not None:
            stocks.append((city, r.Ilce, v, p))
    head = (ad, kapsam, int(arac), int(personel), kaynak)
    data = (head, senaryo, rows, stocks)
    digest = hashlib.sha256(json.dumps(data, allow_nan=False).encode()).hexdigest()
    return digest, data


def _ekle(cur, key, data):
    head, scenario, rows, stocks = data
    cur.execute("SELECT il, il_kodu FROM il")
    codes = {r["il"]: r["il_kodu"] for r in cur.fetchall()}
    cur.execute("""INSERT INTO planlar
        (kayit_anahtari,ad,kapsam,toplam_arac,toplam_personel,veri_kaynagi,kayit_zamani)
        VALUES (%s,%s,%s,%s,%s,%s,%s)""",
        (key, *head, datetime.now(TSI).strftime("%Y-%m-%d %H:%M:%S")))
    pid = cur.lastrowid
    if scenario:
        cur.execute("""INSERT INTO senaryolar
            (plan_id,sablon,sicaklik_farki,nem_farki,ruzgar_farki,yagis_farki)
            VALUES (%s,%s,%s,%s,%s,%s)""", (pid, *scenario))
    params = ",".join(["%s"] * len(SONUC))
    cur.executemany(f"INSERT INTO optimizasyon_sonuclari ({','.join(SONUC)}) VALUES ({params})",
                    [(pid, codes[c], *row) for c, *row in rows])
    if stocks:
        cur.executemany("""INSERT INTO kaynak_envanteri
            (plan_id,il_kodu,merkez,hazir_arac,hazir_personel) VALUES (%s,%s,%s,%s,%s)""",
            [(pid, codes[c], *row) for c, *row in stocks])
    return pid


def kaydet(key, data, *, prova=False):
    with baglan() as conn, conn.cursor() as cur:
        try:
            pid = _ekle(cur, key, data)
            if prova:
                cur.execute("SELECT COUNT(*) AS n FROM optimizasyon_sonuclari WHERE plan_id=%s", (pid,))
                if cur.fetchone()["n"] != len(data[2]):
                    raise RuntimeError("Deneme kayıt sayısı tutarsız.")
                conn.rollback()
            else:
                conn.commit()
            return pid, True
        except pymysql.IntegrityError as exc:
            conn.rollback()
            if exc.args[0] == 1062 and not prova:
                cur.execute("SELECT plan_id FROM planlar WHERE kayit_anahtari=%s", (key,))
                existing = cur.fetchone()
                if existing:
                    return existing["plan_id"], False
            raise
        except Exception:
            conn.rollback()
            raise


def liste():
    with baglan() as conn, conn.cursor() as cur:
        cur.execute("""SELECT p.plan_id,p.ad,p.kapsam,p.toplam_arac,p.toplam_personel,
                       p.kayit_zamani,p.veri_kaynagi,s.sablon,s.sicaklik_farki,s.nem_farki,
                       s.ruzgar_farki,s.yagis_farki
                       FROM planlar p LEFT JOIN senaryolar s ON p.plan_id=s.plan_id
                       ORDER BY p.plan_id DESC""")
        return list(cur.fetchall())


def detay(pid):
    with baglan() as conn, conn.cursor() as cur:
        cur.execute("""SELECT o.*,i.il,e.hazir_arac,e.hazir_personel
                       FROM optimizasyon_sonuclari o JOIN il i ON i.il_kodu=o.il_kodu
                       LEFT JOIN kaynak_envanteri e ON e.plan_id=o.plan_id
                         AND e.il_kodu=o.il_kodu AND e.merkez=o.merkez
                       WHERE o.plan_id=%s ORDER BY o.oncelik""", (int(pid),))
        return list(cur.fetchall())


def gunluk(pid):
    """planlar_gunluk tetikleyicisinin yazdığı satır. Tetikleyici kurulmamışsa None."""
    try:
        with baglan() as conn, conn.cursor() as cur:
            cur.execute("SELECT hesap, kayit_zamani FROM plan_gunlugu WHERE plan_id=%s", (int(pid),))
            return cur.fetchone() or {}
    except pymysql.MySQLError:
        return None


def kural_aktif():
    """plan_gunlugu okunabiliyorsa tetikleyici kurulumu yapılmıştır."""
    return gunluk(0) is not None
