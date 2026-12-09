"""Vikipedi'den gelen makaleyi düzenli bir ÇALIŞMA DOKÜMANINA çevirir.

Yeni bir "akıllı" kod yazmıyoruz: projede zaten olan özet (ozet.py),
önem derecesi (onem.py) ve soru üretme (sorular.py) fonksiyonlarını
makalenin her bölümüne uyguluyoruz. Doküman şu parçalardan oluşur:

  1. Bir bakışta      -> bütün makalenin 5 cümlelik özeti
  2. Anahtar kavramlar -> en önemli kavramlar + her birinin tanım cümlesi
  3. Konu anlatımı    -> her bölümün kilit noktaları (madde madde) + tam metni
  4. Önemli tarihler  -> içinde yıl geçen cümleler, kronolojik sırada
  5. Quiz/flashcard   -> boşluk doldurma soruları
"""
import re

from metin_araclari import cumlelere_bol, kelimeleri_bul
from onem import onem_derecesi
from ozet import ozet_cikar
from sorular import soru_uret

# Tanım cümlesi gibi duran cümlelerin sonu: "... bir organeldir." / "... denir."
TANIM_KALIBI = re.compile(
    r"([dt][ıiuü]r[.!]?$"                                    # Türkçe: "...organeldir."
    r"|\b(denir|denilir|adı verilir|olarak bilinir|olarak tanımlanır)\b"
    r"|\b(is an?|is the|are the|refers to)\b)",              # İngilizce makaleler için
    re.IGNORECASE)

# Yıl bulmak için: 1000-2099 arası 4 haneli sayılar (ör. 1923, 2019)
YIL_KALIBI = re.compile(r"\b(1[0-9]{3}|20[0-9]{2})\b")


def tanim_bul(kavram, cumleler, kullanilanlar=()):
    """Bir kavram için en iyi 'tanım cümlesini' seçer. Her aday cümleye puan veririz:
      +2 puan: kavram cümlenin ilk 3 kelimesinde geçiyorsa (cümle o kavramı anlatıyor demektir)
      +1 puan: cümle tanım kalıbına uyuyorsa ("...dir.", "... denir.")
      -3 puan: bu cümle başka bir kavramın tanımı olarak zaten kullanıldıysa
               (her kavramın altında aynı cümle tekrar tekrar çıkmasın)
    En yüksek puanlıyı seçeriz; eşitlikte metinde önce geleni.

    Not: Burada kok() (ilk 5 harf) yetmez: 'klorofil' ile 'kloroplast' ikisi de 'kloro'.
    O yüzden kavramın son 2 harfini atıp (ek olabilir) daha uzun bir başlangıç arıyoruz:
    'klorofil' -> 'klorof'. Böylece 'klorofilin' eşleşir, 'kloroplast' eşleşmez."""
    bas = kavram[:max(5, len(kavram) - 2)]
    en_iyi, en_iyi_puan = "", -99
    for c in cumleler:
        kelimeler = kelimeleri_bul(c)
        gectigi = [i for i, k in enumerate(kelimeler) if k.startswith(bas)]
        if not gectigi or len(c) > 350:
            continue
        puan = 0
        if gectigi[0] < 3:                  # ilk 3 kelimeden birinde geçiyor
            puan += 2
        if TANIM_KALIBI.search(c):
            puan += 1
        if c in kullanilanlar:
            puan -= 3
        if puan > en_iyi_puan:
            en_iyi, en_iyi_puan = c, puan
    return en_iyi


def tarihleri_bul(cumleler, kac_tane=10):
    """İçinde yıl geçen cümleleri bulup yıla göre sıralar (zaman çizelgesi)."""
    tarihli = []
    gorulen = set()
    for c in cumleler:
        eslesme = YIL_KALIBI.search(c)
        if eslesme and c not in gorulen and len(c) < 300:
            gorulen.add(c)
            tarihli.append({"yil": int(eslesme.group()), "cumle": c})
    tarihli.sort(key=lambda t: t["yil"])
    if len(tarihli) <= kac_tane:
        return tarihli
    # Çok fazlaysa baştan sona eşit aralıklarla seç (hepsi aynı yüzyıldan olmasın)
    adim = len(tarihli) / kac_tane
    return [tarihli[int(i * adim)] for i in range(kac_tane)]


def dokuman_olustur(makale):
    """makale: vikipedi.konu_getir() fonksiyonunun döndürdüğü sözlük."""
    bolumler = makale["bolumler"]
    # Doküman için kullanacağımız metin: atılan bölümler hariç
    metin = "\n".join(b["metin"] for b in bolumler)
    cumleler = cumlelere_bol(metin)

    # 1) Bir bakışta
    bir_bakista = ozet_cikar(metin, 5)

    # 2) Anahtar kavramlar (önem derecesi + tanım)
    kavramlar = []
    kullanilanlar = set()          # set: Java'daki HashSet gibi, tekrar eden eleman tutmaz
    for k in onem_derecesi(metin, 12):
        k["tanim"] = tanim_bul(k["kavram"], cumleler, kullanilanlar)
        kullanilanlar.add(k["tanim"])
        kavramlar.append(k)

    # 3) Konu anlatımı: her bölümün 2-4 kilit cümlesi
    anlatim = []
    for b in bolumler[:20]:                   # çok uzun makalelerde ilk 20 bölüm
        bolum_cumleleri = cumlelere_bol(b["metin"])
        kac = 2 if len(bolum_cumleleri) < 6 else 3 if len(bolum_cumleleri) < 15 else 4
        anlatim.append({
            "baslik": b["baslik"],
            "alt_baslik": b["seviye"] > 2,    # '=== x ===' alt başlıktır
            "kilit": ozet_cikar(b["metin"], kac),
            "metin": b["metin"],
        })

    # 4) Önemli tarihler (en az 3 tane varsa göster)
    tarihler = tarihleri_bul(cumleler)
    if len(tarihler) < 3:
        tarihler = []

    # 5) Sorular: özetin 12 cümlesinden boşluk doldurma
    sorular = soru_uret(ozet_cikar(metin, 12), metin)

    kelime_sayisi = len(metin.split())
    return {
        "baslik": makale["baslik"],
        "adres": makale["adres"],
        "dil": makale["dil"],
        "ilgili": makale["ilgili"],
        "okuma_dk": max(1, round(kelime_sayisi / 200)),   # dakikada ~200 kelime
        "kelime_sayisi": kelime_sayisi,
        "bir_bakista": bir_bakista,
        "kavramlar": kavramlar,
        "anlatim": anlatim,
        "tarihler": tarihler,
        "sorular": sorular,
        "metin": metin,
    }
