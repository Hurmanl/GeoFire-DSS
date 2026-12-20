"""GeoFire 5.0 • Yerel MySQL kurulumu ve bağlantı testi. Python 3.12+."""
import argparse
import getpass
import hashlib
import os
from pathlib import Path
import secrets
import sys
import tomllib

import pymysql

ROOT = Path(__file__).resolve().parent
SETTINGS = ROOT / ".streamlit" / "secrets.toml"
DB = "geofire_dss"
HOST = "127.0.0.1"
USER = "geofire_okur"
COUNTS = {"il": 81, "kaynak": 7, "neden": 4, "il_yangin": 324,
          "turkiye_yangin": 20, "aylik_risk": 3807}
# Yalnızca incelenmiş 5.0 arşivini yönetici hesabıyla çalıştır.
DUMP_SHA256 = "0cf618cd722653399a16ccc97314e79e756ec9309a722f8588125e3641998b66"


def statements():
    sql = (ROOT / "GeoFire.sql").read_text(encoding="utf-8-sig")
    if hashlib.sha256(sql.encode()).hexdigest() != DUMP_SHA256:
        raise RuntimeError("GeoFire.sql beklenen 5.0 sürümüyle eşleşmiyor. İçe aktarma durdu.")
    # Bu sürümde her ifade satır sonunda noktalı virgülle biter.
    return sql.replace("CREATE DATABASE IF NOT EXISTS", "CREATE DATABASE", 1).strip().split(";\n")


def connect(**cfg):
    return pymysql.connect(**cfg, charset="utf8mb4", connect_timeout=5,
                           read_timeout=60, autocommit=True)


def validate(cur):
    for table, n in COUNTS.items():
        cur.execute(f"SELECT COUNT(*) FROM `{table}`")
        if cur.fetchone()[0] != n:
            raise RuntimeError(f"{table} tablosu {n} kayıt içermeli. Arşivi kontrol edin.")
    cur.execute("SELECT COUNT(DISTINCT il_kodu), SUM(saat) FROM aylik_risk")
    if cur.fetchone() != (81, 2779920):
        raise RuntimeError("Aylık arşivin il veya saat toplamı beklenen değerle uyuşmuyor.")


def install(port):
    queries = statements()
    if not sys.stdin.isatty():
        raise RuntimeError("Kurulumu etkileşimli PowerShell penceresinden çalıştırın.")
    print(f"Yerel MySQL bağlantısı: {HOST}:{port} • {DB}")
    password = getpass.getpass("MySQL root parolası (yazarken görünmez): ")
    if not password:
        raise RuntimeError("MySQL root parolası gerekli.")
    # Uygulama için yerel ve yalnız okuma yetkili yeni hesap.
    token = "Gf7!" + secrets.token_urlsafe(32)
    cfg = dict(host=HOST, port=port, user=USER, password=token, database=DB)
    SETTINGS.parent.mkdir(exist_ok=True)
    with connect(host=HOST, port=port, user="root", password=password) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM information_schema.schemata WHERE schema_name=%s", (DB,))
            if cur.fetchone():
                raise RuntimeError("geofire_dss zaten var. Mevcut veriler korunarak kurulum durdu.")
            cur.execute("SELECT 1 FROM mysql.user WHERE User=%s", (USER,))
            if cur.fetchone():
                raise RuntimeError("geofire_okur hesabı zaten var. Kurulum durdu.")
            print("GeoFire.sql içe aktarılıyor...")
            for query in queries:
                cur.execute(query)
            validate(cur)
            cur.execute("CREATE USER 'geofire_okur'@'127.0.0.1' IDENTIFIED BY %s", (token,))
            for table in COUNTS:
                cur.execute(f"GRANT SELECT ON `geofire_dss`.`{table}` TO 'geofire_okur'@'127.0.0.1'")
    with connect(**cfg) as conn:
        with conn.cursor() as cur:
            validate(cur)
    # Yerel ayar dosyasını yalnızca yoksa oluştur. Root parolası yazılmaz.
    text = (f'[mysql]\nhost = "{HOST}"\nport = {port}\ndatabase = "{DB}"\n'
            f'user = "{USER}"\npassword = "{token}"\n')
    with open(SETTINGS, "x", encoding="utf-8", opener=lambda p, flags: os.open(p, flags, 0o600)) as f:
        f.write(text)


def check():
    import arsiv
    cfg = tomllib.loads(SETTINGS.read_text(encoding="utf-8-sig")).get("mysql")
    if not cfg or cfg.get("host") not in ("localhost", HOST) or cfg.get("database") != DB:
        raise RuntimeError("Mevcut secrets.toml yerel geofire_dss ayarlarını içermiyor. Dosya korundu.")
    with connect(**cfg) as conn:
        with conn.cursor() as cur:
            validate(cur)
    data, source = arsiv.load_history()
    if source != "MySQL / MariaDB":
        raise RuntimeError("Uygulama SQL arşivini okuyamadı. CSV yedeği kullanılıyor.")
    print(f"BAŞARILI | MySQL | 6 tablo | 81 il | {len(data[2])} aylık kayıt")
    print("GeoFire'ı yeniden başlatın. Menüde Arşiv • MySQL / MariaDB görünmeli.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=3306)
    parser.add_argument("--test", action="store_true", help="Sadece bağlantıyı denetle")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("Port 1–65535 arasında olmalı.")
    if SETTINGS.exists():
        print("Ayar dosyası mevcut. Yalnızca bağlantı test ediliyor.")
    elif args.test:
        raise RuntimeError("Ayar dosyası bulunamadı. Önce kurulumu çalıştırın.")
    else:
        install(args.port)
    check()


if __name__ == "__main__":
    try:
        main()
    except pymysql.MySQLError as exc:
        code = exc.args[0] if exc.args else "?"
        hint = {1045: "Hesap veya parola kabul edilmedi.", 2003: "MySQL hizmetini ve portunu kontrol edin.",
                1049: "Veritabanı bulunamadı.", 1142: "Hesabın okuma yetkisini kontrol edin."}
        sys.exit(f"MySQL hata kodu {code}. " + hint.get(code, "Kurulum doğrulanamadı. Mevcut verileri silmeyin."))
    except (ConnectionError, TimeoutError):
        sys.exit("Yerel MySQL sunucusuna ulaşılamadı. Windows hizmetini ve portunu kontrol edin.")
    except (KeyboardInterrupt, EOFError):
        sys.exit("İşlem iptal edildi.")
    except (OSError, ValueError, KeyError, TypeError):
        sys.exit("Arşiv veya ayar dosyası okunamadı ya da yazılamadı. Dosyaları ve izinleri kontrol edin.")
    except RuntimeError as exc:
        sys.exit(str(exc))
