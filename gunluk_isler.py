"""Günde bir kez kendiliğinden çalışan işler: veritabanı yedeği + yeni haftalık içerik.

PythonAnywhere'in ücretsiz planında zamanlanmış görev (cron) yok. Bu yüzden işi
sitenin kendisine yaptırıyoruz: Gün içindeki İLK ziyaretçi geldiğinde, arka planda
(ayrı bir thread'de, ziyaretçiyi bekletmeden) şunlar yapılır:
  1. Veritabanı yedeği (yedek_al.py)
  2. Ajanların GitHub'a eklediği icerik/sorular.json ve icerik/bilgiler.json indirilir
  3. Yeni sorular veritabanına aktarılır (icerik_aktar.py)
Java'da: new Thread(() -> ...).start() ile aynı mantık.

Admin panelindeki "Şimdi çalıştır" butonu da aynı işi elle başlatır.
"""
import datetime
import json
import os
import threading
import urllib.request

KLASOR = os.path.dirname(os.path.abspath(__file__))
DAMGA = os.path.join(KLASOR, "yedekler", ".son_calisma")   # en son hangi gün çalıştı
HAM_ADRES = "https://raw.githubusercontent.com/mirac-tech/ders-calisma-sitesi/master/icerik/"
DOSYALAR = ["sorular.json", "bilgiler.json"]
# İndirilenler ayrı klasöre (gitignore'da) yazılır; böylece "git pull" ile çakışmaz.
CANLI = os.path.join(KLASOR, "icerik_canli")


def icerik_yolu(ad):
    """Önce GitHub'dan indirilmiş güncel kopya, yoksa repodaki dosya."""
    canli = os.path.join(CANLI, ad)
    return canli if os.path.exists(canli) else os.path.join(KLASOR, "icerik", ad)
_kilit = threading.Lock()


def icerigi_indir():
    """GitHub'daki güncel JSON dosyalarını indirir. Bozuk ya da inmezse eskisi kalır."""
    for ad in DOSYALAR:
        try:
            with urllib.request.urlopen(HAM_ADRES + ad, timeout=20) as cevap:
                veri = cevap.read()
            json.loads(veri)                       # geçerli JSON mu? değilse hata fırlatır
            os.makedirs(CANLI, exist_ok=True)
            yol = os.path.join(CANLI, ad)
            with open(yol + ".yeni", "wb") as f:
                f.write(veri)
            os.replace(yol + ".yeni", yol)          # yarım dosya kalmasın diye önce .yeni'ye yaz
            print(f"[günlük] {ad} indirildi")
        except Exception as hata:
            print(f"[günlük] {ad} indirilemedi: {hata}")


def isleri_yap():
    if not _kilit.acquire(blocking=False):          # zaten çalışıyorsa ikinciyi başlatma
        return
    try:
        import yedek_al
        import icerik_aktar
        try:
            yedek_al.yedek_al()
        except Exception as hata:
            print(f"[günlük] yedek alınamadı: {hata}")
        icerigi_indir()
        try:
            icerik_aktar.aktar()
        except Exception as hata:
            print(f"[günlük] aktarma hatası: {hata}")
    finally:
        _kilit.release()


def son_calisma():
    try:
        with open(DAMGA, encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def gerekirse_calistir():
    """Her istekte çağrılır ama çok hızlıdır: bugün çalıştıysa hemen döner."""
    bugun = datetime.date.today().isoformat()
    if son_calisma() == bugun:
        return
    os.makedirs(os.path.dirname(DAMGA), exist_ok=True)
    with open(DAMGA, "w", encoding="utf-8") as f:   # önce damgayı bas: ikinci istek tekrar başlatmasın
        f.write(bugun)
    simdi_calistir()


def simdi_calistir():
    threading.Thread(target=isleri_yap, daemon=True).start()
