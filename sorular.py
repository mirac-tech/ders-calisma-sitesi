from sklearn.feature_extraction.text import TfidfVectorizer
def bosluk_yap(cumle,kelime):
    soru=cumle.replace(kelime,"______",1)
    return soru

def soru_uret(cumleler):
    tfidf = TfidfVectorizer()
    tablo = tfidf.fit_transform(cumleler)
    kelime_listesi = tfidf.get_feature_names_out()
    sorular = []
    for i in range(len(cumleler)):
        puanlar = dict(zip(kelime_listesi, tablo[i].toarray()[0]))
        en_onemli = ""
        en_yuksek = 0
        for kelime, puan in puanlar.items():
            if puan > en_yuksek:
                en_onemli = kelime
                en_yuksek = puan
        soru = bosluk_yap(cumleler[i].lower(), en_onemli)
        sorular.append((soru, en_onemli))
    return sorular
if __name__ == "__main__":
    cumleler = [
        "Mitokondri hücrenin enerji santralidir.",
        "Ribozom hücrenin protein fabrikasıdır.",
        "Çekirdek hücrenin yönetim merkezidir.",
    ]
    for soru, cevap in soru_uret(cumleler):
        print("Soru:", soru)
        print("Cevap:", cevap)
        print()