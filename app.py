import os
import time
import uuid

import pdfplumber
from flask import Flask, jsonify, render_template, request, session

from cevap import cevap_bul
from onem import cikmis_analizi, onem_derecesi
from ozet import ozet_cikar
from sorular import soru_uret

app = Flask(__name__)
# session (oturum) için gizli anahtar. Yayında ortam değişkeninden okunur.
app.secret_key = os.environ.get("SECRET_KEY", "gelistirme-icin-gizli-anahtar")
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024   # en fazla 20 MB yükleme

# Yüklenen PDF'lerin metnini burada saklarız (soru-cevap için lazım)
KLASOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "yuklemeler")
os.makedirs(KLASOR, exist_ok=True)


def pdf_metni(dosya):
    """Bir PDF dosyasındaki bütün sayfaların metnini birleştirir."""
    metin = ""
    with pdfplumber.open(dosya) as pdf:
        for sayfa in pdf.pages:
            sayfa_metni = sayfa.extract_text()
            if sayfa_metni:
                metin += sayfa_metni + "\n"
    return metin


def metni_kaydet(metin):
    """Metni dosyaya yazar, dosyanın kimliğini kullanıcının oturumuna koyar.
    1 günden eski dosyaları da siler (klasör şişmesin)."""
    for ad in os.listdir(KLASOR):
        yol = os.path.join(KLASOR, ad)
        if time.time() - os.path.getmtime(yol) > 24 * 60 * 60:
            os.remove(yol)
    dosya_id = uuid.uuid4().hex
    with open(os.path.join(KLASOR, dosya_id + ".txt"), "w", encoding="utf-8") as f:
        f.write(metin)
    session["dosya_id"] = dosya_id


def kayitli_metin():
    """Oturumdaki kimliğe göre kayıtlı metni okur. Yoksa boş döner."""
    dosya_id = session.get("dosya_id", "")
    yol = os.path.join(KLASOR, dosya_id + ".txt")
    if not dosya_id.isalnum() or not os.path.exists(yol):
        return ""
    with open(yol, encoding="utf-8") as f:
        return f.read()


@app.route("/", methods=["GET", "POST"])
def ana_sayfa():
    veri = {"metin": "", "ozet": "", "sorular": [], "onem": [], "cikmis": [],
            "sinav_sayisi": 0, "hata": ""}

    if request.method == "POST":
        dosyalar = [d for d in request.files.getlist("pdf_dosyasi") if d.filename]
        tur = request.form.get("tur", "not")     # "not" = ders notu, "sinav" = çıkmış sorular

        if not dosyalar:
            veri["hata"] = "Lütfen en az bir PDF dosyası seç."
            return render_template("index.html", **veri)

        try:
            metinler = [pdf_metni(d) for d in dosyalar]
        except Exception:
            veri["hata"] = "PDF okunamadı. Dosyanın bozuk olmadığından emin ol."
            return render_template("index.html", **veri)

        metin = "\n".join(metinler)
        if not metin.strip():
            veri["hata"] = "PDF'te metin bulunamadı (taranmış/resim PDF olabilir)."
            return render_template("index.html", **veri)

        metni_kaydet(metin)
        veri["metin"] = metin
        veri["ozet"] = "\n\n".join(ozet_cikar(metin))
        veri["sorular"] = soru_uret(ozet_cikar(metin, 10), metin)   # özetin 10 cümlesinden soru üret

        if tur == "sinav":
            veri["cikmis"] = cikmis_analizi(metinler)
            veri["sinav_sayisi"] = len(metinler)
        else:
            veri["onem"] = onem_derecesi(metin)

    return render_template("index.html", **veri)


@app.route("/sor", methods=["POST"])
def sor():
    """Soru-cevap: JavaScript buraya soruyu gönderir, biz en alakalı paragrafları döneriz."""
    soru = request.get_json().get("soru", "").strip()
    metin = kayitli_metin()
    if not metin:
        return jsonify({"hata": "Önce bir PDF yükle."})
    if not soru:
        return jsonify({"hata": "Bir soru yaz."})
    return jsonify({"cevaplar": cevap_bul(metin, soru)})


if __name__ == "__main__":
    app.run(debug=True)
