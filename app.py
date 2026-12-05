from flask import Flask, render_template, request
import pdfplumber
from ozet import ozet_cikar          # YENİ: ozet.py'deki fonksiyonu al

app = Flask(__name__)

@app.route("/", methods=["GET", "POST"])
def ana_sayfa():
    metin = ""
    ozet = ""                         # YENİ: özet de başta boş

    if request.method == "POST":
        dosya = request.files["pdf_dosyasi"]

        with pdfplumber.open(dosya) as pdf:
            for sayfa in pdf.pages:
                sayfa_metni = sayfa.extract_text()
                if sayfa_metni:
                    metin += sayfa_metni + "\n"

        if metin:                                      # YENİ: metin varsa
            ozet = "\n\n".join(ozet_cikar(metin))      # YENİ: özeti çıkar

    return render_template("index.html", metin=metin, ozet=ozet)   # YENİ: ozet'i de gönder

if __name__ == "__main__":
    app.run(debug=True)