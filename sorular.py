"""Boşluk doldurma soruları üretir.

Fikir: Bir cümlede, BÜTÜN METİNDE en çok geçen kavramı boşluk yap.
Çünkü metinde sık geçen kavram büyük ihtimalle dersin önemli bir konusudur.
"""
import random
import re
from collections import Counter

from metin_araclari import kucult, kelimeleri_bul, kok, onemli_mi


def kok_sayilari(metin):
    """Her kökün metinde kaç kez geçtiğini sayar. Örn: {'hücre': 12, 'mitok': 5}"""
    return Counter(kok(k) for k in kelimeleri_bul(metin) if onemli_mi(k))


def en_sik_halleri(metin):
    """Her kök için metinde en çok kullanılan yazılışını bulur.
    Örn: 'hücre' kökü için 'hücrenin' 3 kez, 'hücre' 7 kez geçtiyse -> 'hücre'"""
    halleri = {}
    for kelime in kelimeleri_bul(metin):
        if onemli_mi(kelime):
            halleri.setdefault(kok(kelime), Counter())[kelime] += 1
    return {k: sayac.most_common(1)[0][0] for k, sayac in halleri.items()}


def bosluk_yap(cumle, kelime_baslangic, kelime_bitis):
    """Cümlede verilen konumdaki kelimeyi ______ ile değiştirir.
    Konum kullandığımız için sadece O kelime değişir; başka kelimenin
    içinde geçen harfler (ör. 'su' -> 'susuz') bozulmaz."""
    return cumle[:kelime_baslangic] + "______" + cumle[kelime_bitis:]


def soru_puani(gecme_sayisi, en_cok):
    """Sorunun puanı: Cevap metinde ÇOK geçen bir kavramsa kolaydır (10 puan),
    az geçen bir kavramsa zordur (30 puan). Arası 20 puan."""
    oran = gecme_sayisi / en_cok
    if oran >= 0.5:
        return 10
    if oran >= 0.2:
        return 20
    return 30


def soru_uret(cumleler, tum_metin, secenek_sayisi=4):
    """Her cümleden bir boşluk doldurma sorusu üretir.

    Dönen liste şu şekilde sözlüklerden oluşur:
    {"soru": "...______...", "cevap": "mitokondri", "secenekler": [4 şık], "puan": 20}
    """
    sayilar = kok_sayilari(tum_metin)
    halleri = en_sik_halleri(tum_metin)
    en_cok = max(sayilar.values(), default=1)   # en sık kavram kaç kez geçiyor
    kullanilan = Counter()      # aynı kavram sürekli cevap olmasın diye
    sorular = []

    for cumle in cumleler:
        en_iyi = None
        en_iyi_puan = 0
        # Cümledeki her kelimeyi ve cümle içindeki yerini dolaş
        for eslesme in re.finditer(r"[^\W\d_]+", cumle):
            kelime = kucult(eslesme.group())
            if not onemli_mi(kelime):
                continue
            k = kok(kelime)
            # Puan = metinde kaç kez geçtiği. Daha önce cevap olduysa puanı
            # epey düşer (her seferinde 'hücre' sorulmasın).
            # Uzun kelimeye küçük bir bonus (genelde daha çok bilgi taşır).
            puan = sayilar[k] / (1 + kullanilan[k]) ** 2 + len(kelime) / 100
            if puan > en_iyi_puan:
                en_iyi, en_iyi_puan = eslesme, puan

        if en_iyi is None:
            continue

        cevap = en_iyi.group()
        cevap_koku = kok(kucult(cevap))
        kullanilan[cevap_koku] += 1

        # Yanlış şıklar: metinde sık geçen BAŞKA kavramlar
        adaylar = [halleri[k] for k, _ in sayilar.most_common(30) if k != cevap_koku]
        yanlislar = random.sample(adaylar, min(secenek_sayisi - 1, len(adaylar)))
        secenekler = yanlislar + [kucult(cevap)]
        random.shuffle(secenekler)

        sorular.append({
            "soru": bosluk_yap(cumle, en_iyi.start(), en_iyi.end()),
            "cevap": kucult(cevap),
            "secenekler": secenekler,
            "puan": soru_puani(sayilar[cevap_koku], en_cok),
        })
    return sorular


if __name__ == "__main__":
    metin = (
        "Mitokondri hücrenin enerji santralidir. Ribozom hücrenin protein fabrikasıdır. "
        "Çekirdek hücrenin yönetim merkezidir. Mitokondri enerji üretir. "
        "Ribozom protein sentezler."
    )
    from metin_araclari import cumlelere_bol
    for s in soru_uret(cumlelere_bol(metin), metin):
        print("Soru:", s["soru"])
        print("Cevap:", s["cevap"], "| Şıklar:", s["secenekler"])
        print()
