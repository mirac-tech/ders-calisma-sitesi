"""Birçok sayfanın ortak kullandığı yardımcılar: giriş yapan kullanıcı ve
"bu sayfaya sadece giriş yapanlar / adminler girebilir" dekoratörleri.

app.py, yarisma.py ve topluluk.py bu dosyayı kullanır. (Hepsi app.py'de olsaydı
yarisma.py app.py'yi, app.py de yarisma.py'yi import etmek zorunda kalırdı:
buna "döngüsel import" denir ve hata verir.)
"""
import time
from functools import wraps

from flask import abort, redirect, session, url_for

import veritabani as vt


def aktif_kullanici():
    """Giriş yapmış kullanıcıyı döndürür, giriş yoksa (veya yasaklıysa) None.
    Giriş yapınca session'a (tarayıcı çerezine, şifreli) kullanıcının id'sini koyarız."""
    if "kullanici_id" in session:
        k = vt.kullanici_getir(session["kullanici_id"])
        if k and not k["yasakli"]:
            return k
    return None


def giris_gerekli(fonksiyon):
    """Dekoratör (decorator): Bir sayfanın başına @giris_gerekli yazınca, giriş
    yapmamış kişi giriş sayfasına yönlendirilir. Java'daki annotation'lara benzer
    görünür ama burada fonksiyonu saran (sarmalayan) bir fonksiyon var."""
    @wraps(fonksiyon)
    def sarmalayici(*args, **kwargs):
        if aktif_kullanici() is None:
            return redirect(url_for("giris"))
        return fonksiyon(*args, **kwargs)
    return sarmalayici


def admin_gerekli(fonksiyon):
    """@admin_gerekli: sayfayı sadece admin açabilir."""
    @wraps(fonksiyon)
    def sarmalayici(*args, **kwargs):
        k = aktif_kullanici()
        if k is None or not k["admin"]:
            abort(403)          # 403 = "Bu sayfaya girme yetkin yok"
        return fonksiyon(*args, **kwargs)
    return sarmalayici


def cok_hizli_mi(anahtar, saniye):
    """Basit spam koruması: aynı işi 'saniye' dolmadan tekrar yapıyorsa True.
    Son yapılma zamanını session'da tutarız. Örn: cok_hizli_mi("forum", 15)"""
    simdi = time.time()
    son = session.get("son_" + anahtar, 0)
    if simdi - son < saniye:
        return True
    session["son_" + anahtar] = simdi
    return False
