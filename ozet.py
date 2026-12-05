import re                                                    # metni bölmek için (regex)
from sklearn.feature_extraction.text import TfidfVectorizer  # TF-IDF hesaplayıcı

def ozet_cikar(metin, cumle_sayisi=5):
    # 1) Metni cümlelere böl: . ! ? işaretlerinden sonra
    cumleler = re.split(r"(?<=[.!?])\s+", metin)
    cumleler = [c.strip() for c in cumleler if len(c.split()) > 3]   # çok kısa olanları at

    if len(cumleler) <= cumle_sayisi:      # metin zaten kısaysa olduğu gibi döndür
        return cumleler

    # 2) Her cümle için kelime puanlarını hesapla (satır = cümle, sütun = kelime)
    vektorlestirici = TfidfVectorizer()
    tablo = vektorlestirici.fit_transform(cumleler)

    # 3) Her cümlenin puanı = kelime puanlarının toplamı
    puanlar = tablo.sum(axis=1).A1

    # 4) En yüksek puanlı cümlelerin sıra numaralarını al, metindeki sırasına diz
    en_iyiler = sorted(range(len(cumleler)), key=lambda i: puanlar[i], reverse=True)[:cumle_sayisi]
    en_iyiler.sort()

    return [cumleler[i] for i in en_iyiler]