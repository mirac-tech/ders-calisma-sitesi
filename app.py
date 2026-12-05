from flask import Flask   # Flask kütüphanesinden Flask sınıfını al

app = Flask(__name__)     # uygulama nesnesini oluştur (Java'daki new gibi)

@app.route("/")           # ana sayfa adresine gelinince alttaki fonksiyon çalışır
def ana_sayfa():          # def = fonksiyon tanımlar, süslü parantez yerine girinti var
    return "Merhaba, Ders Çalışma Sitesi!"

if __name__ == "__main__":   # dosya doğrudan çalıştırılırsa (Java'daki main gibi)
    app.run(debug=True)      # sunucuyu başlat, debug=True kod değişince kendini yeniler
    python app.py
    