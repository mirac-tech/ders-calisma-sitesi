"""Veritabanı işlemleri (SQLite).

SQLite, ayrı bir sunucu gerektirmeyen, tek bir dosyada (veritabani.db) duran
ücretsiz bir veritabanıdır. Python'la birlikte hazır gelir (sqlite3 modülü),
ekstra bir şey kurmamız gerekmez. Java'daki JDBC + bir .db dosyası gibi düşün.

Tablolar:
  kullanicilar   -> e-posta, kullanıcı adı, admin mi (şifre yok: e-postaya kod gönderiyoruz)
  kodlar         -> e-postaya gönderilen 6 haneli giriş kodları (hash'lenmiş, 10 dk geçerli)
  sorular        -> sitenin ürettiği her soru (cevabı ve puanı burada saklanır)
  cozumler       -> hangi kullanıcı hangi soruyu çözdü, doğru mu, kaç puan aldı
  calisilanlar   -> kullanıcının çalıştığı konular (son çalışılanlar listesi için)
  bonuslar       -> sorudan gelmeyen puanlar (ör. düello galibiyeti)
  forum_konular, forum_yanitlar -> tartışmalar
  mesajlar       -> kullanıcılar arası özel mesajlar (DM), sadece arkadaşlar arasında
  arkadasliklar  -> arkadaşlık istekleri (Instagram'daki gibi: istek -> kabul)
  sikayetler     -> kullanıcıların şikayet ettiği mesajlar (admin görür, siler)
  duellolar, duello_cevaplar    -> iki kişinin aynı soruları çözdüğü düellolar
"""
import datetime
import json
import os
import random
import secrets
import sqlite3
import time

from werkzeug.security import check_password_hash, generate_password_hash

DOSYA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "veritabani.db")


def baglan():
    """Veritabanına bağlanır. row_factory sayesinde satırlara sözlük gibi
    erişebiliriz: satir["kullanici_adi"]  (Java'da rs.getString("kullanici_adi"))"""
    db = sqlite3.connect(DOSYA)
    db.row_factory = sqlite3.Row
    return db


def tablolari_olustur():
    """Tablolar yoksa oluşturur. Site her açıldığında bir kez çalışır."""
    with baglan() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS kullanicilar (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                eposta        TEXT UNIQUE NOT NULL,
                kullanici_adi TEXT UNIQUE NOT NULL,
                admin         INTEGER NOT NULL DEFAULT 0,
                kayit_tarihi  TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
            );
            CREATE TABLE IF NOT EXISTS kodlar (
                eposta          TEXT PRIMARY KEY,
                kod_hash        TEXT NOT NULL,
                son_gecerlilik  REAL NOT NULL,   -- saniye cinsinden zaman (time.time())
                gonderim        REAL NOT NULL,   -- ne zaman gönderildi (tekrar göndermeyi sınırlamak için)
                deneme          INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS sorular (
                id     INTEGER PRIMARY KEY AUTOINCREMENT,
                soru   TEXT NOT NULL,
                cevap  TEXT NOT NULL,
                puan   INTEGER NOT NULL,
                UNIQUE (soru, cevap)          -- aynı soru iki kez kaydedilmez
            );
            CREATE TABLE IF NOT EXISTS cozumler (
                kullanici_id INTEGER NOT NULL REFERENCES kullanicilar(id),
                soru_id      INTEGER NOT NULL REFERENCES sorular(id),
                dogru        INTEGER NOT NULL,
                puan         INTEGER NOT NULL,
                tarih        TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
                PRIMARY KEY (kullanici_id, soru_id)   -- her soru kişi başı 1 kez puan verir
            );
            CREATE TABLE IF NOT EXISTS calisilanlar (
                kullanici_id INTEGER NOT NULL REFERENCES kullanicilar(id),
                konu         TEXT NOT NULL,
                tarih        TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
                PRIMARY KEY (kullanici_id, konu)
            );
            CREATE TABLE IF NOT EXISTS bonuslar (
                kullanici_id INTEGER NOT NULL REFERENCES kullanicilar(id),
                puan         INTEGER NOT NULL,
                aciklama     TEXT NOT NULL,
                tarih        TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
            );
        """)
        db.executescript("""
            CREATE TABLE IF NOT EXISTS forum_konular (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kullanici_id INTEGER NOT NULL REFERENCES kullanicilar(id),
                baslik TEXT NOT NULL,
                metin  TEXT NOT NULL,
                tarih  TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
            );
            CREATE TABLE IF NOT EXISTS forum_yanitlar (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                konu_id INTEGER NOT NULL REFERENCES forum_konular(id),
                kullanici_id INTEGER NOT NULL REFERENCES kullanicilar(id),
                metin TEXT NOT NULL,
                tarih TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
            );
            CREATE TABLE IF NOT EXISTS mesajlar (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                gonderen_id INTEGER NOT NULL REFERENCES kullanicilar(id),
                alici_id    INTEGER NOT NULL REFERENCES kullanicilar(id),
                metin  TEXT NOT NULL,
                okundu INTEGER NOT NULL DEFAULT 0,
                tarih  TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
            );
            CREATE TABLE IF NOT EXISTS arkadasliklar (
                gonderen_id INTEGER NOT NULL REFERENCES kullanicilar(id),
                alici_id    INTEGER NOT NULL REFERENCES kullanicilar(id),
                durum       TEXT NOT NULL DEFAULT 'bekliyor',    -- bekliyor / kabul
                tarih       TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
                PRIMARY KEY (gonderen_id, alici_id)
            );
            CREATE TABLE IF NOT EXISTS sikayetler (
                tur          TEXT NOT NULL,      -- 'konu', 'yanit' veya 'mesaj'
                icerik_id    INTEGER NOT NULL,
                sikayet_eden INTEGER NOT NULL REFERENCES kullanicilar(id),
                tarih        TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
                PRIMARY KEY (tur, icerik_id, sikayet_eden)
            );
            CREATE TABLE IF NOT EXISTS duellolar (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                konu        TEXT NOT NULL,
                davet_eden  INTEGER NOT NULL REFERENCES kullanicilar(id),
                rakip       INTEGER NOT NULL REFERENCES kullanicilar(id),
                soru_idler  TEXT NOT NULL,       -- JSON liste: [3, 8, 12, ...]
                durum       TEXT NOT NULL DEFAULT 'bekliyor',   -- bekliyor / bitti / reddedildi
                kazanan     INTEGER,
                tarih       TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
            );
            CREATE TABLE IF NOT EXISTS duello_cevaplar (
                duello_id    INTEGER NOT NULL REFERENCES duellolar(id),
                kullanici_id INTEGER NOT NULL REFERENCES kullanicilar(id),
                soru_id      INTEGER NOT NULL REFERENCES sorular(id),
                dogru        INTEGER NOT NULL,
                puan         INTEGER NOT NULL,
                PRIMARY KEY (duello_id, kullanici_id, soru_id)
            );
        """)
        # Eski veritabanında olmayan yeni sütunları ekle (veritabanını silmeden güncelleme)
        sutun_ekle(db, "kullanicilar", "avatar", "TEXT NOT NULL DEFAULT '🙂'")
        sutun_ekle(db, "kullanicilar", "hakkinda", "TEXT NOT NULL DEFAULT ''")
        sutun_ekle(db, "kullanicilar", "yasakli", "INTEGER NOT NULL DEFAULT 0")
        sutun_ekle(db, "sorular", "secenekler", "TEXT")            # admin sorularının şıkları (JSON)
        sutun_ekle(db, "sorular", "konu", "TEXT")
        sutun_ekle(db, "sorular", "ozel", "INTEGER NOT NULL DEFAULT 0")   # 1 = admin ekledi
        sutun_ekle(db, "cozumler", "hiz_bonusu", "INTEGER NOT NULL DEFAULT 0")
        # Bekçi (bekci.py): engellenen IP'ler ve güvenlik olayları
        db.executescript("""
            CREATE TABLE IF NOT EXISTS ip_engelleri (
                ip        TEXT PRIMARY KEY,
                bitis     REAL NOT NULL,              -- engelin biteceği zaman (time.time())
                sayac     INTEGER NOT NULL DEFAULT 0  -- kaçıncı engel (süre buna göre uzar)
            );
            CREATE TABLE IF NOT EXISTS guvenlik_olaylari (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                ip           TEXT NOT NULL,
                kural        TEXT NOT NULL,
                kullanici_id INTEGER,
                adres        TEXT,
                sure_dk      INTEGER NOT NULL,
                zaman        TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
            );
        """)


def sutun_ekle(db, tablo, sutun, tanim):
    """Tabloda bu sütun yoksa ekler. PRAGMA table_info tablonun sütunlarını listeler."""
    sutunlar = [satir["name"] for satir in db.execute(f"PRAGMA table_info({tablo})")]
    if sutun not in sutunlar:
        db.execute(f"ALTER TABLE {tablo} ADD COLUMN {sutun} {tanim}")


# ---------------- Kullanıcılar ----------------

def kullanici_olustur(eposta, kullanici_adi):
    """Yeni kullanıcı kaydeder. İlk kaydolan kişi otomatik olarak admin olur
    (yani sen, siteye ilk sen kaydol!).
    Hata varsa hata mesajını, başarılıysa yeni kullanıcının id'sini döndürür."""
    with baglan() as db:
        ilk_mi = db.execute("SELECT COUNT(*) FROM kullanicilar").fetchone()[0] == 0
        try:
            imlec = db.execute(
                "INSERT INTO kullanicilar (eposta, kullanici_adi, admin) VALUES (?, ?, ?)",
                (eposta, kullanici_adi, 1 if ilk_mi else 0))
            return imlec.lastrowid
        except sqlite3.IntegrityError:      # UNIQUE kuralı bozuldu
            return "Bu kullanıcı adı alınmış, başka bir tane seç."   # aynı anda iki kişi alırsa


def kullanici_adi_var_mi(kullanici_adi):
    with baglan() as db:
        return db.execute("SELECT 1 FROM kullanicilar WHERE kullanici_adi = ?",
                          (kullanici_adi,)).fetchone() is not None


def eposta_ile_bul(eposta):
    with baglan() as db:
        return db.execute("SELECT * FROM kullanicilar WHERE eposta = ?", (eposta,)).fetchone()


# ---------------- Giriş kodları ----------------
KOD_SURESI = 10 * 60        # kod 10 dakika geçerli
TEKRAR_BEKLE = 60           # yeni kod istemek için 60 saniye beklemeli
EN_FAZLA_DENEME = 5         # 5 yanlış denemeden sonra kod iptal


def kod_olustur(eposta):
    """6 haneli rastgele kod üretir, HASH'ini kaydeder, kodun kendisini döndürür.
    Kodu düz yazı saklamayız: veritabanı çalınsa bile kodlar okunamaz.
    60 saniye dolmadan tekrar istenirse None döner."""
    simdi = time.time()
    with baglan() as db:
        eski = db.execute("SELECT gonderim FROM kodlar WHERE eposta = ?", (eposta,)).fetchone()
        if eski and simdi - eski["gonderim"] < TEKRAR_BEKLE:
            return None
        # secrets: şifre/kod üretmek için güvenli rastgele sayı (random modülü tahmin edilebilir)
        kod = f"{secrets.randbelow(1000000):06d}"      # :06d -> 6 haneli, başı 0'la doldurulur
        db.execute("INSERT OR REPLACE INTO kodlar VALUES (?, ?, ?, ?, 0)",
                   (eposta, generate_password_hash(kod), simdi + KOD_SURESI, simdi))
    return kod


def kod_dogrula(eposta, kod):
    """Kod doğruysa True döndürür ve kodu siler (bir kod sadece bir kez kullanılır).
    Yanlışsa hata mesajı döndürür."""
    with baglan() as db:
        k = db.execute("SELECT * FROM kodlar WHERE eposta = ?", (eposta,)).fetchone()
        if k is None or time.time() > k["son_gecerlilik"] or k["deneme"] >= EN_FAZLA_DENEME:
            return "Kodun süresi doldu. Yeni kod iste."
        if not check_password_hash(k["kod_hash"], kod.strip()):
            db.execute("UPDATE kodlar SET deneme = deneme + 1 WHERE eposta = ?", (eposta,))
            return f"Kod yanlış. {EN_FAZLA_DENEME - k['deneme'] - 1} deneme hakkın kaldı."
        db.execute("DELETE FROM kodlar WHERE eposta = ?", (eposta,))
    return True


def kullanici_getir(kullanici_id):
    with baglan() as db:
        return db.execute("SELECT * FROM kullanicilar WHERE id = ?", (kullanici_id,)).fetchone()


# ---------------- Sorular ve puanlar ----------------

def sorulari_kaydet(sorular):
    """Üretilen soruları veritabanına yazar ve her soruya 'id' ekler.
    Soru zaten varsa (INSERT OR IGNORE) eskisinin id'sini kullanırız.
    Böylece sayfayı yenileyip aynı soruyu tekrar çözerek puan kasılamaz."""
    with baglan() as db:
        for s in sorular:
            db.execute("INSERT OR IGNORE INTO sorular (soru, cevap, puan) VALUES (?, ?, ?)",
                       (s["soru"], s["cevap"], s["puan"]))
            s["id"] = db.execute("SELECT id FROM sorular WHERE soru = ? AND cevap = ?",
                                 (s["soru"], s["cevap"])).fetchone()["id"]
    return sorular


SURELI_SANIYE = 20      # süreli modda her soru için süre


def hiz_bonusu_hesapla(puan, gecen_saniye):
    """Ne kadar hızlı cevaplarsan o kadar bonus: hemen cevaplarsan puanın yarısı kadar,
    süre bitmek üzereyken cevaplarsan neredeyse 0. Süre geçtiyse bonus yok."""
    if gecen_saniye is None or gecen_saniye >= SURELI_SANIYE:
        return 0
    return round(puan * 0.5 * (1 - gecen_saniye / SURELI_SANIYE))


def cevap_kaydet(kullanici_id, soru_id, secilen, gecen_saniye=None):
    """Kullanıcının cevabını kontrol eder ve kaydeder.
    Doğru cevabı tarayıcıdan değil, veritabanından okuruz: kimse hile yapamaz.
    gecen_saniye: süreli modda sorunun gösterilmesinden beri geçen süre (sunucu ölçer).
    Dönen sözlük: dogru, kazanilan (puan), bonus (hız bonusu), ilk_deneme"""
    with baglan() as db:
        soru = db.execute("SELECT * FROM sorular WHERE id = ?", (soru_id,)).fetchone()
        if soru is None:
            return None
        dogru = secilen == soru["cevap"]
        if not soru["ozel"]:
            # PDF'ten / konudan üretilen sorular sadece PRATİK: puan vermez.
            # Yoksa biri kendi PDF'ini yükleyip sınırsız soru üretir, sınırsız puan toplardı.
            return {"dogru": dogru, "cevap": soru["cevap"], "pratik": True, "kazanilan": 0, "bonus": 0}
        bonus = hiz_bonusu_hesapla(soru["puan"], gecen_saniye) if dogru else 0
        kazanilan = soru["puan"] + bonus if dogru else 0
        # Daha önce çözdüyse (PRIMARY KEY çakışır) hiçbir şey yazılmaz
        imlec = db.execute(
            "INSERT OR IGNORE INTO cozumler (kullanici_id, soru_id, dogru, puan, hiz_bonusu) VALUES (?, ?, ?, ?, ?)",
            (kullanici_id, soru_id, int(dogru), kazanilan, bonus))
        ilk_deneme = imlec.rowcount == 1
    return {"dogru": dogru, "cevap": soru["cevap"], "kazanilan": kazanilan if ilk_deneme else 0,
            "bonus": bonus if ilk_deneme else 0, "ilk_deneme": ilk_deneme}


def cevap_kontrol(soru_id, secilen):
    """Sadece doğru mu diye bakar, hiçbir şey kaydetmez (giriş yapmamış kullanıcı için).
    Yarışma sorularının cevabını giriş yapmayana SÖYLEMEYİZ: yoksa biri çıkış yapıp
    cevapları öğrenir, sonra giriş yapıp hepsini doğru cevaplardı."""
    with baglan() as db:
        soru = db.execute("SELECT cevap, ozel FROM sorular WHERE id = ?", (soru_id,)).fetchone()
    if soru is None:
        return None
    if soru["ozel"]:
        return {"dogru": False, "cevap": None, "kilitli": True}
    return {"dogru": secilen == soru["cevap"], "cevap": soru["cevap"]}


def konu_kaydet(kullanici_id, konu):
    """Çalışılan konuyu kaydeder; zaten varsa tarihini günceller."""
    with baglan() as db:
        db.execute("INSERT OR REPLACE INTO calisilanlar (kullanici_id, konu) VALUES (?, ?)",
                   (kullanici_id, konu))


def son_konular(kullanici_id, kac_tane=6):
    with baglan() as db:
        satirlar = db.execute(
            "SELECT konu FROM calisilanlar WHERE kullanici_id = ? ORDER BY tarih DESC LIMIT ?",
            (kullanici_id, kac_tane)).fetchall()
    return [s["konu"] for s in satirlar]


# ---------------- Skor tablosu ----------------
# Her kullanıcının toplamları. :bas tarihinden sonraki kayıtlar sayılır:
# bütün zamanlar için '0000', haftalık için bu haftanın pazartesisi.
# (SELECT ...) içindeki sorgulara "alt sorgu" denir: her kullanıcı için ayrı hesaplanır.
TOPLAMLAR = """
    SELECT k.id, k.kullanici_adi, k.eposta, k.admin, k.kayit_tarihi, k.avatar, k.yasakli,
        (SELECT COALESCE(SUM(puan), 0) FROM cozumler WHERE kullanici_id = k.id AND tarih >= :bas)
      + (SELECT COALESCE(SUM(puan), 0) FROM bonuslar WHERE kullanici_id = k.id AND tarih >= :bas) AS puan,
        (SELECT COUNT(*) FROM cozumler WHERE kullanici_id = k.id AND tarih >= :bas) AS cozulen,
        (SELECT COALESCE(SUM(dogru), 0) FROM cozumler WHERE kullanici_id = k.id AND tarih >= :bas) AS dogru,
        (SELECT COUNT(*) FROM cozumler WHERE kullanici_id = k.id AND hiz_bonusu > 0) AS hizli,
        (SELECT COUNT(*) FROM calisilanlar WHERE kullanici_id = k.id) AS konu_sayisi
    FROM kullanicilar k
    WHERE k.yasakli = 0 OR :yasaklilar = 1
    ORDER BY puan DESC, dogru DESC, k.id
"""


def bu_pazartesi():
    """Bu haftanın pazartesi gününün başlangıcı, ör. '2026-12-07 00:00:00'.
    weekday(): pazartesi=0, salı=1 ... pazar=6. O kadar gün geri gideriz."""
    bugun = datetime.date.today()
    pazartesi = bugun - datetime.timedelta(days=bugun.weekday())
    return pazartesi.isoformat() + " 00:00:00"


def skor_tablosu(haftalik=False, yasaklilar=False):
    """Kullanıcılar puana göre sıralı. Her satıra 'sira' (1, 2, 3...) ve
    'basari' (doğru yüzdesi) ekleriz. Yasaklı kullanıcılar sadece admin tablosunda görünür."""
    bas = bu_pazartesi() if haftalik else "0000"
    with baglan() as db:
        satirlar = [dict(s) for s in db.execute(TOPLAMLAR, {"bas": bas, "yasaklilar": int(yasaklilar)})]
    for i, s in enumerate(satirlar, start=1):
        s["sira"] = i
        s["basari"] = round(s["dogru"] / s["cozulen"] * 100) if s["cozulen"] else 0
    return satirlar


def istatistikler(kullanici_id):
    """Bir kullanıcının istatistikleri (ana sayfa ve profil için)."""
    for s in skor_tablosu():
        if s["id"] == kullanici_id:
            haftalik = {h["id"]: h for h in skor_tablosu(haftalik=True)}
            s["haftalik_puan"] = haftalik[kullanici_id]["puan"]
            s["haftalik_sira"] = haftalik[kullanici_id]["sira"]
            return s
    return None


def bonus_ekle(kullanici_id, puan, aciklama):
    with baglan() as db:
        db.execute("INSERT INTO bonuslar (kullanici_id, puan, aciklama) VALUES (?, ?, ?)",
                   (kullanici_id, puan, aciklama))


# ---------------- Profil ----------------

def kullanici_adi_ile_bul(kullanici_adi):
    with baglan() as db:
        return db.execute("SELECT * FROM kullanicilar WHERE kullanici_adi = ?", (kullanici_adi,)).fetchone()


def profil_guncelle(kullanici_id, avatar, hakkinda):
    with baglan() as db:
        db.execute("UPDATE kullanicilar SET avatar = ?, hakkinda = ? WHERE id = ?",
                   (avatar, hakkinda, kullanici_id))


def calisilan_konular(kullanici_id):
    return son_konular(kullanici_id, kac_tane=100)


# ---------------- Admin: yasaklama ve özel sorular ----------------

def yasak_degistir(kullanici_id, yasakli):
    with baglan() as db:
        db.execute("UPDATE kullanicilar SET yasakli = ? WHERE id = ? AND admin = 0",
                   (int(yasakli), kullanici_id))       # admin kendini yasaklayamasın


def ozel_soru_ekle(soru, cevap, yanlislar, puan, konu):
    """Admin'in yazdığı soruyu kaydeder. Şıkları JSON metni olarak saklarız:
    json.dumps(['a', 'b']) -> '["a", "b"]'  (Java'da Gson/Jackson ile yapılan iş)"""
    secenekler = [cevap] + [y for y in yanlislar if y]
    with baglan() as db:
        try:
            db.execute("INSERT INTO sorular (soru, cevap, puan, secenekler, konu, ozel) VALUES (?, ?, ?, ?, ?, 1)",
                       (soru, cevap, puan, json.dumps(secenekler, ensure_ascii=False), konu))
        except sqlite3.IntegrityError:
            return "Bu soru zaten var."
    return None


def ozel_sorular(konu=None):
    """Admin'in eklediği sorular. konu verilirse sadece o konununkiler."""
    with baglan() as db:
        if konu:
            satirlar = db.execute("SELECT * FROM sorular WHERE ozel = 1 AND konu = ? ORDER BY id DESC", (konu,))
        else:
            satirlar = db.execute("SELECT * FROM sorular WHERE ozel = 1 ORDER BY id DESC")
        sorular = []
        for s in satirlar:
            d = dict(s)
            d["secenekler"] = json.loads(d["secenekler"] or "[]")
            sorular.append(d)
    return sorular


def ozel_soru_konulari():
    """Admin sorularının konuları ve her konuda kaç soru olduğu."""
    with baglan() as db:
        return [dict(s) for s in db.execute(
            "SELECT konu, COUNT(*) AS sayi, SUM(puan) AS toplam FROM sorular WHERE ozel = 1 GROUP BY konu ORDER BY konu")]


def ozel_soru_sil(soru_id):
    """Soruyu siler. Daha önce çözenlerin kazandığı puanlar silinmez (cozumler tablosunda kalır)."""
    with baglan() as db:
        db.execute("DELETE FROM sorular WHERE id = ? AND ozel = 1", (soru_id,))



# ================= TOPLULUK: forum, mesajlar, şikayetler =================

def _satirlar(sorgu, parametreler=()):
    """Sorguyu çalıştırıp sonuçları sözlük listesi olarak döndürür (kısaltma)."""
    with baglan() as db:
        return [dict(s) for s in db.execute(sorgu, parametreler)]


def forum_konulari():
    return _satirlar("""
        SELECT f.*, k.kullanici_adi, k.avatar,
               (SELECT COUNT(*) FROM forum_yanitlar WHERE konu_id = f.id) AS yanit_sayisi,
               COALESCE((SELECT MAX(tarih) FROM forum_yanitlar WHERE konu_id = f.id), f.tarih) AS son_hareket
        FROM forum_konular f JOIN kullanicilar k ON k.id = f.kullanici_id
        WHERE k.yasakli = 0
        ORDER BY son_hareket DESC""")


def forum_konusu(konu_id):
    sonuc = _satirlar("""SELECT f.*, k.kullanici_adi, k.avatar FROM forum_konular f
                         JOIN kullanicilar k ON k.id = f.kullanici_id WHERE f.id = ?""", (konu_id,))
    return sonuc[0] if sonuc else None


def forum_yanitlari(konu_id):
    return _satirlar("""SELECT y.*, k.kullanici_adi, k.avatar FROM forum_yanitlar y
                        JOIN kullanicilar k ON k.id = y.kullanici_id
                        WHERE y.konu_id = ? AND k.yasakli = 0 ORDER BY y.id""", (konu_id,))


def forum_konu_ac(kullanici_id, baslik, metin):
    with baglan() as db:
        return db.execute("INSERT INTO forum_konular (kullanici_id, baslik, metin) VALUES (?, ?, ?)",
                          (kullanici_id, baslik, metin)).lastrowid


def forum_yanit_yaz(konu_id, kullanici_id, metin):
    with baglan() as db:
        db.execute("INSERT INTO forum_yanitlar (konu_id, kullanici_id, metin) VALUES (?, ?, ?)",
                   (konu_id, kullanici_id, metin))


def icerik_sil(tur, icerik_id):
    """Admin silmesi. Konu silinirse yanıtları da silinir. Şikayetleri de temizleriz."""
    with baglan() as db:
        if tur == "konu":
            db.execute("DELETE FROM forum_yanitlar WHERE konu_id = ?", (icerik_id,))
            db.execute("DELETE FROM forum_konular WHERE id = ?", (icerik_id,))
        elif tur == "yanit":
            db.execute("DELETE FROM forum_yanitlar WHERE id = ?", (icerik_id,))
        elif tur == "mesaj":
            db.execute("DELETE FROM mesajlar WHERE id = ?", (icerik_id,))
        db.execute("DELETE FROM sikayetler WHERE tur = ? AND icerik_id = ?", (tur, icerik_id))


def sikayet_et(tur, icerik_id, kullanici_id):
    with baglan() as db:
        db.execute("INSERT OR IGNORE INTO sikayetler (tur, icerik_id, sikayet_eden) VALUES (?, ?, ?)",
                   (tur, icerik_id, kullanici_id))


def sikayetli_icerikler():
    """Admin paneli için: şikayet edilen her içerik, metni, yazarı ve kaç şikayet aldığı.
    Admin özel mesajları sadece şikayet edilirse görür (gizlilik)."""
    return _satirlar("""
        SELECT s.tur, s.icerik_id, COUNT(*) AS sikayet_sayisi,
               CASE s.tur WHEN 'konu'  THEN (SELECT baslik || ': ' || metin FROM forum_konular WHERE id = s.icerik_id)
                          WHEN 'yanit' THEN (SELECT metin FROM forum_yanitlar WHERE id = s.icerik_id)
                          ELSE (SELECT metin FROM mesajlar WHERE id = s.icerik_id) END AS metin,
               CASE s.tur WHEN 'konu'  THEN (SELECT kullanici_id FROM forum_konular WHERE id = s.icerik_id)
                          WHEN 'yanit' THEN (SELECT kullanici_id FROM forum_yanitlar WHERE id = s.icerik_id)
                          ELSE (SELECT gonderen_id FROM mesajlar WHERE id = s.icerik_id) END AS yazar_id
        FROM sikayetler s GROUP BY s.tur, s.icerik_id ORDER BY sikayet_sayisi DESC""")


def mesaj_gonder(gonderen_id, alici_id, metin):
    with baglan() as db:
        db.execute("INSERT INTO mesajlar (gonderen_id, alici_id, metin) VALUES (?, ?, ?)",
                   (gonderen_id, alici_id, metin))


def sohbetler(kullanici_id):
    """Kullanıcının mesajlaştığı herkes, son mesaj ve okunmamış sayısıyla."""
    return _satirlar("""
        SELECT k.id, k.kullanici_adi, k.avatar,
               MAX(m.tarih) AS son_tarih,
               (SELECT metin FROM mesajlar WHERE (gonderen_id = k.id AND alici_id = :ben)
                   OR (gonderen_id = :ben AND alici_id = k.id) ORDER BY id DESC LIMIT 1) AS son_mesaj,
               SUM(CASE WHEN m.alici_id = :ben AND m.okundu = 0 THEN 1 ELSE 0 END) AS okunmamis
        FROM mesajlar m
        JOIN kullanicilar k ON k.id = CASE WHEN m.gonderen_id = :ben THEN m.alici_id ELSE m.gonderen_id END
        WHERE (m.gonderen_id = :ben OR m.alici_id = :ben) AND k.yasakli = 0
        GROUP BY k.id ORDER BY son_tarih DESC""", {"ben": kullanici_id})


def sohbet(ben, diger):
    """İki kişi arasındaki mesajlar. Açınca bana gelenleri 'okundu' yaparız."""
    with baglan() as db:
        db.execute("UPDATE mesajlar SET okundu = 1 WHERE gonderen_id = ? AND alici_id = ?", (diger, ben))
    return _satirlar("""SELECT * FROM mesajlar WHERE (gonderen_id = ? AND alici_id = ?)
                        OR (gonderen_id = ? AND alici_id = ?) ORDER BY id""", (ben, diger, diger, ben))


def okunmamis_sayisi(kullanici_id):
    with baglan() as db:
        return db.execute("SELECT COUNT(*) FROM mesajlar WHERE alici_id = ? AND okundu = 0",
                          (kullanici_id,)).fetchone()[0]


# ---------------- Arkadaşlık istekleri ----------------
# Bir satır = bir istek. A, B'ye istek atınca (A, B, 'bekliyor') eklenir.
# B kabul edince durum 'kabul' olur. Reddederse satır silinir.

def arkadaslik_durumu(ben, o):
    """İki kişi arasındaki durum: 'arkadas', 'gonderdim', 'geldi' veya 'yok'."""
    with baglan() as db:
        satir = db.execute("""SELECT * FROM arkadasliklar WHERE (gonderen_id = ? AND alici_id = ?)
                              OR (gonderen_id = ? AND alici_id = ?)""", (ben, o, o, ben)).fetchone()
    if satir is None:
        return "yok"
    if satir["durum"] == "kabul":
        return "arkadas"
    return "gonderdim" if satir["gonderen_id"] == ben else "geldi"


def arkadas_mi(ben, o):
    return arkadaslik_durumu(ben, o) == "arkadas"


def istek_gonder(ben, o):
    """İstek gönderir. O kişi bana zaten istek attıysa, ikisi direkt arkadaş olur."""
    durum = arkadaslik_durumu(ben, o)
    if durum == "geldi":
        istek_kabul(ben, o)
    elif durum == "yok":
        with baglan() as db:
            db.execute("INSERT INTO arkadasliklar (gonderen_id, alici_id) VALUES (?, ?)", (ben, o))


def istek_kabul(ben, gonderen):
    with baglan() as db:
        db.execute("UPDATE arkadasliklar SET durum = 'kabul' WHERE gonderen_id = ? AND alici_id = ?",
                   (gonderen, ben))


def arkadasligi_sil(ben, o):
    """İsteği reddet, gönderdiğin isteği geri al veya arkadaşlıktan çıkar: hepsi aynı iş, satırı sil."""
    with baglan() as db:
        db.execute("""DELETE FROM arkadasliklar WHERE (gonderen_id = ? AND alici_id = ?)
                      OR (gonderen_id = ? AND alici_id = ?)""", (ben, o, o, ben))


def gelen_istekler(ben):
    return _satirlar("""SELECT k.id, k.kullanici_adi, k.avatar, a.tarih FROM arkadasliklar a
                        JOIN kullanicilar k ON k.id = a.gonderen_id
                        WHERE a.alici_id = ? AND a.durum = 'bekliyor' AND k.yasakli = 0
                        ORDER BY a.tarih DESC""", (ben,))


def bekleyen_istek_sayisi(ben):
    return len(gelen_istekler(ben))


def arkadaslar(ben):
    return _satirlar("""SELECT k.id, k.kullanici_adi, k.avatar FROM arkadasliklar a
                        JOIN kullanicilar k ON k.id = CASE WHEN a.gonderen_id = :ben THEN a.alici_id ELSE a.gonderen_id END
                        WHERE (a.gonderen_id = :ben OR a.alici_id = :ben) AND a.durum = 'kabul' AND k.yasakli = 0
                        ORDER BY k.kullanici_adi""", {"ben": ben})


def kullanicilar_listesi(haric_id):
    """Düello rakibi / mesaj alıcısı seçmek için diğer kullanıcılar."""
    return _satirlar("SELECT id, kullanici_adi, avatar FROM kullanicilar WHERE yasakli = 0 AND id != ? "
                     "ORDER BY kullanici_adi", (haric_id,))


def topluluk_sayilari(kullanici_id):
    """Rozetler için: forumda kaç mesaj yazdı, kaç düello kazandı/oynadı."""
    with baglan() as db:
        forum = db.execute("SELECT (SELECT COUNT(*) FROM forum_konular WHERE kullanici_id = :k)"
                           " + (SELECT COUNT(*) FROM forum_yanitlar WHERE kullanici_id = :k)",
                           {"k": kullanici_id}).fetchone()[0]
        galibiyet = db.execute("SELECT COUNT(*) FROM duellolar WHERE kazanan = ?", (kullanici_id,)).fetchone()[0]
        oynanan = db.execute("SELECT COUNT(*) FROM duellolar WHERE durum = 'bitti' AND (davet_eden = :k OR rakip = :k)",
                             {"k": kullanici_id}).fetchone()[0]
    return {"forum_mesaj": forum, "duello_galibiyet": galibiyet, "duello_oynanan": oynanan}


# ================= DÜELLO =================
DUELLO_SORU_SAYISI = 5
DUELLO_BONUSU = 30          # kazanana skor tablosu için bonus puan
GUNLUK_DUELLO_BONUSU = 3    # günde en fazla 3 düellodan bonus (arkadaşınla sürekli düello yapıp puan kasılmasın)


def duello_olustur(davet_eden, rakip, konu, soru_idler):
    with baglan() as db:
        return db.execute("INSERT INTO duellolar (konu, davet_eden, rakip, soru_idler) VALUES (?, ?, ?, ?)",
                          (konu, davet_eden, rakip, json.dumps(soru_idler))).lastrowid


def duello_getir(duello_id):
    sonuc = _satirlar("""SELECT d.*, a.kullanici_adi AS davet_eden_adi, a.avatar AS davet_eden_avatar,
                                b.kullanici_adi AS rakip_adi, b.avatar AS rakip_avatar
                         FROM duellolar d JOIN kullanicilar a ON a.id = d.davet_eden
                         JOIN kullanicilar b ON b.id = d.rakip WHERE d.id = ?""", (duello_id,))
    if not sonuc:
        return None
    d = sonuc[0]
    d["soru_idler"] = json.loads(d["soru_idler"])
    return d


def duello_sorulari(duello):
    """Düellonun soruları, CEVAPSIZ (sayfaya gidecek)."""
    with baglan() as db:
        sorular = []
        for soru_id in duello["soru_idler"]:
            s = dict(db.execute("SELECT id, soru, puan, secenekler FROM sorular WHERE id = ?", (soru_id,)).fetchone())
            s["secenekler"] = json.loads(s["secenekler"] or "[]")
            random.shuffle(s["secenekler"])     # doğru cevap hep ilk sırada olmasın!
            sorular.append(s)
    return sorular


def duellolarim(kullanici_id):
    return _satirlar("""SELECT d.*, a.kullanici_adi AS davet_eden_adi, b.kullanici_adi AS rakip_adi,
                               (SELECT COUNT(*) FROM duello_cevaplar WHERE duello_id = d.id AND kullanici_id = :k) AS benim_cevap
                        FROM duellolar d JOIN kullanicilar a ON a.id = d.davet_eden
                        JOIN kullanicilar b ON b.id = d.rakip
                        WHERE d.davet_eden = :k OR d.rakip = :k ORDER BY d.id DESC LIMIT 30""", {"k": kullanici_id})


def bekleyen_duello_sayisi(kullanici_id):
    """Bana gelen ve henüz oynamadığım düellolar (menüde rozet olarak gösterilir)."""
    with baglan() as db:
        return db.execute("""SELECT COUNT(*) FROM duellolar d WHERE d.rakip = ? AND d.durum = 'bekliyor'
                             AND NOT EXISTS (SELECT 1 FROM duello_cevaplar WHERE duello_id = d.id AND kullanici_id = d.rakip)""",
                          (kullanici_id,)).fetchone()[0]


def duello_skorlari(duello):
    """Her oyuncunun kaç soruyu cevapladığı ve puanı: {kullanici_id: {"cevap": 3, "puan": 40, "dogru": 2}}"""
    skorlar = {duello["davet_eden"]: {"cevap": 0, "puan": 0, "dogru": 0},
               duello["rakip"]: {"cevap": 0, "puan": 0, "dogru": 0}}
    for s in _satirlar("""SELECT kullanici_id, COUNT(*) AS cevap, SUM(puan) AS puan, SUM(dogru) AS dogru
                          FROM duello_cevaplar WHERE duello_id = ? GROUP BY kullanici_id""", (duello["id"],)):
        skorlar[s["kullanici_id"]] = {"cevap": s["cevap"], "puan": s["puan"], "dogru": s["dogru"]}
    return skorlar


def duello_cevap_kaydet(duello, kullanici_id, soru_id, secilen, gecen_saniye):
    """Düello cevabını kaydeder. İki oyuncu da bütün soruları bitirince düelloyu bitirir."""
    with baglan() as db:
        soru = db.execute("SELECT * FROM sorular WHERE id = ?", (soru_id,)).fetchone()
        dogru = secilen == soru["cevap"]
        bonus = hiz_bonusu_hesapla(soru["puan"], gecen_saniye) if dogru else 0
        puan = soru["puan"] + bonus if dogru else 0
        db.execute("INSERT OR IGNORE INTO duello_cevaplar VALUES (?, ?, ?, ?, ?)",
                   (duello["id"], kullanici_id, soru_id, int(dogru), puan))
    skorlar = duello_skorlari(duello)
    n = len(duello["soru_idler"])
    if duello["durum"] == "bekliyor" and all(s["cevap"] >= n for s in skorlar.values()):
        duello_bitir(duello, skorlar)
    return {"dogru": dogru, "cevap": soru["cevap"], "kazanilan": puan, "bonus": bonus, "ilk_deneme": True}


def duello_bitir(duello, skorlar):
    a, b = duello["davet_eden"], duello["rakip"]
    kazanan = a if skorlar[a]["puan"] > skorlar[b]["puan"] else b if skorlar[b]["puan"] > skorlar[a]["puan"] else None
    with baglan() as db:
        db.execute("UPDATE duellolar SET durum = 'bitti', kazanan = ? WHERE id = ?", (kazanan, duello["id"]))
        if kazanan:
            bugun = db.execute("""SELECT COUNT(*) FROM bonuslar WHERE kullanici_id = ? AND aciklama LIKE 'Düello%'
                                  AND tarih >= date('now', 'localtime')""", (kazanan,)).fetchone()[0]
            if bugun < GUNLUK_DUELLO_BONUSU:
                db.execute("INSERT INTO bonuslar (kullanici_id, puan, aciklama) VALUES (?, ?, ?)",
                           (kazanan, DUELLO_BONUSU, f"Düello galibiyeti #{duello['id']}"))


def duello_reddet(duello_id, kullanici_id):
    with baglan() as db:
        db.execute("UPDATE duellolar SET durum = 'reddedildi' WHERE id = ? AND rakip = ? AND durum = 'bekliyor'",
                   (duello_id, kullanici_id))


def rastgele_ozel_sorular(konu, kac_tane):
    with baglan() as db:
        return [s["id"] for s in db.execute(
            "SELECT id FROM sorular WHERE ozel = 1 AND konu = ? ORDER BY RANDOM() LIMIT ?", (konu, kac_tane))]


def secenekleri_kaydet(sorular):
    """Vikipedi'den üretilen düello sorularının şıklarını da saklarız (sayfaya cevapsız gönderebilmek için)."""
    with baglan() as db:
        for s in sorular:
            db.execute("UPDATE sorular SET secenekler = ? WHERE id = ?",
                       (json.dumps(s["secenekler"], ensure_ascii=False), s["id"]))


tablolari_olustur()


# ---------------- Bekçi (güvenlik) ----------------

def ip_engel_kalan(ip):
    """IP engelliyse kalan saniyeyi, değilse 0 döndürür."""
    with baglan() as db:
        satir = db.execute("SELECT bitis FROM ip_engelleri WHERE ip = ?", (ip,)).fetchone()
    if satir is None:
        return 0
    return max(0, int(satir["bitis"] - time.time()))


def ip_engelle(ip, kural, sureler, kullanici_id, adres):
    """IP'yi engeller. Daha önce engellendiyse bir sonraki (daha uzun) süreyi kullanır.
    Kaç saniye engellendiğini döndürür."""
    with baglan() as db:
        satir = db.execute("SELECT sayac FROM ip_engelleri WHERE ip = ?", (ip,)).fetchone()
        sayac = (satir["sayac"] if satir else 0) + 1
        sure = sureler[min(sayac, len(sureler)) - 1]
        db.execute("INSERT OR REPLACE INTO ip_engelleri (ip, bitis, sayac) VALUES (?, ?, ?)",
                   (ip, time.time() + sure, sayac))
        db.execute("INSERT INTO guvenlik_olaylari (ip, kural, kullanici_id, adres, sure_dk) VALUES (?, ?, ?, ?, ?)",
                   (ip, kural, kullanici_id, adres, sure // 60))
    return sure


def guvenlik_raporu():
    """Admin paneli için: aktif engeller ve son 50 olay."""
    with baglan() as db:
        aktif = [dict(s) for s in db.execute(
            "SELECT ip, sayac, CAST(bitis - ? AS INTEGER) AS kalan FROM ip_engelleri WHERE bitis > ? ORDER BY bitis DESC",
            (time.time(), time.time()))]
        olaylar = [dict(s) for s in db.execute(
            """SELECT g.*, k.kullanici_adi FROM guvenlik_olaylari g
               LEFT JOIN kullanicilar k ON k.id = g.kullanici_id ORDER BY g.id DESC LIMIT 50""")]
    return aktif, olaylar


def ip_engel_kaldir(ip):
    """Admin engeli kaldırır; sayaç da sıfırlanır."""
    with baglan() as db:
        db.execute("DELETE FROM ip_engelleri WHERE ip = ?", (ip,))
