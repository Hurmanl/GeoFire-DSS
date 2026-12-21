"""İki tetikleyici ve plan_gunlugu tablosunu ekler. Mevcut verileri değiştirmez, tekrar çalıştırılabilir.

planlar_kapasite_kontrol (BEFORE INSERT): Türkiye kapasitesini aşan planı reddeder.
planlar_gunluk (AFTER INSERT): her yeni planı kaydeden hesap ve zamanla plan_gunlugu tablosuna yazar.
"""
import argparse
import getpass
import hashlib
import sys
import uuid

import pandas as pd
import pymysql

import gercek_kur
import plan_depo as repo
from mysql_kur import validate
from optimization import kaynak_optimizasyonu
from risk_analysis import risk_hesapla

SQL = repo.ROOT / "Tetikleyici.sql"
SHA = "c59693d4c69f2d481f649e9e7f764bc1ecbf24820724d7c91d32e0b7d5172d84"
YORUM = "GeoFire-DSS tetikleyici v1"
TETIKLEYICILER = {"planlar_kapasite_kontrol": ("BEFORE", "INSERT"), "planlar_gunluk": ("AFTER", "INSERT")}


def ifadeler(sql):
    """DELIMITER satırlarını anlayarak dosyayı tek tek ifadelere böler (phpMyAdmin ile aynı dosya)."""
    sep, buf, out = ";", [], []
    for line in sql.splitlines():
        s = line.strip()
        if s.upper().startswith("DELIMITER "):
            sep = s.split(None, 1)[1]
            continue
        if not buf and (not s or s.startswith("--")):
            continue
        buf.append(line)
        if s.endswith(sep):
            text = "\n".join(buf).strip()
            out.append(text[: -len(sep)].strip())
            buf = []
    if "".join(buf).strip():
        raise RuntimeError("Tetikleyici.sql eksik bir ifadeyle bitiyor.")
    return [x for x in out if x]


def kur(cfg):
    sql = SQL.read_text(encoding="utf-8-sig")
    if hashlib.sha256(sql.encode()).hexdigest() != SHA:
        raise RuntimeError("Tetikleyici.sql beklenen sürümle uyuşmuyor. İşlem yapılmadı.")
    if not sys.stdin.isatty():
        raise RuntimeError("Kurulumu PowerShell'den çalıştırın.")
    pwd = getpass.getpass("MySQL root parolası (yazarken görünmez): ")
    if not pwd:
        raise RuntimeError("Parola girilmedi.")
    with pymysql.connect(host=cfg["host"], port=cfg["port"], user="root", password=pwd,
                         database=cfg["database"], charset="utf8mb4", connect_timeout=5,
                         autocommit=True) as conn, conn.cursor() as cur:
        validate(cur)
        cur.execute("""SELECT TABLE_COMMENT FROM information_schema.TABLES
                       WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='plan_gunlugu'""")
        row = cur.fetchone()
        if row and row[0] != YORUM:
            raise RuntimeError("Aynı adlı başka bir plan_gunlugu tablosu var. Mevcut tablolar korunuyor.")
        for stmt in ifadeler(sql):
            cur.execute(stmt)
        cur.execute("""SELECT TRIGGER_NAME, ACTION_TIMING, EVENT_MANIPULATION FROM information_schema.TRIGGERS
                       WHERE TRIGGER_SCHEMA=DATABASE() AND EVENT_OBJECT_TABLE='planlar'""")
        if {r[0]: (r[1], r[2]) for r in cur.fetchall()} != TETIKLEYICILER:
            raise RuntimeError("Tetikleyiciler beklenen yapıda değil.")
        cur.execute("GRANT SELECT ON `geofire_dss`.`plan_gunlugu` TO 'geofire_okur'@'127.0.0.1'")


def denetle():
    """Uygulama hesabıyla iki tetikleyiciyi dener, her şeyi geri alır."""
    with repo.baglan() as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) AS n FROM plan_gunlugu")
    weather = pd.read_csv(repo.ROOT / "veri/ornek_an.csv").head(2)

    def dene(arac, personel):
        key, data = repo.paket("Tetikleyici " + uuid.uuid4().hex, "Türkiye", arac, personel, "Kurulum testi",
                               weather, kaynak_optimizasyonu(risk_hesapla(weather), arac, personel))
        with repo.baglan() as conn, conn.cursor() as cur:
            try:
                pid = repo._ekle(cur, key, data)
                cur.execute("SELECT hesap, toplam_arac FROM plan_gunlugu WHERE plan_id=%s", (pid,))
                return cur.fetchone()
            finally:
                conn.rollback()

    log = dene(2, 6)
    if not log or log["toplam_arac"] != 2 or not str(log["hesap"]).startswith("geofire_okur@"):
        raise RuntimeError("Günlük tetikleyicisi yeni plan için satır yazmadı.")
    try:
        dene(1954, 6)
    except pymysql.MySQLError as exc:
        if exc.args[0] != 1644 or "GEOFIRE_KAPASITE" not in str(exc.args[1]):
            raise
    else:
        raise RuntimeError("Kapasite tetikleyicisi 1.954 araçlı planı reddetmedi.")
    return log


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--test", action="store_true", help="Şemayı değiştirmeden yalnızca dener")
    opt = args.parse_args()
    cfg = repo.ayarlar()
    with repo.baglan() as con, con.cursor() as cur:
        cur.execute("SELECT CURRENT_USER() AS hesap")
        if cur.fetchone()["hesap"] != "geofire_okur@127.0.0.1":
            raise RuntimeError("Kurulumda tanımlanan yerel GeoFire hesabı gerekli.")
    gercek_kur.denetle()
    if not opt.test:
        kur(cfg)
    denetle()
    print("BAŞARILI | 2 tetikleyici + plan_gunlugu | 1.954 araçlı plan reddedildi, günlük satırı yazıldı, deneme geri alındı")
    print("phpMyAdmin'de geofire_dss → planlar → Tetikleyiciler sekmesine bakın.")


if __name__ == "__main__":
    try:
        main()
    except pymysql.MySQLError as exc:
        print("MySQL hata kodu:", exc.args[0] if exc.args else "?")
        sys.exit("MySQL hizmetini, hesabı ve yetkileri kontrol edin. Önce plan_kur.py ve gercek_kur.py çalışmalı.")
    except (OSError, ValueError, KeyError, TypeError):
        sys.exit("Mevcut GeoFire MySQL ayarlarını ve proje dosyalarını kontrol edin.")
    except RuntimeError as exc:
        sys.exit(str(exc))
    except (EOFError, KeyboardInterrupt):
        sys.exit("Kurulum iptal edildi.")
