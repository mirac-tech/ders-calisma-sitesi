import os
import re
import time
import uuid

import pdfplumber
from flask import Flask, jsonify, redirect, render_template, request, session, url_for

from cevap import cevap_bul
from dokuman import dokuman_olustur
from gunun_bilgisi import gunun_bilgisi
from onem import cikmis_analizi, onem_derecesi
from ozet import ozet_cikar
from sorular import soru_uret
import veritabani as vt
from eposta import kod_gonder
from yardimcilar import aktif_kullanici
from vikipedi import konu_getir

def env_dosyasini_oku():
    """.env dosyasındaki AYAR=deger satırlarını ortam değişkeni yapar.
    Gmail uygulama şifresi gibi gizli bilgileri koda değil bu dosyaya yazıyoruz.
    .env dosyası .gitignore'da: GitHub'a GİTMEZ."""
    yol = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if os.path.exists(yol):
        with open(yol, encoding="utf-8") as f:
            for satir in f:
                if "=" in satir and not satir.strip().startswith("#"):
                    ad, deger = satir.split("=", 1)
                    os.environ.setdefault(ad.strip(), deger.strip())


env_dosyasini_oku()
app = Flask(__name__)
# session (oturum) için gizli anahtar. Yayında ortam değişkeninden okunur.
app.secret_key = os.environ.get("SECRET_KEY", "gelistirme-icin-gizli-anahtar")
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024   # en fazla 20 MB yükleme
# SameSite=Lax: başka bir site, kullanıcının adına bizim sitemize form gönderemesin (CSRF koruması)
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# 🛡️ Bekçi: kötüye kullananları (aşırı istek, kod spamı, saldırı taraması) otomatik engeller.
import bekci  # noqa: E402
bekci.kur(app)

# Günde bir kez (günün ilk ziyaretinde) yedek + haftalık içerik. Ücretsiz planda cron olmadığı için.
import gunluk_isler  # noqa: E402


@app.before_request
def gunluk_kontrol():
    gunluk_isler.gerekirse_calistir()

# Yüklenen PDF'lerin metnini burada saklarız (soru-cevap için lazım)
KLASOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "yuklemeler")
os.makedirs(KLASOR, exist_ok=True)


# ---------------- Giriş yapan kullanıcı ----------------
# aktif_kullanici, giris_gerekli, admin_gerekli artık yardimcilar.py dosyasında.

@app.context_processor
def sablonlara_ekle():
    """Buradan dönen sözlük BÜTÜN şablonlara (HTML'lere) otomatik gönderilir.
    Böylece her sayfada {{ kullanici }} kullanabiliriz (üst menü için)."""
    k = aktif_kullanici()
    return {"kullanici": k,
            # menüdeki ✉️ sayısı: okunmamış mesajlar + bekleyen arkadaşlık istekleri
            "okunmamis": vt.okunmamis_sayisi(k["id"]) + vt.bekleyen_istek_sayisi(k["id"]) if k else 0,
            "bekleyen_duello": vt.bekleyen_duello_sayisi(k["id"]) if k else 0}


def ana_sayfa_ekleri():
    """Ana sayfadaki ekstralar: istatistik, son konular, günün bilgisi, ilk 3."""
    k = aktif_kullanici()
    return {
        "istatistik": vt.istatistikler(k["id"]) if k else None,
        "son_konular": vt.son_konular(k["id"]) if k else [],
        "gunun_bilgisi": gunun_bilgisi(),
        "podyum": vt.skor_tablosu()[:3],
    }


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
    veri.update(ana_sayfa_ekleri())     # update: sözlüğe başka sözlüğün elemanlarını ekler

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
        # özetin 10 cümlesinden soru üret, puan takibi için veritabanına kaydet (id alsınlar)
        veri["sorular"] = vt.sorulari_kaydet(soru_uret(ozet_cikar(metin, 10), metin))

        if tur == "sinav":
            veri["cikmis"] = cikmis_analizi(metinler)
            veri["sinav_sayisi"] = len(metinler)
        else:
            veri["onem"] = onem_derecesi(metin)

    return render_template("index.html", **veri)


@app.route("/konu")
def konu_sayfasi():
    """Konu başlığından çalışma dokümanı.
    Adres şöyle olur: /konu?q=fotosentez  (q = kullanıcının yazdığı başlık)"""
    baslik = request.args.get("q", "").strip()
    if not baslik:
        return render_template("konu.html", dok=None, hata="", baslik="", sorular=[])

    try:
        makale = konu_getir(baslik)
    except Exception:
        # İnternet yoksa veya Vikipedi cevap vermezse buraya düşeriz
        return render_template("konu.html", dok=None, baslik=baslik, sorular=[],
                               hata="Vikipedi'ye ulaşılamadı. İnternet bağlantını kontrol edip tekrar dene.")

    if makale is None or not makale["bolumler"]:
        return render_template("konu.html", dok=None, baslik=baslik, sorular=[],
                               hata=f"'{baslik}' hakkında bir makale bulamadım. Başka bir yazılışla dene.")

    dok = dokuman_olustur(makale)
    vt.sorulari_kaydet(dok["sorular"])
    metni_kaydet(dok["metin"])       # "Soru sor" kutusu bu metinde arama yapsın diye
    k = aktif_kullanici()
    if k:
        vt.konu_kaydet(k["id"], dok["baslik"])   # "Son çalıştıkların" listesi için
    return render_template("konu.html", dok=dok, baslik=baslik, hata="", sorular=dok["sorular"])


@app.route("/sor", methods=["POST"])
def sor():
    """Soru-cevap: JavaScript buraya soruyu gönderir, biz en alakalı paragrafları döneriz."""
    soru = request.get_json().get("soru", "").strip()
    metin = kayitli_metin()
    if not metin:
        return jsonify({"hata": "Önce bir PDF yükle veya bir konu ara."})
    if not soru:
        return jsonify({"hata": "Bir soru yaz."})
    return jsonify({"cevaplar": cevap_bul(metin, soru)})


# ---------------- Puan kazanma ----------------

@app.route("/soru_basla", methods=["POST"])
def soru_basla():
    """Süreli modda soru ekrana gelince JavaScript buraya haber verir.
    Başlangıç zamanını SUNUCUDA (session'da) tutarız ki kimse süreyi kandıramasın."""
    soru_id = str(request.get_json().get("soru_id", ""))
    baslangiclar = session.get("baslangic", {})
    baslangiclar = dict(list(baslangiclar.items())[-20:])    # session şişmesin: son 20 soru
    baslangiclar[soru_id] = time.time()
    session["baslangic"] = baslangiclar
    return jsonify({"tamam": True, "sure": vt.SURELI_SANIYE})


@app.route("/cevapla", methods=["POST"])
def cevapla():
    """Quiz'de bir şık seçilince JavaScript buraya {soru_id, secilen} gönderir."""
    veri = request.get_json()
    soru_id = int(veri.get("soru_id", 0))
    k = aktif_kullanici()
    if k is None:
        # Giriş yoksa sadece doğru mu söyleriz, puan yazmayız
        sonuc = vt.cevap_kontrol(soru_id, veri.get("secilen", "")) or {"hata": "Soru bulunamadı."}
        sonuc["giris_yok"] = True
        return jsonify(sonuc)
    # Süreli moddaysa (soru_basla çağrıldıysa) geçen süreyi hesapla
    baslangiclar = session.get("baslangic", {})
    gecen = None
    if str(soru_id) in baslangiclar:
        gecen = time.time() - baslangiclar.pop(str(soru_id))
        session["baslangic"] = baslangiclar
    sonuc = vt.cevap_kaydet(k["id"], soru_id, veri.get("secilen", ""), gecen)
    if sonuc is None:
        return jsonify({"hata": "Soru bulunamadı."})
    sonuc["toplam"] = vt.istatistikler(k["id"])["puan"]
    return jsonify(sonuc)


# ---------------- Hesap: e-posta koduyla giriş ----------------
# Şifre yok. Adım 1: e-postanı yaz -> 6 haneli kod gelir.
#            Adım 2: kodu yaz (ilk kez geliyorsan bir de kullanıcı adı seç) -> giriş tamam.

EPOSTA_KALIBI = re.compile(r"^[^@\s]+@[^@\s]+\.[a-zA-Z]{2,}$")
KULLANICI_ADI_KALIBI = re.compile(r"^[A-Za-z0-9_çğıöşüÇĞİÖŞÜ.]{3,20}$")


@app.route("/giris", methods=["GET", "POST"])
def giris():
    if request.method == "GET":
        return render_template("hesap.html", adim=1, hata="", eposta="")

    eposta = request.form.get("eposta", "").strip().lower()
    adim = request.form.get("adim", "1")
    yeni_mi = vt.eposta_ile_bul(eposta) is None     # bu e-postayla kayıtlı kimse yoksa yeni üye

    # ----- Adım 1: kod gönder -----
    if adim == "1":
        if not EPOSTA_KALIBI.match(eposta):
            return render_template("hesap.html", adim=1, eposta=eposta, hata="Geçerli bir e-posta adresi yaz.")
        kod = vt.kod_olustur(eposta)
        bilgi = "Kod e-postana gönderildi. Gelen kutunu (ve spam klasörünü) kontrol et."
        if kod is None:
            bilgi = "Az önce kod gönderdik, 1 dakika bekleyip tekrar deneyebilirsin."
        else:
            try:
                if not kod_gonder(eposta, kod):      # False döndüyse kod terminale yazıldı
                    bilgi = "E-posta ayarlı değil: kod, python app.py'yi çalıştırdığın terminale yazıldı."
                    if app.debug:
                        # Sadece kendi bilgisayarında (debug modunda) kodu sayfada da göster.
                        # Yayındaki sitede debug kapalı olduğu için bu satır orada çalışmaz.
                        bilgi = f"Geliştirme modu: E-posta ayarlı olmadığı için kodun burada: {kod}"
            except Exception:
                return render_template("hesap.html", adim=1, eposta=eposta,
                                       hata="E-posta gönderilemedi. Biraz sonra tekrar dene.")
        return render_template("hesap.html", adim=2, eposta=eposta, yeni_mi=yeni_mi, bilgi=bilgi, hata="")

    # ----- Adım 2: kodu kontrol et -----
    kullanici_adi = request.form.get("kullanici_adi", "").strip()
    if yeni_mi:
        hata = ""
        if not KULLANICI_ADI_KALIBI.match(kullanici_adi):
            hata = "Kullanıcı adı 3-20 karakter olmalı (harf, rakam, _ ve . olabilir)."
        elif vt.kullanici_adi_var_mi(kullanici_adi):
            hata = "Bu kullanıcı adı alınmış, başka bir tane seç."
        if hata:
            return render_template("hesap.html", adim=2, eposta=eposta, yeni_mi=True, bilgi="",
                                   hata=hata, kullanici_adi=kullanici_adi)
    sonuc = vt.kod_dogrula(eposta, request.form.get("kod", ""))
    if sonuc is not True:               # True değilse hata mesajıdır
        return render_template("hesap.html", adim=2, eposta=eposta, yeni_mi=yeni_mi, bilgi="",
                               hata=sonuc, kullanici_adi=kullanici_adi)

    if yeni_mi:
        kullanici_id = vt.kullanici_olustur(eposta, kullanici_adi)
        if isinstance(kullanici_id, str):     # str döndüyse hata mesajıdır
            return render_template("hesap.html", adim=1, eposta=eposta, hata=kullanici_id)
    else:
        mevcut = vt.eposta_ile_bul(eposta)
        if mevcut["yasakli"]:
            return render_template("hesap.html", adim=1, eposta="",
                                   hata="Bu hesap site kurallarına uymadığı için yasaklandı.")
        kullanici_id = mevcut["id"]

    session["kullanici_id"] = kullanici_id
    return redirect(url_for("ana_sayfa"))


@app.route("/cikis")
def cikis():
    session.pop("kullanici_id", None)
    return redirect(url_for("ana_sayfa"))


# Profil, skor tablosu, yarışma soruları ve admin sayfaları yarisma.py dosyasında.
# Blueprint: sayfaları ayrı dosyalara bölmenin Flask yolu (Java'da ayrı Controller sınıfları gibi).
from yarisma import yarisma_bp  # noqa: E402  (app oluştuktan sonra import ediyoruz)
from topluluk import topluluk_bp  # noqa: E402
app.register_blueprint(yarisma_bp)
app.register_blueprint(topluluk_bp)


if __name__ == "__main__":
    app.run(debug=True)
