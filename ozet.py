from metin_araclari import cumlelere_bol
from sklearn.feature_extraction.text import TfidfVectorizer

def ozet_cikar(metin, cumle_sayisi=5):
    # 1) Metni cümlelere böl: . ! ? işaretlerinden sonra veya satır sonunda
    #    (bu iş artık metin_araclari.py'deki cumlelere_bol fonksiyonunda;
    #    soru üretme ve soru-cevap da aynı fonksiyonu kullanıyor)
    cumleler = cumlelere_bol(metin)

    if len(cumleler) <= cumle_sayisi:
        return cumleler

    # 2) Her cümle için kelime puanlarını hesapla
    vektorlestirici = TfidfVectorizer()
    tablo = vektorlestirici.fit_transform(cumleler)

    # 3) Her cümlenin puanı = kelime puanlarının toplamı
    puanlar = tablo.sum(axis=1).A1

    # 4) En yüksek puanlı cümleleri al, metindeki sırasına diz
    en_iyiler = sorted(range(len(cumleler)), key=lambda i: puanlar[i], reverse=True)[:cumle_sayisi]
    en_iyiler.sort()

    return [cumleler[i] for i in en_iyiler]