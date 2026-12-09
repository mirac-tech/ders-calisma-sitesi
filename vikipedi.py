"""Vikipedi'den konu metni çeker (ücretsiz, anahtar gerektirmez).

Vikipedi'nin herkese açık bir API'si var: bir adrese istek atıyoruz,
o da bize JSON (Python'daki sözlük gibi bir veri) döndürüyor.
Java'daki HttpClient ile aynı iş; biz Python'ın hazır gelen
urllib modülünü kullanıyoruz, yani ekstra kütüphane kurmaya gerek yok.
"""
import json
import re
import urllib.parse
import urllib.request

# Vikipedi, kendisine istek atan programın kendini tanıtmasını ister.
TARAYICI_ADI = "OzetLab/1.0 (ders calisma sitesi, egitim projesi)"

# Çalışma dokümanına koymayacağımız bölümler (kaynak listesi vb.)
ATLANACAK_BOLUMLER = {
    "kaynakça", "kaynaklar", "dış bağlantılar", "ayrıca bakınız", "notlar",
    "dipnotlar", "ek okumalar", "konuyla ilgili yayınlar", "galeri",
    "references", "external links", "see also", "notes", "further reading",
    "bibliography", "sources", "citations", "gallery", "footnotes",
}


def api_istegi(dil, parametreler):
    """Vikipedi API'sine istek atar, cevabı sözlük olarak döndürür.
    dil: 'tr' veya 'en'  ->  tr.wikipedia.org / en.wikipedia.org"""
    parametreler = dict(parametreler, format="json", formatversion=2)
    adres = f"https://{dil}.wikipedia.org/w/api.php?" + urllib.parse.urlencode(parametreler)
    istek = urllib.request.Request(adres, headers={"User-Agent": TARAYICI_ADI})
    with urllib.request.urlopen(istek, timeout=15) as cevap:
        return json.loads(cevap.read().decode("utf-8"))


def ara(dil, baslik, kac_tane=6):
    """Konu başlığına en uygun makale adlarını bulur.
    Örn: 'fotosentez' -> ['Fotosentez', 'Kemosentez', ...]"""
    veri = api_istegi(dil, {"action": "query", "list": "search",
                            "srsearch": baslik, "srlimit": kac_tane})
    return [sonuc["title"] for sonuc in veri["query"]["search"]]


def makale_getir(dil, ad):
    """Bir makalenin tam metnini (düz yazı olarak) getirir.
    Anlam ayrımı sayfasıysa (ör. 'Hücre (anlam ayrımı)') None döner."""
    veri = api_istegi(dil, {
        "action": "query", "prop": "extracts|info|pageprops",
        "explaintext": 1, "inprop": "url", "ppprop": "disambiguation",
        "redirects": 1, "titles": ad,
    })
    sayfa = veri["query"]["pages"][0]
    if sayfa.get("missing") or "disambiguation" in sayfa.get("pageprops", {}):
        return None
    return {"baslik": sayfa["title"], "metin": sayfa.get("extract", ""),
            "adres": sayfa.get("fullurl", ""), "dil": dil}


def formulleri_temizle(metin):
    """Matematik formülleri düz yazıda '{\\displaystyle x^{2}}' gibi çirkin görünür.
    Bunları siliyoruz. Formülün içinde iç içe { } olabildiği için
    parantezleri sayarak kapanış parantezini buluyoruz."""
    sonuc = ""
    i = 0
    while True:
        bas = metin.find("{\\displaystyle", i)
        if bas == -1:
            return sonuc + metin[i:]
        sonuc += metin[i:bas]
        derinlik = 0
        j = bas
        while j < len(metin):
            if metin[j] == "{":
                derinlik += 1
            elif metin[j] == "}":
                derinlik -= 1
                if derinlik == 0:
                    break
            j += 1
        i = j + 1


def bolumlere_ayir(metin):
    """Düz metindeki '== Tarihçe ==' gibi başlıklara göre metni bölümlere ayırır.
    Dönen liste: [{"baslik": "Giriş", "seviye": 2, "metin": "..."}, ...]"""
    bolumler = [{"baslik": "Giriş", "seviye": 2, "metin": ""}]
    for satir in metin.split("\n"):
        eslesme = re.match(r"^(={2,6})\s*(.*?)\s*\1\s*$", satir)
        if eslesme:
            # Yeni başlık: '==' sayısı başlığın seviyesini gösterir
            bolumler.append({"baslik": eslesme.group(2),
                             "seviye": len(eslesme.group(1)), "metin": ""})
        else:
            bolumler[-1]["metin"] += satir + "\n"

    # Kaynakça gibi bölümleri ve içi boş bölümleri at.
    temiz = []
    atla_seviye = None
    for b in bolumler:
        # 'Kaynakça' atlanıyorsa onun alt başlıkları da atlanmalı
        if atla_seviye is not None and b["seviye"] > atla_seviye:
            continue
        atla_seviye = None
        if b["baslik"].lower() in ATLANACAK_BOLUMLER:
            atla_seviye = b["seviye"]
            continue
        b["metin"] = b["metin"].strip()
        if len(b["metin"].split()) >= 15:      # 15 kelimeden kısa bölümler işe yaramaz
            temiz.append(b)
    return temiz


def konu_getir(baslik):
    """Asıl fonksiyon: Önce Türkçe Vikipedi'ye bakar, makale yoksa veya çok kısaysa
    İngilizce Vikipedi'ye geçer. Bulamazsa None döner.

    Dönen sözlük: baslik, metin, adres, dil, bolumler, ilgili (ilgili makale adları)
    """
    yedek = None
    for dil in ("tr", "en"):
        adlar = ara(dil, baslik)
        for ad in adlar[:3]:               # ilk 3 sonucu dene (anlam ayrımı çıkabilir)
            makale = makale_getir(dil, ad)
            if makale is None:
                continue
            makale["metin"] = formulleri_temizle(makale["metin"])
            makale["bolumler"] = bolumlere_ayir(makale["metin"])
            makale["ilgili"] = [a for a in adlar if a != makale["baslik"]][:5]
            # 600 kelimeden uzunsa sağlam bir doküman çıkar, hemen döndür
            if len(makale["metin"].split()) >= 600:
                return makale
            # Kısaysa elde tut; İngilizcesi de kısa çıkarsa bunu kullanırız
            if yedek is None:
                yedek = makale
            break
    return yedek
