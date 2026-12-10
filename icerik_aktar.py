"""Ajanların GitHub'a eklediği haftalık soruları veritabanına aktarır.

PythonAnywhere'de her gün otomatik çalışır (Görevler / Tasks sekmesi):
  cd /home/ahmtmrcdmr/ders-calisma-sitesi && git pull -q && python3.13 icerik_aktar.py

Aynı soru ikinci kez eklenmez (veritabanında UNIQUE kuralı var), yani her gün
çalışması sorun değil. Günün bilgileri (icerik/bilgiler.json) veritabanına
girmez, site onları dosyadan kendisi okur.
"""
import json
import os

import veritabani as vt
from icerik_sifre import KLASOR, coz

SORU_DOSYASI = os.path.join(KLASOR, "icerik", "sorular.json")


def aktar():
    if not os.path.exists(SORU_DOSYASI):
        print("Henüz haftalık soru yok.")
        return
    with open(SORU_DOSYASI, encoding="utf-8") as f:
        sorular = json.load(f)
    vt.tablolari_olustur()
    yeni = 0
    for s in sorular:
        try:
            gizli = coz(s["sifreli"])
        except Exception as hata:  # anahtar yoksa ya da veri bozuksa o soruyu atla
            print(f"{s.get('id')}: açılamadı ({hata.__class__.__name__}), atlandı")
            continue
        hata = vt.ozel_soru_ekle(s["soru"], gizli["cevap"], gizli["yanlislar"], int(s["puan"]), s["konu"])
        if hata is None:
            yeni += 1
            print(f"{s['id']}: eklendi ({s['zorluk']}, {s['puan']} puan)")
    print(f"Bitti: {yeni} yeni soru eklendi.")


if __name__ == "__main__":
    aktar()
