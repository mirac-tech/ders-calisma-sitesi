"""Topluluk sayfaları: forum (tartışmalar), özel mesajlar (DM), şikayet ve düello.

Güvenlik notları:
- Kullanıcıların yazdığı metinleri şablonda {{ metin }} diye gösteriyoruz. Jinja bunu
  otomatik "escape" eder: biri <script> yazsa bile çalışmaz, düz yazı olarak görünür.
- cok_hizli_mi(): aynı kişi art arda çok hızlı mesaj atamasın (spam koruması).
- Yasaklı kullanıcı giriş yapamaz, mesajları da listelerde görünmez.
"""
import random

import time

from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, session, url_for

import veritabani as vt
from yardimcilar import admin_gerekli, aktif_kullanici, cok_hizli_mi, giris_gerekli

topluluk_bp = Blueprint("topluluk", __name__)

EN_UZUN_MESAJ = 2000


def metni_al(alan, en_uzun=EN_UZUN_MESAJ):
    """Formdan metni alır, baştaki/sondaki boşlukları siler, çok uzunsa keser."""
    return request.form.get(alan, "").strip()[:en_uzun]


# ---------------- Forum ----------------

@topluluk_bp.route("/forum")
def forum():
    return render_template("forum.html", konular=vt.forum_konulari())


@topluluk_bp.route("/forum/yeni", methods=["POST"])
@giris_gerekli
def forum_yeni():
    baslik, metin = metni_al("baslik", 120), metni_al("metin")
    if not baslik or not metin:
        flash("Başlık ve mesaj boş olamaz.")
        return redirect(url_for("topluluk.forum"))
    if cok_hizli_mi("forum", 15):
        flash("Biraz yavaş 🙂 15 saniye bekleyip tekrar dene.")
        return redirect(url_for("topluluk.forum"))
    konu_id = vt.forum_konu_ac(aktif_kullanici()["id"], baslik, metin)
    return redirect(url_for("topluluk.forum_konu", konu_id=konu_id))


@topluluk_bp.route("/forum/<int:konu_id>", methods=["GET", "POST"])
def forum_konu(konu_id):
    konu = vt.forum_konusu(konu_id)
    if konu is None:
        abort(404)
    if request.method == "POST":
        k = aktif_kullanici()
        if k is None:
            return redirect(url_for("giris"))
        metin = metni_al("metin")
        if not metin:
            flash("Boş mesaj gönderilemez.")
        elif cok_hizli_mi("forum", 15):
            flash("Biraz yavaş 🙂 15 saniye bekleyip tekrar dene.")
        else:
            vt.forum_yanit_yaz(konu_id, k["id"], metin)
        # Post/Redirect/Get: sayfayı yenileyince mesaj ikinci kez gönderilmesin
        return redirect(url_for("topluluk.forum_konu", konu_id=konu_id) + "#son")
    return render_template("forum_konu.html", konu=konu, yanitlar=vt.forum_yanitlari(konu_id))


# ---------------- Şikayet ve admin silme ----------------

@topluluk_bp.route("/sikayet/<tur>/<int:icerik_id>", methods=["POST"])
@giris_gerekli
def sikayet(tur, icerik_id):
    if tur not in ("konu", "yanit", "mesaj"):
        abort(400)
    vt.sikayet_et(tur, icerik_id, aktif_kullanici()["id"])
    flash("Şikayetin yöneticiye iletildi. Teşekkürler!")
    return redirect(request.referrer or url_for("topluluk.forum"))


@topluluk_bp.route("/sil/<tur>/<int:icerik_id>", methods=["POST"])
@admin_gerekli
def icerik_sil(tur, icerik_id):
    if tur not in ("konu", "yanit", "mesaj"):
        abort(400)
    vt.icerik_sil(tur, icerik_id)
    flash("İçerik silindi.")
    if tur == "konu" and request.referrer and "/forum/" in request.referrer:
        return redirect(url_for("topluluk.forum"))
    return redirect(request.referrer or url_for("yarisma.admin"))


# ---------------- Özel mesajlar (DM) ----------------

@topluluk_bp.route("/mesajlar")
@giris_gerekli
def mesajlar():
    k = aktif_kullanici()
    return render_template("mesajlar.html", sohbetler=vt.sohbetler(k["id"]),
                           arkadaslar=vt.arkadaslar(k["id"]), istekler=vt.gelen_istekler(k["id"]))


# ---------------- Arkadaşlık istekleri ----------------
# Sadece arkadaşlar birbirine mesaj atabilir. Arkadaş olmak için biri istek gönderir,
# diğeri kabul eder (Instagram'daki mesaj isteği gibi).

@topluluk_bp.route("/arkadaslik/<kullanici_adi>/<islem>", methods=["POST"])
@giris_gerekli
def arkadaslik(kullanici_adi, islem):
    """islem: 'gonder' (istek at), 'kabul' (gelen isteği kabul et),
    'sil' (reddet / isteği geri al / arkadaşlıktan çıkar)"""
    ben = aktif_kullanici()
    o = vt.kullanici_adi_ile_bul(kullanici_adi)
    if o is None or o["id"] == ben["id"]:
        abort(404)
    if islem == "gonder":
        if cok_hizli_mi("istek", 5):
            flash("Çok hızlı istek gönderiyorsun, biraz bekle.")
        else:
            vt.istek_gonder(ben["id"], o["id"])
            flash(f"{o['kullanici_adi']} kullanıcısına arkadaşlık isteği gönderildi.")
    elif islem == "kabul":
        vt.istek_kabul(ben["id"], o["id"])
        flash(f"Artık {o['kullanici_adi']} ile arkadaşsınız 🎉 Mesajlaşabilirsiniz.")
    elif islem == "sil":
        vt.arkadasligi_sil(ben["id"], o["id"])
    else:
        abort(400)
    return redirect(request.referrer or url_for("topluluk.mesajlar"))


@topluluk_bp.route("/mesajlar/<kullanici_adi>", methods=["GET", "POST"])
@giris_gerekli
def sohbet_sayfasi(kullanici_adi):
    ben = aktif_kullanici()
    diger = vt.kullanici_adi_ile_bul(kullanici_adi)
    if diger is None or diger["yasakli"] or diger["id"] == ben["id"]:
        abort(404)
    if not vt.arkadas_mi(ben["id"], diger["id"]):
        # Arkadaş değilse mesaj yok: profiline gidip istek göndersin
        flash(f"{diger['kullanici_adi']} ile mesajlaşmak için önce arkadaş olmalısınız. Arkadaşlık isteği gönder!")
        return redirect(url_for("yarisma.profil", kullanici_adi=kullanici_adi))
    if request.method == "POST":
        metin = metni_al("metin")
        if metin and not cok_hizli_mi("mesaj", 3):
            vt.mesaj_gonder(ben["id"], diger["id"], metin)
        elif metin:
            flash("Çok hızlı mesaj atıyorsun, birkaç saniye bekle.")
        return redirect(url_for("topluluk.sohbet_sayfasi", kullanici_adi=kullanici_adi) + "#son")
    return render_template("sohbet.html", diger=diger, mesajlar=vt.sohbet(ben["id"], diger["id"]))


# ---------------- Düello ----------------

@topluluk_bp.route("/duello")
@giris_gerekli
def duello_listesi():
    k = aktif_kullanici()
    return render_template("duello_liste.html", duellolar=vt.duellolarim(k["id"]),
                           kisiler=vt.kullanicilar_listesi(k["id"]),
                           ozel_konular=vt.ozel_soru_konulari(),
                           secili_rakip=request.args.get("rakip", ""))


@topluluk_bp.route("/duello/yeni", methods=["POST"])
@giris_gerekli
def duello_yeni():
    ben = aktif_kullanici()
    rakip = vt.kullanici_adi_ile_bul(request.form.get("rakip", ""))
    if rakip is None or rakip["yasakli"] or rakip["id"] == ben["id"]:
        flash("Geçerli bir rakip seç.")
        return redirect(url_for("topluluk.duello_listesi"))
    if cok_hizli_mi("duello", 30):
        flash("Yeni düello için 30 saniye bekle.")
        return redirect(url_for("topluluk.duello_listesi"))

    konu = (request.form.get("ozel_konu") or request.form.get("vikipedi_konu", "")).strip()[:80]
    if not konu:
        flash("Bir konu seç ya da yaz.")
        return redirect(url_for("topluluk.duello_listesi"))

    # 1) Admin'in bu konuda yazdığı sorular varsa onları kullan
    soru_idler = vt.rastgele_ozel_sorular(konu, vt.DUELLO_SORU_SAYISI)
    # 2) Yoksa konuyu Vikipedi'den getirip soru üret (konu dokümanındaki gibi)
    if not soru_idler:
        soru_idler = vikipediden_sorular(konu)
    if len(soru_idler) < 3:
        flash(f"'{konu}' için yeterli soru üretilemedi. Başka bir konu dene.")
        return redirect(url_for("topluluk.duello_listesi"))

    duello_id = vt.duello_olustur(ben["id"], rakip["id"], konu, soru_idler)
    # Rakip, menüdeki ⚔️ Düello yanındaki sayıdan davetini görür
    return redirect(url_for("topluluk.duello", duello_id=duello_id))


def vikipediden_sorular(konu):
    """Konu için Vikipedi'den soru üretir, veritabanına kaydeder, 5 tanesinin id'sini döndürür."""
    from dokuman import dokuman_olustur     # sadece burada lazım olduğu için burada import ediyoruz
    from vikipedi import konu_getir
    try:
        makale = konu_getir(konu)
    except Exception:
        return []
    if makale is None or not makale["bolumler"]:
        return []
    sorular = vt.sorulari_kaydet(dokuman_olustur(makale)["sorular"])
    vt.secenekleri_kaydet(sorular)
    secilen = random.sample(sorular, min(vt.DUELLO_SORU_SAYISI, len(sorular)))
    return [s["id"] for s in secilen]


def duelloyu_bul(duello_id):
    """Düelloyu getirir; giriş yapan kişi bu düellonun oyuncusu değilse 404."""
    k = aktif_kullanici()
    d = vt.duello_getir(duello_id)
    if d is None or k["id"] not in (d["davet_eden"], d["rakip"]):
        abort(404)
    return k, d


@topluluk_bp.route("/duello/<int:duello_id>")
@giris_gerekli
def duello(duello_id):
    k, d = duelloyu_bul(duello_id)
    skorlar = vt.duello_skorlari(d)
    oynadim = skorlar[k["id"]]["cevap"] >= len(d["soru_idler"])
    sorular = [] if oynadim or d["durum"] != "bekliyor" else vt.duello_sorulari(d)
    return render_template("duello.html", d=d, skorlar=skorlar, sorular=sorular, oynadim=oynadim)


@topluluk_bp.route("/duello/<int:duello_id>/reddet", methods=["POST"])
@giris_gerekli
def duello_reddet(duello_id):
    k, d = duelloyu_bul(duello_id)
    vt.duello_reddet(duello_id, k["id"])
    return redirect(url_for("topluluk.duello_listesi"))


@topluluk_bp.route("/duello/<int:duello_id>/cevap", methods=["POST"])
@giris_gerekli
def duello_cevap(duello_id):
    k, d = duelloyu_bul(duello_id)
    veri = request.get_json()
    soru_id = int(veri.get("soru_id", 0))
    if d["durum"] != "bekliyor" or soru_id not in d["soru_idler"]:
        return jsonify({"hata": "Bu düello bitti."})
    # Süreyi /soru_basla'nın session'a yazdığı başlangıçtan hesaplarız
    baslangiclar = session.get("baslangic", {})
    gecen = None
    if str(soru_id) in baslangiclar:
        gecen = time.time() - baslangiclar.pop(str(soru_id))
        session["baslangic"] = baslangiclar
    return jsonify(vt.duello_cevap_kaydet(d, k["id"], soru_id, veri.get("secilen", ""), gecen))
