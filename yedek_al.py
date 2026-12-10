"""Veritabanının günlük yedeğini alır: yedekler/veritabani-2026-12-10.db.gz

PythonAnywhere'deki günlük görevde her gece çalışır. sqlite3'ün backup() fonksiyonu,
site çalışırken bile tutarlı bir kopya alır (dosyayı düz kopyalamak yarım kalabilir).
gzip ile sıkıştırıyoruz ki 512 MB'lık disk dolmasın.

Saklama: son 14 günün yedeği + her ayın 1'inde alınan yedek SÜRESİZ saklanır.
(Silinen sadece 14 günden eski ara yedekler; asıl veritabanına asla dokunulmaz.)

Geri yüklemek için (önce siteyi durdur / Reload'dan önce):
  gunzip -c yedekler/veritabani-2026-12-10.db.gz > veritabani.db
"""
import datetime
import gzip
import os
import shutil
import sqlite3

from veritabani import DOSYA

KLASOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "yedekler")
SAKLA_GUN = 14


def yedek_al():
    os.makedirs(KLASOR, exist_ok=True)
    bugun = datetime.date.today()
    hedef = os.path.join(KLASOR, f"veritabani-{bugun.isoformat()}.db")
    kaynak = sqlite3.connect(DOSYA)
    kopya = sqlite3.connect(hedef)
    with kopya:
        kaynak.backup(kopya)          # Java'da JDBC ile yapılamayan, SQLite'a özel güvenli kopya
    kopya.close()
    kaynak.close()
    with open(hedef, "rb") as giris, gzip.open(hedef + ".gz", "wb") as cikis:
        shutil.copyfileobj(giris, cikis)
    os.remove(hedef)                  # sıkıştırılmamış geçici kopyayı sil
    print(f"Yedek alındı: {hedef}.gz ({os.path.getsize(hedef + '.gz') // 1024} KB)")
    eskileri_temizle(bugun)


def eskileri_temizle(bugun):
    for ad in sorted(os.listdir(KLASOR)):
        if not (ad.startswith("veritabani-") and ad.endswith(".db.gz")):
            continue
        try:
            tarih = datetime.date.fromisoformat(ad[len("veritabani-"):-len(".db.gz")])
        except ValueError:
            continue
        if tarih.day != 1 and (bugun - tarih).days > SAKLA_GUN:   # ayın 1'i hep kalır
            os.remove(os.path.join(KLASOR, ad))
            print(f"Eski ara yedek silindi: {ad}")


if __name__ == "__main__":
    yedek_al()
