"""Mevcut GeoFire arşivine gerçek kaynaklı üç tablo ekler: ulusal_kapasite, senaryo_gunu, ornek_hava.

Arşiv ve plan tablolarına dokunmaz. Tekrar çalıştırılabilir. Değerler veri/ klasöründeki CSV dosyalarıyla
karşılaştırılır. Kurulumdan sonra yerel geofire_okur hesabı bu tabloları yalnızca okuyabilir.
"""
import argparse
import getpass
import hashlib
import sys

import pandas as pd
import pymysql

import plan_depo as repo
from mysql_kur import validate

SQL = repo.ROOT / "Gercek_Veri.sql"
SHA = "1af7de5492111c8bfc0ecf0a34bc27391bae45b7a2afc69e45047bf1cdcac927"
YORUM = "GeoFire-DSS gercek veri v1"
TABLOLAR = {"ulusal_kapasite": 4, "senaryo_gunu": 2, "ornek_hava": 81}


def kur(cfg):
    sql = SQL.read_text(encoding="utf-8-sig")
    if hashlib.sha256(sql.encode()).hexdigest() != SHA:
        raise RuntimeError("Gercek_Veri.sql beklenen sürümle uyuşmuyor. İşlem yapılmadı.")
    if not sys.stdin.isatty():
        raise RuntimeError("Kurulumu PowerShell'den çalıştırın.")
    pwd = getpass.getpass("MySQL root parolası (yazarken görünmez): ")
    if not pwd:
        raise RuntimeError("Parola girilmedi.")
    with pymysql.connect(host=cfg["host"], port=cfg["port"], user="root", password=pwd,
                         database=cfg["database"], charset="utf8mb4", connect_timeout=5,
                         autocommit=True) as conn, conn.cursor() as cur:
        validate(cur)
        cur.execute("""SELECT TABLE_NAME, TABLE_COMMENT FROM information_schema.TABLES
                       WHERE TABLE_SCHEMA=DATABASE()""")
        for name, comment in cur.fetchall():
            if name in TABLOLAR and comment != YORUM:
                raise RuntimeError(f"Aynı adlı başka bir {name} tablosu var. Mevcut tablolar korunuyor.")
        for stmt in sql.split(";"):
            body = "\n".join(l for l in stmt.splitlines() if not l.startswith("--")).strip()
            if body:
                cur.execute(body)
        for name in TABLOLAR:
            cur.execute(f"GRANT SELECT ON `geofire_dss`.`{name}` TO 'geofire_okur'@'127.0.0.1'")


def denetle():
    """Uygulama hesabıyla okur ve CSV dosyalarıyla birebir karşılaştırır."""
    with repo.baglan() as conn, conn.cursor() as cur:
        for name, n in TABLOLAR.items():
            cur.execute(f"SELECT COUNT(*) AS n FROM `{name}`")
            if cur.fetchone()["n"] != n:
                raise RuntimeError(f"{name} tablosu {n} kayıt içermeli.")
        cur.execute("SELECT kalem, adet FROM ulusal_kapasite WHERE yil=2026")
        db = {r["kalem"]: int(r["adet"]) for r in cur.fetchall()}
        csv = pd.read_csv(repo.ROOT / "veri" / "ulusal_kapasite.csv")
        if db != dict(zip(csv.kalem, csv.adet.astype(int))):
            raise RuntimeError("ulusal_kapasite CSV ile uyuşmuyor.")
        cur.execute("SELECT ad, zaman FROM senaryo_gunu ORDER BY senaryo_id")
        if [(r["ad"], str(r["zaman"])) for r in cur.fetchall()] != list(
                pd.read_csv(repo.ROOT / "veri" / "senaryo_gunu.csv")[["ad", "zaman"]].itertuples(index=False, name=None)):
            raise RuntimeError("senaryo_gunu CSV ile uyuşmuyor.")
        cur.execute("SELECT i.il, o.sicaklik, o.nem, o.ruzgar, o.yagis FROM ornek_hava o JOIN il i USING (il_kodu)")
        db = pd.DataFrame(cur.fetchall()).set_index("il").astype(float).sort_index()
        h = pd.read_csv(repo.ROOT / "veri" / "ornek_an.csv").set_index("Ilce")[["Sicaklik", "Nem", "Ruzgar", "Yagis"]]
        h.columns = db.columns
        if not ((db - h.astype(float).sort_index()).abs() < 0.051).all().all():
            raise RuntimeError("ornek_hava CSV ile uyuşmuyor.")
    return db


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--test", action="store_true", help="Şemayı değiştirmeden yalnızca okur ve denetler")
    opt = args.parse_args()
    cfg = repo.ayarlar()
    with repo.baglan() as con, con.cursor() as cur:
        cur.execute("SELECT CURRENT_USER() AS hesap")
        if cur.fetchone()["hesap"] != "geofire_okur@127.0.0.1":
            raise RuntimeError("Kurulumda tanımlanan yerel GeoFire hesabı gerekli.")
    if not opt.test:
        kur(cfg)
    denetle()
    print("BAŞARILI | ulusal_kapasite 4 · senaryo_gunu 2 · ornek_hava 81 kayıt | CSV ile birebir")
    print("phpMyAdmin'de geofire_dss → Tasarımcı bölümünü yenileyin.")


if __name__ == "__main__":
    try:
        main()
    except pymysql.MySQLError as exc:
        print("MySQL hata kodu:", exc.args[0] if exc.args else "?")
        sys.exit("MySQL hizmetini, hesabı ve yetkileri kontrol edin. Veritabanını silmeyin.")
    except (OSError, ValueError, KeyError, TypeError):
        sys.exit("Mevcut GeoFire MySQL ayarlarını ve proje dosyalarını kontrol edin.")
    except RuntimeError as exc:
        sys.exit(str(exc))
    except (EOFError, KeyboardInterrupt):
        sys.exit("Kurulum iptal edildi.")
