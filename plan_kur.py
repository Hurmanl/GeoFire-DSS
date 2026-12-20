"""Mevcut GeoFire 5.0 arşivine dört tablo ekler. İkinci çalıştırmada verileri korur."""
import argparse
import getpass
import hashlib
import sys
import uuid

import pandas as pd
import pymysql

import plan_depo as repo
from mysql_kur import validate
from scenario_analysis import senaryo_analizi
from optimization import kaynak_optimizasyonu
from risk_analysis import risk_hesapla

SHA = "bbb52e08a35b388594b37631ac0f5b50cf1931501974b28a8795b45089fd9d4d"


def upgrade(cfg):
    sql = (repo.ROOT / "Planlar.sql").read_text(encoding="utf-8-sig")
    if hashlib.sha256(sql.encode()).hexdigest() != SHA:
        raise RuntimeError("Planlar.sql beklenen sürümle uyuşmuyor. İşlem yapılmadı.")
    if not sys.stdin.isatty():
        raise RuntimeError("Kurulumu PowerShell'den çalıştırın.")
    pwd = getpass.getpass("MySQL root parolası (yazarken görünmez): ")
    if not pwd:
        raise RuntimeError("Parola girilmedi.")
    with pymysql.connect(host=cfg["host"], port=cfg["port"], user="root", password=pwd,
                         database=cfg["database"], charset="utf8mb4", connect_timeout=5,
                         autocommit=True) as conn, conn.cursor() as cur:
        validate(cur)
        cur.execute("""SELECT TABLE_NAME, TABLE_COMMENT, ENGINE FROM information_schema.TABLES
                       WHERE TABLE_SCHEMA=DATABASE()""")
        for name, comment, engine in cur.fetchall():
            if name in repo.TABLOLAR and (comment != "GeoFire-DSS plan v1" or engine != "InnoDB"):
                raise RuntimeError("Aynı adlı başka tablo bulundu. Mevcut tablolar korunuyor.")
        for stmt in sql.split(";"):
            if stmt.strip():
                cur.execute(stmt)
        cur.execute("""SELECT TABLE_NAME, COLUMN_NAME, REFERENCED_TABLE_NAME, REFERENCED_COLUMN_NAME
                       FROM information_schema.KEY_COLUMN_USAGE
                       WHERE TABLE_SCHEMA=DATABASE() AND REFERENCED_TABLE_SCHEMA=DATABASE()
                         AND TABLE_NAME IN ('planlar','senaryolar','optimizasyon_sonuclari','kaynak_envanteri')""")
        expected = {("senaryolar", "plan_id", "planlar", "plan_id"),
                    ("optimizasyon_sonuclari", "plan_id", "planlar", "plan_id"),
                    ("optimizasyon_sonuclari", "il_kodu", "il", "il_kodu")}
        expected.update(("kaynak_envanteri", k, "optimizasyon_sonuclari", k)
                        for k in ("plan_id", "il_kodu", "merkez"))
        if set(cur.fetchall()) != expected:
            raise RuntimeError("Plan tablolarındaki ilişkiler beklenen yapıda değil. İzinler değiştirilmedi.")
        for name in repo.TABLOLAR:
            cur.execute(f"GRANT SELECT, INSERT ON `geofire_dss`.`{name}` TO 'geofire_okur'@'127.0.0.1'")


def probe():
    # Gerçek örnekle dört tabloya tek işlemde yaz, kaydetmeden geri al.
    repo.hazir()
    weather = pd.read_csv(repo.ROOT / "veri/ornek_an.csv").head(2)
    risk = risk_hesapla(weather)
    base = kaynak_optimizasyonu(risk, 2, 6)
    result = senaryo_analizi(weather, 2, -5, 4, 0, 2, 6)
    for f in ("Onerilen_Arac", "Onerilen_Personel"):
        result["Once_"+f] = result.Ilce.map(base.set_index("Ilce")[f])
    key, data = repo.paket("Kontrol "+uuid.uuid4().hex, "Türkiye", 2, 6, "Kurulum testi",
                           weather, result, {weather.Ilce.iloc[0]: (0, 1)}, ("Test", 2, -5, 4, 0))
    pid, _ = repo.kaydet(key, data, prova=True)
    with repo.baglan() as conn, conn.cursor() as cur:
        for table in repo.TABLOLAR:
            cur.execute(f"SELECT plan_id FROM `{table}` WHERE plan_id=%s", (pid,))
            if cur.fetchone():
                raise RuntimeError("Deneme işlemi geri alınamadı.")


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--test", action="store_true", help="Şemayı ve izinleri değiştirmeden sınar")
    opt = args.parse_args()
    cfg = repo.ayarlar()
    with repo.baglan() as con, con.cursor() as cur:
        cur.execute("SELECT CURRENT_USER() AS hesap")
        if cur.fetchone()["hesap"] != "geofire_okur@127.0.0.1":
            raise RuntimeError("Kurulumda tanımlanan yerel GeoFire hesabı gerekli.")
    if not opt.test:
        upgrade(cfg)
    probe()
    print("BAŞARILI | 6 arşiv + 4 plan tablosu | Yazma ve geri alma testi geçti.")
    print("GeoFire'ı yeniden başlatın. Kayıtlı Planlar sayfasını açın.")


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
