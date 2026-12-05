from flask import Flask, render_template, request   # render_template: HTML gösterir, request: gelen formu okur
import pdfplumber                                    # PDF okuma kütüphanesi

app = Flask(__name__)

@app.route("/", methods=["GET", "POST"])   # sayfa hem açılabilir (GET) hem form alabilir (POST)
def ana_sayfa():
    metin = ""                              # başta boş

    if request.method == "POST":            # kullanıcı Yükle'ye bastıysa
        dosya = request.files["pdf_dosyasi"]   # HTML'deki name="pdf_dosyasi" ile aynı isim

        with pdfplumber.open(dosya) as pdf:     # with: iş bitince dosyayı otomatik kapatır (Java'daki try-with-resources)
            for sayfa in pdf.pages:             # her sayfa için (Java'daki for-each)
                sayfa_metni = sayfa.extract_text()
                if sayfa_metni:                 # sayfa boş değilse
                    metin += sayfa_metni + "\n"

    return render_template("index.html", metin=metin)   # metni HTML'e gönder

if __name__ == "__main__":
    app.run(debug=True)