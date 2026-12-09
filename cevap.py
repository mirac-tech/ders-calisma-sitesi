"""Soru-cevap: kullanıcının sorusuna en çok benzeyen paragrafı bulur.

Nasıl çalışır?
1) Metni paragraflara böleriz.
2) TF-IDF ile her paragrafı ve soruyu birer 'sayı listesine' (vektöre) çeviririz.
3) Soru vektörüne en çok benzeyen paragraf vektörünü buluruz (kosinüs benzerliği).
   Benzerlik 0 ile 1 arasındadır: 1 = çok benzer, 0 = hiç ortak kelime yok.
"""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from metin_araclari import kokleri_bul, paragraflara_bol


def cevap_bul(metin, soru, kac_tane=3):
    paragraflar = paragraflara_bol(metin)
    if not paragraflar:
        return []

    # analyzer=kokleri_bul: kelimeleri kendi fonksiyonumuzla ayırıyoruz.
    # Böylece 'mitokondrinin' ile 'mitokondri' aynı kök ('mitok') sayılır.
    tfidf = TfidfVectorizer(analyzer=kokleri_bul)
    try:
        tablo = tfidf.fit_transform(paragraflar)
    except ValueError:          # metinde hiç anlamlı kelime yoksa
        return []

    soru_vektoru = tfidf.transform([soru])
    benzerlikler = cosine_similarity(soru_vektoru, tablo)[0]

    # En benzer paragrafların sıra numaraları (büyükten küçüğe)
    en_iyiler = benzerlikler.argsort()[::-1][:kac_tane]
    return [
        {"paragraf": paragraflar[i], "puan": round(float(benzerlikler[i]) * 100)}
        for i in en_iyiler
        if benzerlikler[i] > 0
    ]
