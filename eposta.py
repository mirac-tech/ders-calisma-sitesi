"""Giriş kodunu e-posta ile gönderir (Gmail, ücretsiz).

Gmail hesabının kendi şifresini KODA YAZMAYIZ. Bunun yerine Google'dan bir
"Uygulama şifresi" (16 harf) alırız ve bunu ortam değişkeninden okuruz:
  SMTP_KULLANICI = gönderen gmail adresi
  SMTP_SIFRE     = uygulama şifresi
Bu ikisi ayarlı değilse kod e-posta yerine TERMİNALE yazılır (geliştirirken işe yarar).
"""
import os
import smtplib
from email.message import EmailMessage


def kod_gonder(alici, kod):
    """Kodu gönderir. Gerçekten e-posta gittiyse True, terminale yazıldıysa False döner."""
    kullanici = os.environ.get("SMTP_KULLANICI")
    sifre = os.environ.get("SMTP_SIFRE")

    if not kullanici or not sifre:
        print(f"\n*** [E-posta ayarlı değil] {alici} için giriş kodu: {kod} ***\n", flush=True)
        return False

    mesaj = EmailMessage()                 # Java'daki MimeMessage gibi
    mesaj["Subject"] = f"ÖzetLab giriş kodun: {kod}"
    mesaj["From"] = f"ÖzetLab <{kullanici}>"
    mesaj["To"] = alici
    mesaj.set_content(
        f"Merhaba!\n\nÖzetLab giriş kodun: {kod}\n\n"
        "Kod 10 dakika geçerli. Bu isteği sen yapmadıysan bu e-postayı görmezden gelebilirsin.\n")

    # Gmail'in SMTP sunucusuna 587 portundan bağlanıp şifrelemeyi başlatıyoruz (STARTTLS).
    # PythonAnywhere'in ücretsiz planı tam olarak bu adrese ve porta izin veriyor.
    with smtplib.SMTP("smtp.gmail.com", 587, timeout=15) as sunucu:
        sunucu.starttls()
        sunucu.login(kullanici, sifre)
        sunucu.send_message(mesaj)
    return True
