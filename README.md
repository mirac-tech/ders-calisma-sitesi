# ÖzetLab

Ders notu veya çıkmış sınav PDF'i yükle; site özet, quiz, flashcard,
soru-cevap ve önemli konu analizi çıkarsın. Ya da sadece bir konu başlığı yaz
(`/konu` sayfası): site konuyu Vikipedi'den okuyup bölüm bölüm bir çalışma dokümanı hazırlasın. Yapay zekâ kullanmaz, tamamen ücretsizdir
(pdfplumber + scikit-learn TF-IDF + Flask + Bootstrap).

## Kendi bilgisayarında çalıştırma

```powershell
.\venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
Sonra tarayıcıda http://127.0.0.1:5000 adresini aç.

### Giriş kodu e-postası (isteğe bağlı)
Proje klasöründe `.env` adında bir dosya oluştur (GitHub'a gitmez):
```
SMTP_KULLANICI=gonderen.adres@gmail.com
SMTP_SIFRE=google-uygulama-sifresi
```
Bu dosya yoksa giriş kodu terminale yazılır. Siteye **ilk kaydolan kişi admin** olur.

## Dosyalar

| Dosya | Ne yapar |
|---|---|
| `app.py` | Flask sunucusu: PDF okuma, sayfalar, `/sor` adresi |
| `metin_araclari.py` | Ortak araçlar: Türkçe küçültme, kök bulma, cümle/paragraf bölme |
| `ozet.py` | TF-IDF ile en önemli cümleleri seçen özet |
| `sorular.py` | Boşluk doldurma soruları ve quiz şıkları |
| `cevap.py` | Soruya en alakalı paragrafı bulan soru-cevap |
| `onem.py` | Önem derecesi ve çıkmış sınav konu analizi |
| `vikipedi.py` | Konu başlığını Vikipedi'de arar, makaleyi bölümlere ayırır (TR, yoksa EN) |
| `dokuman.py` | Makaleden çalışma dokümanı: bir bakışta, kavramlar, konu anlatımı, tarihler, sorular |
| `veritabani.py` | SQLite veritabanı: kullanıcılar, giriş kodları, sorular, puanlar, skor tablosu |
| `eposta.py` | Giriş kodunu Gmail ile gönderir (ayarlı değilse terminale yazar) |
| `templates/index.html` | Ana sayfa: seçim kartları, PDF sonuçları, istatistikler, günün konusu |
| `yardimcilar.py` | Giriş yapan kullanıcı, `@giris_gerekli` / `@admin_gerekli`, spam sınırı |
| `yarisma.py` | Skor tablosu (genel + haftalık), profil, yarışma soruları, admin paneli |
| `topluluk.py` | Forum, özel mesajlar, şikayet, düello |
| `rozetler.py` | Rozetler ve kazanma şartları |
| `gunun_bilgisi.py` | Ana sayfadaki günün teknoloji / yapay zekâ bilgisi |
| `templates/hesap.html` | E-posta + 6 haneli kodla giriş / kayıt |
| `templates/skor.html`, `templates/admin.html` | Skor tablosu (ilk 3 kürsüde) ve admin paneli |
| `templates/konu.html` | Konu başlığından çalışma dokümanı sayfası (yazdırılabilir) |
| `static/ozetlab.css`, `static/ozetlab.js` | İki sayfanın ortak tasarımı ve JavaScript'i (quiz, flashcard, soru-cevap) |

## Yayınlama (Render, ücretsiz)

1. Kodu GitHub'a gönder.
2. render.com'da GitHub ile giriş yap, **New > Blueprint** seç ve bu repoyu göster.
3. Render `render.yaml` dosyasını okuyup siteyi kurar (`gunicorn app:app` ile çalışır).

Not: Ücretsiz planda site bir süre kullanılmazsa uyur; ilk açılış ~1 dakika sürebilir.
