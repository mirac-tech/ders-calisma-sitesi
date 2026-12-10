"""PythonAnywhere'de BİR KEZ çalıştırılır: anahtar çiftini üretir.

  python3.13 anahtar_uret.py

- ozel_anahtar.pem  -> proje klasörüne yazılır, .gitignore'da (GitHub'a GİTMEZ, kimseyle paylaşma)
- açık anahtar      -> ekrana yazılır; bunu Claude'a ver, repoya icerik/acik_anahtar.pem olarak eklensin
"""
import os

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from icerik_sifre import OZEL_ANAHTAR

if os.path.exists(OZEL_ANAHTAR):
    print("ozel_anahtar.pem zaten var, üzerine yazmıyorum (yoksa eski sorular açılamaz).")
    with open(OZEL_ANAHTAR, "rb") as f:
        ozel = serialization.load_pem_private_key(f.read(), password=None)
else:
    ozel = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    with open(OZEL_ANAHTAR, "wb") as f:
        f.write(ozel.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                   serialization.NoEncryption()))
    os.chmod(OZEL_ANAHTAR, 0o600)  # sadece sen okuyabilirsin
    print("Gizli anahtar oluşturuldu: ozel_anahtar.pem")

print("\nAşağıdaki AÇIK anahtarı (BEGIN'den END'e kadar) kopyala ve Claude'a gönder:\n")
print(ozel.public_key().public_bytes(serialization.Encoding.PEM,
                                     serialization.PublicFormat.SubjectPublicKeyInfo).decode())
