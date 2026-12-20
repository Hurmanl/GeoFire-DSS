-- GeoFire-DSS 5.1 / geofire_dss. plan_kur.py üzerinden mevcut arşive eklenir.
CREATE TABLE IF NOT EXISTS planlar (
    plan_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    kayit_anahtari CHAR(64) NOT NULL UNIQUE,
    ad VARCHAR(100) NOT NULL,
    kapsam VARCHAR(48) NOT NULL,
    toplam_arac INT UNSIGNED NOT NULL,
    toplam_personel INT UNSIGNED NOT NULL,
    veri_kaynagi VARCHAR(100) NOT NULL,
    kayit_zamani DATETIME NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_turkish_ci COMMENT='GeoFire-DSS plan v1';

CREATE TABLE IF NOT EXISTS senaryolar (
    plan_id BIGINT UNSIGNED NOT NULL PRIMARY KEY,
    sablon VARCHAR(80) NOT NULL,
    sicaklik_farki SMALLINT NOT NULL,
    nem_farki SMALLINT NOT NULL,
    ruzgar_farki SMALLINT NOT NULL,
    yagis_farki SMALLINT NOT NULL,
    FOREIGN KEY (plan_id) REFERENCES planlar(plan_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_turkish_ci COMMENT='GeoFire-DSS plan v1';

CREATE TABLE IF NOT EXISTS optimizasyon_sonuclari (
    plan_id BIGINT UNSIGNED NOT NULL,
    il_kodu CHAR(5) NOT NULL,
    merkez VARCHAR(100) NOT NULL,
    oncelik SMALLINT UNSIGNED NOT NULL,
    veri_zamani DATETIME NOT NULL,
    sicaklik DECIMAL(9,4) NOT NULL,
    nem DECIMAL(9,4) NOT NULL,
    ruzgar DECIMAL(9,4) NOT NULL,
    yagis DECIMAL(9,4) NOT NULL,
    ilk_puan DECIMAL(5,2) NOT NULL,
    risk_puani DECIMAL(5,2) NOT NULL,
    seviye VARCHAR(12) NOT NULL,
    ilk_arac INT UNSIGNED NOT NULL,
    ilk_personel INT UNSIGNED NOT NULL,
    onerilen_arac INT UNSIGNED NOT NULL,
    onerilen_personel INT UNSIGNED NOT NULL,
    PRIMARY KEY (plan_id, il_kodu, merkez),
    UNIQUE (plan_id, oncelik),
    FOREIGN KEY (plan_id) REFERENCES planlar(plan_id),
    FOREIGN KEY (il_kodu) REFERENCES il(il_kodu),
    CHECK (ilk_puan BETWEEN 0 AND 100 AND risk_puani BETWEEN 0 AND 100)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_turkish_ci COMMENT='GeoFire-DSS plan v1';

CREATE TABLE IF NOT EXISTS kaynak_envanteri (
    plan_id BIGINT UNSIGNED NOT NULL,
    il_kodu CHAR(5) NOT NULL,
    merkez VARCHAR(100) NOT NULL,
    hazir_arac INT UNSIGNED NULL,
    hazir_personel INT UNSIGNED NULL,
    PRIMARY KEY (plan_id, il_kodu, merkez),
    FOREIGN KEY (plan_id, il_kodu, merkez)
        REFERENCES optimizasyon_sonuclari(plan_id, il_kodu, merkez),
    CHECK (hazir_arac IS NOT NULL OR hazir_personel IS NOT NULL)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_turkish_ci COMMENT='GeoFire-DSS plan v1';
