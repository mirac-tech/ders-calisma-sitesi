from flask import Flask, render_template, request
import pdfplumber
from ozet import ozet_cikar          # YENİ: ozet.py'deki fonksiyonu al
from sorular import soru_uret
app = Flask(__name__)

@app.route("/", methods=["GET", "POST"])
def ana_sayfa():
    metin = ""
    ozet = ""                         # YENİ: özet de başta boş
    sorular = []
    if request.method == "POST":
        dosya = request.files["pdf_dosyasi"]

        with pdfplumber.open(dosya) as pdf:
            for sayfa in pdf.pages:
                sayfa_metni = sayfa.extract_text()
                if sayfa_metni:
                    metin += sayfa_metni + "\n"

        if metin:                                      # YENİ: metin varsa
            ozet = "\n\n".join(ozet_cikar(metin))      # YENİ: özeti çıkar
            sorular = soru_uret(ozet_cikar(metin, 10), metin)   # özetin 10 cümlesinden soru üret
    return render_template("index.html", metin=metin, ozet=ozet,sorular=sorular)   # YENİ: ozet'i de gönder

if __name__ == "__main__":
    app.run(debug=True)