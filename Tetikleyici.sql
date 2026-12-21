-- GeoFire-DSS 5.1 / geofire_dss. tetikleyici_kur.py ile eklenir. Önce plan_kur.py ve gercek_kur.py gerekir.
-- phpMyAdmin SQL sekmesinde de çalışır (DELIMITER satırları dahil).

-- 5 · Denetim günlüğü: her yeni plan için bir satır. Uygulama hesabı bu tabloya yazamaz, yalnızca okur.
CREATE TABLE IF NOT EXISTS plan_gunlugu (
    gunluk_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    plan_id BIGINT UNSIGNED NOT NULL UNIQUE,
    hesap VARCHAR(100) NOT NULL,
    kapsam VARCHAR(48) NOT NULL,
    toplam_arac INT UNSIGNED NOT NULL,
    toplam_personel INT UNSIGNED NOT NULL,
    kayit_zamani DATETIME NOT NULL,
    FOREIGN KEY (plan_id) REFERENCES planlar(plan_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_turkish_ci COMMENT='GeoFire-DSS tetikleyici v1';

DROP TRIGGER IF EXISTS planlar_kapasite_kontrol;
DROP TRIGGER IF EXISTS planlar_gunluk;

DELIMITER //

-- 1 · Kural: hiçbir plan Türkiye'nin gerçek kapasitesini aşamaz (ulusal_kapasite, en güncel yıl).
-- CHECK kısıtı başka tabloya bakamadığı için bu kural tetikleyiciyle yazılır.
CREATE TRIGGER planlar_kapasite_kontrol
BEFORE INSERT ON planlar
FOR EACH ROW
BEGIN
    DECLARE v_arazoz INT UNSIGNED;
    DECLARE v_personel INT UNSIGNED;
    SELECT MAX(CASE WHEN kalem = 'arazoz' THEN adet END),
           MAX(CASE WHEN kalem = 'personel' THEN adet END)
      INTO v_arazoz, v_personel
      FROM ulusal_kapasite
     WHERE yil = (SELECT MAX(yil) FROM ulusal_kapasite);
    IF v_arazoz IS NOT NULL AND NEW.toplam_arac > v_arazoz THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'GEOFIRE_KAPASITE: Toplam arac Turkiye arazoz sayisini asiyor';
    END IF;
    IF v_personel IS NOT NULL AND NEW.toplam_personel > v_personel THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'GEOFIRE_KAPASITE: Toplam personel Turkiye personel sayisini asiyor';
    END IF;
END//

-- 5 · Günlük: plan eklendikten sonra kaydeden hesabı ve veritabanı saatini yazar.
CREATE TRIGGER planlar_gunluk
AFTER INSERT ON planlar
FOR EACH ROW
BEGIN
    INSERT INTO plan_gunlugu (plan_id, hesap, kapsam, toplam_arac, toplam_personel, kayit_zamani)
    VALUES (NEW.plan_id, USER(), NEW.kapsam, NEW.toplam_arac, NEW.toplam_personel, NOW());
END//

DELIMITER ;
