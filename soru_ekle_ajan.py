"""Haftalık soru ajanının kullandığı araç: soruyu şifreleyip icerik/sorular.json'a ekler.

  python soru_ekle_ajan.py --konu "Yazılım - Python" --soru "... ______ ..." \
      --cevap "doğru" --yanlis "y1" "y2" "y3"

Zorluk sırası kendiliğinden döner: kolay -> orta -> zor -> kolay ...
(son eklenen sorunun zorluğuna bakar). --sonraki-zorluk ile sadece sırayı öğrenebilirsin.
"""
import argparse
import datetime
import json
import os

from icerik_sifre import KLASOR, sifrele

SORU_DOSYASI = os.path.join(KLASOR, "icerik", "sorular.json")
DONGU = [("kolay", 10), ("orta", 20), ("zor", 30)]


def oku():
    if not os.path.exists(SORU_DOSYASI):
        return []
    with open(SORU_DOSYASI, encoding="utf-8") as f:
        return json.load(f)


def sonraki_zorluk(sorular):
    if not sorular:
        return DONGU[0]
    adlar = [ad for ad, _ in DONGU]
    return DONGU[(adlar.index(sorular[-1]["zorluk"]) + 1) % len(DONGU)]


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--sonraki-zorluk", action="store_true")
    p.add_argument("--konu")
    p.add_argument("--soru")
    p.add_argument("--cevap")
    p.add_argument("--yanlis", nargs="+")
    a = p.parse_args()
    sorular = oku()
    zorluk, puan = sonraki_zorluk(sorular)
    if a.sonraki_zorluk:
        print(zorluk, puan)
        raise SystemExit
    if not (a.konu and a.soru and a.cevap and a.yanlis):
        p.error("--konu, --soru, --cevap ve en az bir --yanlis gerekli")
    if any(s["soru"].strip().lower() == a.soru.strip().lower() for s in sorular):
        p.error("Bu soru zaten var")
    sorular.append({
        "id": datetime.date.today().isoformat(),
        "zorluk": zorluk,
        "puan": puan,
        "konu": a.konu.strip(),
        "soru": a.soru.strip(),
        "sifreli": sifrele({"cevap": a.cevap.strip(), "yanlislar": [y.strip() for y in a.yanlis[:3]]}),
    })
    with open(SORU_DOSYASI, "w", encoding="utf-8") as f:
        json.dump(sorular, f, ensure_ascii=False, indent=2)
    print(f"Eklendi: {zorluk} ({puan} puan) - {a.soru}")
