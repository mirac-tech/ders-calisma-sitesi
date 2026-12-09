# ÖzetLab

Ders notu veya çıkmış sınav PDF'i yükle; site özet, quiz, flashcard,
soru-cevap ve önemli konu analizi çıkarsın. Yapay zekâ kullanmaz, tamamen ücretsizdir
(pdfplumber + scikit-learn TF-IDF + Flask + Bootstrap).

## Kendi bilgisayarında çalıştırma

```powershell
.\venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
Sonra tarayıcıda http://127.0.0.1:5000 adresini aç.

## Dosyalar

| Dosya | Ne yapar |
|---|---|
| `app.py` | Flask sunucusu: PDF okuma, sayfalar, `/sor` adresi |
| `metin_araclari.py` | Ortak araçlar: Türkçe küçültme, kök bulma, cümle/paragraf bölme |
| `ozet.py` | TF-IDF ile en önemli cümleleri seçen özet |
| `sorular.py` | Boşluk doldurma soruları ve quiz şıkları |
| `cevap.py` | Soruya en alakalı paragrafı bulan soru-cevap |
| `onem.py` | Önem derecesi ve çıkmış sınav konu analizi |
| `templates/index.html` | Sayfanın tasarımı ve JavaScript (quiz, flashcard, soru-cevap) |

## Yayınlama (Render, ücretsiz)

1. Kodu GitHub'a gönder.
2. render.com'da GitHub ile giriş yap, **New > Blueprint** seç ve bu repoyu göster.
3. Render `render.yaml` dosyasını okuyup siteyi kurar (`gunicorn app:app` ile çalışır).

Not: Ücretsiz planda site bir süre kullanılmazsa uyur; ilk açılış ~1 dakika sürebilir.
