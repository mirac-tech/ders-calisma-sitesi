"""Metinle ilgili ortak yardımcı fonksiyonlar.

Özet, soru üretme, soru-cevap ve önem analizi bu dosyadaki
fonksiyonları kullanır. Böylece aynı kodu her yerde tekrar yazmayız.
"""
import re

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

# Anlam taşımayan, çok sık geçen kelimeler (bunları soru/konu olarak seçmeyiz)
YASAKLI = {
    "acaba", "ama", "ancak", "artık", "aslında", "az", "bana", "bazen", "bazı",
    "belki", "ben", "beni", "benim", "beri", "bile", "bir", "birçok", "biri",
    "birkaç", "birşey", "biz", "bize", "bizi", "bizim", "böyle", "böylece", "bu",
    "buna", "bunda", "bundan", "bunlar", "bunları", "bunların", "bunu", "bunun",
    "burada", "çok", "çünkü", "da", "daha", "dahi", "de", "defa", "değil",
    "diğer", "diye", "dolayı", "dolayısıyla", "edilir", "eden", "eder", "ederek",
    "edilen", "ediyor", "en", "gibi", "göre", "hem", "hep", "hepsi", "her",
    "herhangi", "hiç", "için", "ile", "ilgili", "ise", "işte", "kadar", "kendi",
    "kendine", "kendisi", "ki", "kim", "kimse", "mı", "mi", "mu", "mü", "nasıl",
    "ne", "neden", "nedenle", "nerede", "niçin", "o", "olan", "olarak", "oldu",
    "olduğu", "olduğunu", "olmak", "olması", "olmayan", "olup", "olur", "olursa",
    "onlar", "onları", "onların", "onu", "onun", "orada", "öyle", "pek", "sadece",
    "sonra", "sonucu", "şey", "şeyler", "şu", "şuna", "şunu", "tarafından", "tüm",
    "üzere", "ve", "veya", "ya", "yani", "yapılan", "yapılır", "yine", "yoksa",
    "zaten", "çoğu", "ayrıca", "arasında", "olabilir", "bulunan", "bulunur",
    "denir", "adı", "verilir", "şekilde", "şekli", "fazla", "önce", "iki", "üç",
    "sayısı", "sahip", "sahiptir", "oldukça", "türlü", "yapı", "yapısı",
    # Sınav sorularında çok geçen ama konu olmayan kelimeler
    "aşağıdaki", "aşağıdakiler", "aşağıdakilerden", "hangisi", "hangisidir",
    "hangileri", "hangisinde", "doğru", "yanlış", "doğrudur", "yanlıştır",
    "verilen", "verilmiştir", "soru", "sorular", "soruları", "cevap", "cevabı",
    "puan", "puandır", "seçenek", "şık", "açıklayınız", "yazınız", "nedir",
    "nelerdir", "belirtiniz", "veriniz", "örnek", "örnekler", "ders", "dersi",
    "notu", "notları", "bölüm", "konu", "sayfa", "vize", "final", "sınav", "sınavı",
    "hangi", "görevi", "görevleri", "arasındaki", "farkları", "farkı", "özellikleri",
    "özelliği", "ortak", "demektir", "anlatınız", "karşılaştırınız", "tanımlayınız",
    # Vikipedi makalelerinde çok geçen ama kavram olmayan kelimeler
    "yılında", "yılı", "yıllarda", "yılları", "gerçekleşir", "sağlar", "kullanılır",
    "kullanılarak", "bağlıdır", "açığa", "çıkan", "olarak", "olmuştur", "vardır",
}
# Konu Vikipedi'nin İngilizcesinden gelirse diye İngilizce gereksiz kelimeleri de ekle
# ('the', 'which', 'also' ...). scikit-learn bu listeyi hazır veriyor.
YASAKLI |= ENGLISH_STOP_WORDS


def kucult(metin):
    """Türkçeye uygun küçük harfe çevirme.
    Python'ın lower() fonksiyonu 'I' harfini 'i' yapar, oysa Türkçede 'ı' olmalı."""
    return metin.replace("I", "ı").replace("İ", "i").lower()


def kelimeleri_bul(metin):
    """Metindeki kelimeleri liste olarak döndürür (sadece harflerden oluşanlar)."""
    return re.findall(r"[^\W\d_]+", kucult(metin))


def kok(kelime):
    """Çok basit bir 'kök bulma': kelimenin ilk 5 harfi.
    Türkçede ekler sona geldiği için 'hücrenin', 'hücreler', 'hücrede'
    kelimelerinin hepsi 'hücre' olur. Kusursuz değil ama işe yarar."""
    return kelime[:5]


def onemli_mi(kelime):
    """Kelime soru/konu olarak seçilmeye uygun mu?"""
    return len(kelime) >= 4 and kelime not in YASAKLI


def kokleri_bul(metin):
    """Metindeki önemli kelimelerin köklerini döndürür.
    TfidfVectorizer'a 'analyzer' olarak verilir."""
    return [kok(k) for k in kelimeleri_bul(metin) if onemli_mi(k)]


def satirlari_birlestir(metin):
    """PDF'te uzun bir cümle iki satıra bölünmüş olabilir.
    Satır noktalama ile bitmiyorsa ve sonraki satır küçük harfle başlıyorsa
    bu ikisi aynı cümlenin parçasıdır: araya boşluk koyup birleştiririz."""
    return re.sub(r"(?<![.!?:])\n(?=[a-zçğıöşü])", " ", metin)


def cumlelere_bol(metin):
    """Metni cümlelere böler: . ! ? işaretlerinden sonra veya satır sonunda."""
    cumleler = re.split(r"(?<=[.!?])\s+|\n+", satirlari_birlestir(metin))
    return [c.strip() for c in cumleler if len(c.split()) > 3]


def paragraflara_bol(metin, cumle_sayisi=3):
    """Metni paragraflara böler.
    PDF'ten çıkan metinde paragraflar belli olmadığı için
    art arda gelen birkaç cümleyi bir 'paragraf' sayarız."""
    cumleler = cumlelere_bol(metin)
    paragraflar = []
    for i in range(0, len(cumleler), cumle_sayisi):
        paragraflar.append(" ".join(cumleler[i:i + cumle_sayisi]))
    return paragraflar
