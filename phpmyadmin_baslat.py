"""Windows x64: GeoFire için yerel phpMyAdmin. Çalıştırma: python phpmyadmin_baslat.py"""
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import webbrowser
from zipfile import ZipFile, BadZipFile

PHP_URL = "https://downloads.php.net/~windows/releases/"
PMA_VERSION = "5.2.3"
PMA_DIR = f"phpMyAdmin-{PMA_VERSION}-all-languages"
PMA_URL = f"https://files.phpmyadmin.net/phpMyAdmin/{PMA_VERSION}/{PMA_DIR}.zip"
HOST = "127.0.0.1"
MODULES = ("mysqli", "mbstring", "openssl", "sodium", "fileinfo", "zip")


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "GeoFire-DSS/5.0"})
    response = urllib.request.urlopen(request, timeout=60)
    if not response.geturl().startswith("https://"):
        response.close()
        raise RuntimeError("Güvenli indirme bağlantısı kurulamadı.")
    return response


def php_package():
    with fetch(PHP_URL + "releases.json") as response:
        package = json.load(response)["8.4"]["nts-vs17-x64"]["zip"]
    if not re.fullmatch(r"php-8\.4\.\d+(?:\.\d+)?-nts-Win32-vs17-x64\.zip", package["path"]):
        raise RuntimeError("PHP paket adı değişmiş. Kurulum durdu.")
    return PHP_URL + package["path"], package["sha256"]


def pma_package():
    with fetch(PMA_URL + ".sha256") as response:
        match = re.search(rb"\b[a-fA-F0-9]{64}\b", response.read(2048))
    if not match:
        raise RuntimeError("phpMyAdmin doğrulama bilgisi alınamadı.")
    return PMA_URL, match[0].decode("ascii")


def install(target, package, required, subdir=""):
    if target.exists():
        if not (target / required).is_file():
            raise RuntimeError(f"Eksik kurulum: {target}. Mevcut dosyalara dokunulmadı.")
        return
    print(f"{target.name} indiriliyor ve doğrulanıyor...", flush=True)
    url, expected = package()
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as work:
        archive = Path(work) / "package.zip"
        digest = hashlib.sha256()
        with fetch(url) as response, archive.open("wb") as out:
            while chunk := response.read(1024 * 1024):
                digest.update(chunk)
                out.write(chunk)
        if digest.hexdigest() != expected.lower():
            raise RuntimeError("İndirilen dosya doğrulanamadı. Paket açılmadı.")
        unpacked = Path(work) / "unpacked"
        with ZipFile(archive) as z:
            z.extractall(unpacked)
        payload = unpacked / subdir
        if not (payload / required).is_file():
            raise RuntimeError("Arşivin içeriği beklenenden farklı.")
        if subdir:
            # Kurulum sihirbazını yerel web sunucusuna dahil etme.
            setup = payload / "setup"
            if setup.is_dir():
                setup.rename(Path(work) / "unused-setup")
            (payload / "config.inc.php").write_text("""<?php
$cfg['blowfish_secret'] = hex2bin(getenv('GEOFIRE_PMA_KEY'));
$cfg['Servers'][1]['host'] = '127.0.0.1';
$cfg['Servers'][1]['port'] = '3306';
$cfg['Servers'][1]['auth_type'] = 'cookie';
$cfg['Servers'][1]['AllowNoPassword'] = false;
$cfg['DefaultLang'] = 'tr';
$cfg['TempDir'] = getenv('GEOFIRE_PMA_TMP');
""", encoding="utf-8")
        payload.rename(target)


def php_command(php, temp):
    cmd = [str(php / "php.exe"), "-n", "-d", "extension_dir=ext",
           "-d", "session.save_path=" + str(temp), "-d", "upload_tmp_dir=" + str(temp),
           "-d", "session.cookie_httponly=1", "-d", "date.timezone=Europe/Istanbul",
           "-d", "display_errors=0", "-d", "memory_limit=256M"]
    for module in MODULES:
        cmd.extend(["-d", "extension=" + module])
    return cmd


def available_port():
    for port in range(8080, 8091):
        with socket.socket() as listener:
            try:
                listener.bind((HOST, port))
                return port
            except OSError:
                continue
    raise RuntimeError("8080–8090 arasında boş bağlantı noktası bulunamadı.")


def serve(php, web, temp):
    cmd = php_command(php, temp)
    result = subprocess.run(cmd + ["-m"], cwd=php, capture_output=True, timeout=20)
    loaded = result.stdout.decode(errors="replace").lower().splitlines()
    missing = [module for module in MODULES if module not in loaded]
    if result.returncode or missing:
        raise RuntimeError("PHP başlatılamadı. Visual C++ x64 kurulumunu kontrol edin. "
                           "Eksik modüller: " + ", ".join(missing))
    port = available_port()
    url = f"http://{HOST}:{port}/phpmyadmin/"
    env = dict(os.environ, GEOFIRE_PMA_KEY=secrets.token_hex(32), GEOFIRE_PMA_TMP=str(temp))
    server = subprocess.Popen(cmd + ["-S", f"{HOST}:{port}", "-t", str(web)],
                              cwd=php, env=env, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            if server.poll() is not None:
                raise RuntimeError("PHP sunucusu başlatılamadı.")
            conn = http.client.HTTPConnection(HOST, port, timeout=5)
            try:
                conn.request("GET", "/phpmyadmin/")
                response = conn.getresponse()
                if response.status not in (200, 301, 302, 303):
                    raise RuntimeError(f"phpMyAdmin açılmadı. HTTP {response.status}")
                response.read()
                break
            except (ConnectionError, TimeoutError):
                time.sleep(0.15)
            finally:
                conn.close()
        else:
            raise RuntimeError("Yerel phpMyAdmin yanıt vermedi.")
        print(f"phpMyAdmin: {url}\nBu pencere açık kalsın. Durdurmak için Ctrl+C.", flush=True)
        webbrowser.open(url)
        server.wait()
    finally:
        if server.poll() is None:
            server.terminate()
            server.wait()


def main():
    if sys.platform != "win32":
        raise RuntimeError("Bu başlatıcı Windows x64 içindir.")
    base = Path(os.environ["LOCALAPPDATA"]) / "GeoFire" / "Tools"
    php = base / "php-8.4"
    web = base / ("www-" + PMA_VERSION)
    install(php, php_package, "php.exe")
    install(web / "phpmyadmin", pma_package, "index.php", PMA_DIR)
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        serve(php, web, Path(tmp))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("phpMyAdmin durduruldu.")
    except (OSError, ValueError, KeyError, RuntimeError, BadZipFile,
            http.client.HTTPException, subprocess.SubprocessError) as error:
        sys.exit(f"phpMyAdmin başlatılamadı: {error}")
