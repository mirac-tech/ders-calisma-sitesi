"""🛡️ Bekçi: siteyi kötüye kullananları otomatik engelleyen koruma.

Yapay zekâ değil, kurallarla çalışan bir "kapıdaki görevli". Her istekten ÖNCE
çalışır (Flask'ın before_request'i; Java'daki Servlet Filter gibi) ve şunlara bakar:

  1. Çok hızlı istek: aynı IP 1 dakikada 120'den fazla sayfa isterse
  2. Ağır işler: PDF yükleme / konu dokümanı / soru sorma 1 dakikada 10'dan fazlaysa
  3. Giriş kodu spamı: 10 dakikada 5'ten fazla kod isteği (Gmail'in gönderim
     sınırını doldurup siteyi kilitlemesinler diye)
  4. Saldırı taraması: /wp-admin, /.env, .php gibi bizde olmayan, saldırganların
     denediği adresler (3 kez)

Kural çiğnenirse IP adresi geçici engellenir. Tekrar ederse süre uzar:
15 dakika -> 1 saat -> 24 saat. Her olay "guvenlik_olaylari" tablosuna yazılır,
admin panelindeki "Bekçi raporu"nda görünür; engeli oradan kaldırabilirsin.
"""
import hmac
import os
import re
import time
from collections import defaultdict, deque

from flask import request, session

import veritabani as vt

# (kural adı) -> (kaç istek, kaç saniyede)
SINIRLAR = {
    "genel": (120, 60),
    "agir": (10, 60),
    "giris": (5, 600),
    "tarama": (3, 3600),
}
CEZA_SURELERI = [15 * 60, 60 * 60, 24 * 60 * 60]   # 1., 2., 3.+ engelde
AGIR_ADRESLER = {"/", "/konu", "/sor"}              # sadece POST'ları sayılır (/konu GET'te de ağır)
SUPHELI = re.compile(r"(wp-|\.php|\.env|\.git/|phpmyadmin|/admin\.|\.\./|/etc/passwd|cgi-bin|\.asp)", re.I)

# Son isteklerin zamanları, bellekte: {(kural, ip): deque([zaman, zaman, ...])}
# deque, iki ucundan hızlı ekleme/silme yapılan liste (Java'daki ArrayDeque).
_gecmis = defaultdict(deque)


def _vercelden_mi_geldi():
    """İstek ozetlab.com.tr üzerinden (Vercel aracılığıyla) mı geldi?

    Vercel her isteğe gizli bir başlık (X-Origin-Secret) ekler. Değeri .env'deki
    ORIGIN_SECRET ile aynıysa istek gerçekten Vercel'den gelmiştir. Başkası bu
    başlığı uyduramaz çünkü şifreyi bilmez. (Java'da bir API anahtarını kontrol
    etmek gibi düşünebilirsin.)"""
    beklenen = os.environ.get("ORIGIN_SECRET")
    gelen = request.headers.get("X-Origin-Secret", "")
    # compare_digest: iki metni "sabit sürede" karşılaştırır, şifre tahmin
    # saldırılarına karşı normal == yerine kullanılır.
    return bool(beklenen) and hmac.compare_digest(gelen, beklenen)


def ip_adresi():
    """Ziyaretçinin gerçek IP'si.

    - Doğrudan pythonanywhere.com adresinden gelenler: PythonAnywhere gerçek
      adresi X-Real-IP başlığında gönderir.
    - ozetlab.com.tr'den (Vercel üzerinden) gelenler: X-Real-IP artık Vercel'in
      adresi olur, herkes aynı kişi gibi görünürdü. Gerçek adres Vercel'in
      eklediği X-Vercel-Forwarded-For başlığındadır (virgüllü listenin ilki)."""
    if _vercelden_mi_geldi():
        liste = request.headers.get("X-Vercel-Forwarded-For") or request.headers.get("X-Forwarded-For", "")
        ilk = liste.split(",")[0].strip()
        if ilk:
            return ilk
    return (request.headers.get("X-Real-IP") or request.remote_addr or "?").strip()


def _sinir_asildi_mi(kural, ip):
    adet, saniye = SINIRLAR[kural]
    simdi = time.time()
    kuyruk = _gecmis[(kural, ip)]
    kuyruk.append(simdi)
    while kuyruk and simdi - kuyruk[0] > saniye:   # süresi geçenleri at
        kuyruk.popleft()
    return len(kuyruk) > adet


def kontrol_et():
    """before_request: None dönerse istek devam eder, bir cevap dönerse istek durdurulur."""
    if request.path.startswith("/static/"):
        return None
    ip = ip_adresi()
    kalan = vt.ip_engel_kalan(ip)
    if kalan:
        dakika = max(1, kalan // 60)
        return (f"🛡️ Çok fazla şüpheli istek nedeniyle geçici olarak engellendin. "
                f"Yaklaşık {dakika} dakika sonra tekrar dene.", 429,
                {"Content-Type": "text/plain; charset=utf-8", "Retry-After": str(kalan)})

    kurallar = ["genel"]
    if SUPHELI.search(request.full_path):
        kurallar.append("tarama")
    if request.path == "/giris" and request.method == "POST" and request.form.get("adim", "1") == "1":
        kurallar.append("giris")
    if request.path in AGIR_ADRESLER and (request.method == "POST" or (request.path == "/konu" and request.args.get("q"))):
        kurallar.append("agir")

    for kural in kurallar:
        if _sinir_asildi_mi(kural, ip):
            sure = vt.ip_engelle(ip, kural, CEZA_SURELERI, session.get("kullanici_id"),
                                 request.method + " " + request.path[:100])
            _gecmis[(kural, ip)].clear()
            return (f"🛡️ Çok hızlı ya da şüpheli istekler algılandı. {sure // 60} dakika engellendin.",
                    429, {"Content-Type": "text/plain; charset=utf-8", "Retry-After": str(sure)})
    return None


def kur(app):
    """app.py'de bir kez çağrılır: bekçiyi kapıya yerleştirir."""
    app.before_request(kontrol_et)
