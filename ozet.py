import re
from sklearn.feature_extraction.text import TfidfVectorizer

def ozet_cikar(metin, cumle_sayisi=5):
    # 1) Metni cümlelere böl: . ! ? işaretlerinden sonra veya satır sonunda
    cumleler = re.split(r"(?<=[.!?])\s+|\n+", metin)
    cumleler = [c.strip() for c in cumleler if len(c.split()) > 3]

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