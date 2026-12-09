"""Önemli konu analizi.

- Sadece ders notu varsa: her kavramın notta kaç kez geçtiğine bakıp
  bir 'önem derecesi' veririz. (Tek bir nottan çıkma olasılığı hesaplanamaz.)
- Çıkmış sınav soruları yüklendiyse: her kavramın KAÇ SINAVDA ve toplam
  kaç kez geçtiğini sayarız. Çok sınavda çıkan konu = sık sorulan konu.
"""
from collections import Counter

from metin_araclari import kelimeleri_bul, kok, onemli_mi
from sorular import en_sik_halleri


def onem_derecesi(metin, kac_tane=12):
    sayilar = Counter(kok(k) for k in kelimeleri_bul(metin) if onemli_mi(k))
    halleri = en_sik_halleri(metin)
    en_cok = sayilar.most_common(kac_tane)
    if not en_cok:
        return []
    en_buyuk = en_cok[0][1]
    return [
        {"kavram": halleri[k], "sayi": n, "yuzde": round(n / en_buyuk * 100)}
        for k, n in en_cok
    ]


def cikmis_analizi(sinav_metinleri, kac_tane=12):
    """sinav_metinleri: her çıkmış sınavın metni (liste)."""
    toplam = Counter()        # kavram toplam kaç kez geçti
    sinav_sayisi = Counter()  # kavram kaç farklı sınavda geçti
    for metin in sinav_metinleri:
        kokler = [kok(k) for k in kelimeleri_bul(metin) if onemli_mi(k)]
        toplam.update(kokler)
        sinav_sayisi.update(set(kokler))   # set: bir sınavda birden çok geçse de 1 sayılır

    halleri = en_sik_halleri("\n".join(sinav_metinleri))
    # Önce kaç sınavda çıktığına, eşitse toplam sayıya göre sırala
    sirali = sorted(toplam, key=lambda k: (sinav_sayisi[k], toplam[k]), reverse=True)
    n = len(sinav_metinleri)
    return [
        {
            "kavram": halleri[k],
            "sinav": sinav_sayisi[k],
            "sayi": toplam[k],
            "yuzde": round(sinav_sayisi[k] / n * 100),
        }
        for k in sirali[:kac_tane]
    ]
