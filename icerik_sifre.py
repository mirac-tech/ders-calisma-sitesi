"""Haftalık soruların cevaplarını şifreleyip açan yardımcı fonksiyonlar.

Neden şifre? GitHub reposu herkese açık. Yarışma sorularının cevabı oraya düz yazılırsa
herkes okuyup puan toplar. Bu yüzden "açık anahtar / gizli anahtar" (RSA) kullanıyoruz:
  - Açık anahtar (icerik/acik_anahtar.pem) repoda durur. Soruyu ekleyen ajan cevabı bununla KİLİTLER.
  - Gizli anahtar (ozel_anahtar.pem) SADECE PythonAnywhere'de durur, GitHub'a gitmez.
    Kilidi sadece o açabilir.
Java'daki Cipher / KeyPairGenerator sınıflarıyla yapılan işin aynısı.
"""
import base64
import json
import os

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

KLASOR = os.path.dirname(os.path.abspath(__file__))
ACIK_ANAHTAR = os.path.join(KLASOR, "icerik", "acik_anahtar.pem")
OZEL_ANAHTAR = os.path.join(KLASOR, "ozel_anahtar.pem")

OAEP = padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()), algorithm=hashes.SHA256(), label=None)


def sifrele(veri):
    """Sözlüğü şifreli metne çevirir. RSA uzun veri şifreleyemez, o yüzden:
    1) rastgele bir Fernet anahtarı üret, veriyi onunla şifrele
    2) o küçük anahtarı RSA açık anahtarla şifrele
    Sonuç: "rsa_ile_kilitli_anahtar.fernet_ile_kilitli_veri" """
    with open(ACIK_ANAHTAR, "rb") as f:
        acik = serialization.load_pem_public_key(f.read())
    gecici = Fernet.generate_key()
    kilitli_anahtar = base64.urlsafe_b64encode(acik.encrypt(gecici, OAEP)).decode()
    kilitli_veri = Fernet(gecici).encrypt(json.dumps(veri, ensure_ascii=False).encode()).decode()
    return kilitli_anahtar + "." + kilitli_veri


def coz(metin, ozel_anahtar_yolu=OZEL_ANAHTAR):
    """sifrele()'nin tersi. Sadece gizli anahtarın olduğu yerde (PythonAnywhere) çalışır."""
    with open(ozel_anahtar_yolu, "rb") as f:
        ozel = serialization.load_pem_private_key(f.read(), password=None)
    kilitli_anahtar, kilitli_veri = metin.split(".", 1)
    gecici = ozel.decrypt(base64.urlsafe_b64decode(kilitli_anahtar), OAEP)
    return json.loads(Fernet(gecici).decrypt(kilitli_veri.encode()))
