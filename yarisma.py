"""Yarışma sayfaları: skor tablosu (genel + haftalık), profil, rozetler,
admin'in eklediği yarışma soruları ve admin paneli.

Blueprint, sayfaları gruplamanın yoludur. Burada @yarisma_bp.route(...) yazıyoruz,
app.py de app.register_blueprint(yarisma_bp) ile bunları siteye ekliyor.
Şablonlarda bu sayfalara link verirken başına "yarisma." yazılır:
  url_for("yarisma.skor")
"""
import random

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

import gunluk_isler
import veritabani as vt
from rozetler import rozetleri_hesapla
from yardimcilar import admin_gerekli, aktif_kullanici, giris_gerekli

yarisma_bp = Blueprint("yarisma", __name__)

AVATARLAR = ["🙂", "😎", "🤓", "🦊", "🐱", "🐼", "🦁", "🐸", "🐙", "🦄", "🐲", "🤖",
             "👾", "🚀", "⚡", "🔥", "🌟", "🎮", "🎧", "📚", "🧠", "🏀", "⚽", "🎸"]


# ---------------- Skor tablosu ----------------

@yarisma_bp.route("/skor")
def skor():
    """?donem=hafta -> bu haftanın tablosu (her pazartesi sıfırlanır), yoksa bütün zamanlar."""
    haftalik = request.args.get("donem") == "hafta"
    return render_template("skor.html", tablo=vt.skor_tablosu(haftalik=haftalik), haftalik=haftalik)


# ---------------- Profil ----------------

@yarisma_bp.route("/profil/<kullanici_adi>")
def profil(kullanici_adi):
    """<kullanici_adi> adresin bir parçası: /profil/mirac -> kullanici_adi = "mirac"
    (Spring'deki @PathVariable gibi)."""
    k = vt.kullanici_adi_ile_bul(kullanici_adi)
    if k is None or k["yasakli"]:
        abort(404)
    ist = vt.istatistikler(k["id"])
    ist.update(vt.topluluk_sayilari(k["id"]))      # forum mesajı, düello galibiyeti
    ben = aktif_kullanici()
    arkadaslik = vt.arkadaslik_durumu(ben["id"], k["id"]) if ben and ben["id"] != k["id"] else None
    return render_template("profil.html", profil=k, ist=ist, arkadaslik=arkadaslik,
                           arkadas_sayisi=len(vt.arkadaslar(k["id"])),
                           rozetler=rozetleri_hesapla(ist),
                           konular=vt.calisilan_konular(k["id"]),
                           avatarlar=AVATARLAR)


@yarisma_bp.route("/profil", methods=["POST"])
@giris_gerekli
def profil_guncelle():
    k = aktif_kullanici()
    avatar = request.form.get("avatar", "🙂")
    if avatar not in AVATARLAR:             # listede olmayan bir şey gönderilmesin
        avatar = "🙂"
    hakkinda = request.form.get("hakkinda", "").strip()[:200]
    vt.profil_guncelle(k["id"], avatar, hakkinda)
    return redirect(url_for("yarisma.profil", kullanici_adi=k["kullanici_adi"]))


# ---------------- Yarışma soruları (admin'in yazdıkları) ----------------

@yarisma_bp.route("/yarisma")
def yarisma_listesi():
    return render_template("yarisma.html", konular=vt.ozel_soru_konulari())


@yarisma_bp.route("/yarisma/<konu>")
def yarisma_quiz(konu):
    sorular = vt.ozel_sorular(konu)
    if not sorular:
        abort(404)
    for s in sorular:
        random.shuffle(s["secenekler"])     # şıkların yeri her seferinde değişsin
        del s["cevap"]                      # CEVABI SAYFAYA KOYMUYORUZ: kaynak koddan bakılıp hile yapılmasın
    return render_template("yarisma_quiz.html", konu=konu, sorular=sorular)


# ---------------- Admin ----------------

@yarisma_bp.route("/admin")
@admin_gerekli
def admin():
    return render_template("admin.html", tablo=vt.skor_tablosu(yasaklilar=True),
                           ozel_sorular=vt.ozel_sorular(),
                           sikayetler=vt.sikayetli_icerikler(),
                           bekci=vt.guvenlik_raporu(), son_gunluk=gunluk_isler.son_calisma())


@yarisma_bp.route("/admin/gunluk", methods=["POST"])
@admin_gerekli
def gunluk_simdi():
    """Yedek + haftalık içerik indirme/aktarma işini hemen başlatır."""
    gunluk_isler.simdi_calistir()
    flash("Yedek ve içerik güncellemesi arka planda başladı. Birkaç saniye sonra sayfayı yenile.")
    return redirect(url_for("yarisma.admin") + "#bekci")


@yarisma_bp.route("/admin/engel_kaldir", methods=["POST"])
@admin_gerekli
def engel_kaldir():
    """Bekçinin koyduğu IP engelini kaldırır (yanlışlıkla engellenen biri için)."""
    vt.ip_engel_kaldir(request.form.get("ip", ""))
    flash("Engel kaldırıldı.")
    return redirect(url_for("yarisma.admin") + "#bekci")


@yarisma_bp.route("/admin/yasak/<int:kullanici_id>", methods=["POST"])
@admin_gerekli
def yasak(kullanici_id):
    """Kullanıcıyı yasaklar ya da yasağını kaldırır (formdaki 'yasakli' değerine göre)."""
    vt.yasak_degistir(kullanici_id, request.form.get("yasakli") == "1")
    return redirect(url_for("yarisma.admin"))


@yarisma_bp.route("/admin/soru", methods=["POST"])
@admin_gerekli
def soru_ekle():
    f = request.form
    soru = f.get("soru", "").strip()
    cevap = f.get("cevap", "").strip()
    yanlislar = [f.get(f"yanlis{i}", "").strip() for i in (1, 2, 3)]
    konu = f.get("konu", "").strip() or "Genel"
    try:
        puan = int(f.get("puan", 10))
    except ValueError:
        puan = 10
    if not soru or not cevap or not any(yanlislar):
        flash("Soru, doğru cevap ve en az bir yanlış şık yazmalısın.")
    else:
        hata = vt.ozel_soru_ekle(soru, cevap, yanlislar, max(1, min(puan, 100)), konu)
        flash(hata or "Soru eklendi ✅")
    return redirect(url_for("yarisma.admin") + "#sorular")


@yarisma_bp.route("/admin/soru/<int:soru_id>/sil", methods=["POST"])
@admin_gerekli
def soru_sil(soru_id):
    vt.ozel_soru_sil(soru_id)
    flash("Soru silindi.")
    return redirect(url_for("yarisma.admin") + "#sorular")
