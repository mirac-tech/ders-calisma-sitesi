"""Ana sayfadaki "Günün bilgisi": teknoloji ve yapay zekâ hakkında ilginç bilgiler.

Yapay zekâ kullanmadan, elle hazırladığımız bir listeden her gün sıradakini gösteriyoruz.
Her bilginin "konu" alanı, tıklayınca o konunun çalışma dokümanını açmak için.
Yeni bilgi eklemek istersen listeye aynı şekilde bir sözlük eklemen yeterli.
"""
import datetime
import json
import os

BILGILER = [
    {"baslik": "İlk bilgisayar 'bug'ı gerçek bir böcekti",
     "metin": "1947'de Harvard Mark II bilgisayarı arıza yapınca mühendisler bir rölenin içinde sıkışmış bir güve buldu. "
              "Güveyi deftere yapıştırıp 'gerçek bir bug (böcek) vakası' yazdılar. Grace Hopper bu hikâyeyi çok anlatarak ünlü yaptı.",
     "konu": "Grace Hopper"},
    {"baslik": "İlk programcı bir kadındı",
     "metin": "Ada Lovelace 1843'te, henüz yapılmamış Analitik Makine için Bernoulli sayılarını hesaplayan bir yöntem yazdı. "
              "Bu, tarihteki ilk bilgisayar programı kabul edilir.",
     "konu": "Ada Lovelace"},
    {"baslik": "'Yapay zekâ' adı 1956'da kondu",
     "metin": "'Artificial intelligence' terimini John McCarthy, 1956 yazında yapılan Dartmouth çalıştayı için kullandı. "
              "Bu çalıştay yapay zekânın bir bilim dalı olarak doğuşu sayılır.",
     "konu": "Yapay zekâ"},
    {"baslik": "Makine düşünebilir mi?",
     "metin": "Alan Turing 1950'de bu soruyu sordu ve bir test önerdi: Bir insan, yazışarak konuştuğu karşı tarafın makine mi "
              "insan mı olduğunu ayırt edemiyorsa makine testi geçmiş sayılır. Bugün buna Turing testi diyoruz.",
     "konu": "Turing testi"},
    {"baslik": "Bilgisayar dünya şampiyonunu yendi",
     "metin": "1997'de IBM'in Deep Blue bilgisayarı, dünya satranç şampiyonu Garri Kasparov'u altı oyunluk bir maçta yendi. "
              "Bir bilgisayar ilk kez klasik kurallarla oynanan bir maçta dünya şampiyonunu yenmiş oldu.",
     "konu": "Deep Blue"},
    {"baslik": "Go oyununda tarihî zafer",
     "metin": "Go, satrançtan çok daha fazla olası hamle içerir. 2016'da DeepMind'ın AlphaGo programı dünyanın en iyi "
              "oyuncularından Lee Sedol'u 4-1 yendi. Programın 37. hamlesi uzmanları bile şaşırttı.",
     "konu": "AlphaGo"},
    {"baslik": "İlk sohbet robotu 1966'da yapıldı",
     "metin": "Joseph Weizenbaum'un yazdığı ELIZA, bir psikoterapisti taklit ediyordu. Sadece basit kalıplarla cevap vermesine "
              "rağmen bazı kullanıcılar onun gerçekten anladığına inandı.",
     "konu": "ELIZA"},
    {"baslik": "Ay'a giden bilgisayar telefonundan zayıftı",
     "metin": "Apollo 11'i Ay'a götüren rehberlik bilgisayarının yaklaşık 4 KB çalışma belleği (RAM) vardı. "
              "Bugün cebindeki telefonun belleği bunun milyonlarca katı.",
     "konu": "Apollo Rehberlik Bilgisayarı"},
    {"baslik": "@ işaretini e-postaya o koydu",
     "metin": "Ray Tomlinson 1971'de ARPANET üzerinde iki bilgisayar arasında ilk e-postayı gönderdi. "
              "Kullanıcı adını bilgisayar adından ayırmak için klavyede pek kullanılmayan @ işaretini seçti.",
     "konu": "Ray Tomlinson"},
    {"baslik": "İlk web sitesi hâlâ açık",
     "metin": "Tim Berners-Lee, CERN'de World Wide Web'i icat etti ve ilk web sitesi 1991'de yayına girdi. "
              "O sayfanın kopyası bugün de info.cern.ch adresinde ziyaret edilebiliyor.",
     "konu": "World Wide Web"},
    {"baslik": "27 tonluk bilgisayar",
     "metin": "1945'te tamamlanan ENIAC yaklaşık 27 ton ağırlığındaydı ve 17 binden fazla vakum tüpü kullanıyordu. "
              "Koca bir odayı kaplıyordu.",
     "konu": "ENIAC"},
    {"baslik": "Moore yasası",
     "metin": "Intel'in kurucularından Gordon Moore 1965'te, bir çipteki transistör sayısının düzenli olarak katlanacağını öngördü. "
              "'Yaklaşık iki yılda bir iki katına çıkar' tahmini onlarca yıl boyunca tuttu.",
     "konu": "Moore yasası"},
    {"baslik": "Python'un adı yılandan gelmiyor",
     "metin": "Guido van Rossum dile bu adı, sevdiği İngiliz komedi grubu Monty Python'dan esinlenerek verdi. "
              "İlk sürüm 1991'de yayımlandı.",
     "konu": "Python (programlama dili)"},
    {"baslik": "Java'nın ilk adı 'Oak'tı",
     "metin": "Java dili ilk geliştirildiğinde, James Gosling'in ofisinin önündeki meşe ağacından dolayı Oak (meşe) adını taşıyordu. "
              "Bu isim başka bir şirkette kullanıldığı için Java adı seçildi.",
     "konu": "Java (programlama dili)"},
    {"baslik": "Linux bir 'hobi' olarak başladı",
     "metin": "Linus Torvalds 1991'de yazdığı mesajda yeni işletim sisteminin 'sadece bir hobi' olduğunu, büyük ve profesyonel "
              "olmayacağını söyledi. Bugün Linux sunucuların ve Android telefonların temelinde çalışıyor.",
     "konu": "Linux"},
    {"baslik": "QWERTY klavye daktilo için tasarlandı",
     "metin": "Bugün kullandığımız QWERTY düzeni, 1870'lerde Christopher Sholes'un daktiloları için geliştirildi. "
              "Bilgisayarlar geldiğinde insanlar alıştığı düzeni bırakmak istemedi.",
     "konu": "QWERTY"},
    {"baslik": "İlk cep telefonu görüşmesi",
     "metin": "Motorola mühendisi Martin Cooper 1973'te New York'ta yürürken elde taşınan bir telefonla ilk aramayı yaptı. "
              "O telefon yaklaşık 1 kilogram ağırlığındaydı.",
     "konu": "Cep telefonu"},
    {"baslik": "CAPTCHA aslında bir Turing testi",
     "metin": "CAPTCHA'nın açılımı 'bilgisayarlarla insanları ayırt eden tamamen otomatik açık Turing testi'dir. "
              "reCAPTCHA bir dönem kullanıcıların çözdüğü kelimelerle eski kitapların dijitalleşmesine yardım etti.",
     "konu": "CAPTCHA"},
    {"baslik": "Bluetooth bir kralın lakabı",
     "metin": "Bluetooth, 10. yüzyılda Danimarka ve Norveç'i birleştiren Kral Harald 'Blåtand' (Mavi Diş) adını taşıyor. "
              "Logosu da onun baş harfleri H ve B'nin eski rün harfleriyle yazılışından oluşuyor.",
     "konu": "Bluetooth"},
    {"baslik": "Yapay sinir ağları 1958'de başladı",
     "metin": "Frank Rosenblatt'ın geliştirdiği Perceptron, örneklerden öğrenebilen ilk yapay sinir ağı modellerinden biriydi. "
              "Bugünkü derin öğrenme modellerinin atası sayılır.",
     "konu": "Perceptron"},
    {"baslik": "'Makine öğrenmesi' dama oynarken doğdu",
     "metin": "Arthur Samuel 1959'da kendi kendine oynayarak gelişen bir dama programı yaptı ve bu alana 'machine learning' adını verdi.",
     "konu": "Makine öğrenmesi"},
    {"baslik": "GPS, Einstein olmadan çalışmazdı",
     "metin": "GPS uydularındaki saatler görelilik etkileri yüzünden yerdeki saatlere göre günde yaklaşık 38 mikrosaniye hızlı işler. "
              "Bu düzeltme yapılmasaydı konum hatası her gün kilometrelerce büyürdü.",
     "konu": "Küresel Konumlama Sistemi"},
    {"baslik": "İlk fare tahtadan yapıldı",
     "metin": "Douglas Engelbart'ın 1960'larda geliştirdiği ilk bilgisayar faresi, tahta bir kutu ve iki tekerlekten oluşuyordu. "
              "1968'deki ünlü sunumu 'bütün demoların anası' diye anılır.",
     "konu": "Fare (bilgisayar)"},
    {"baslik": "2038 problemi",
     "metin": "Birçok sistem zamanı 1 Ocak 1970'ten beri geçen saniye olarak 32 bitlik bir sayıda tutar. "
              "Bu sayı 19 Ocak 2038'de taşacak. Yeni sistemler bu yüzden 64 bit kullanıyor.",
     "konu": "2038 problemi"},
    {"baslik": "İlk emojiler 176 taneydi",
     "metin": "Shigetaka Kurita 1999'da Japon operatör NTT Docomo için 12x12 piksellik 176 emoji tasarladı. "
              "Bu ilk set bugün New York'taki Modern Sanat Müzesi'nin (MoMA) koleksiyonunda.",
     "konu": "Emoji"},
    {"baslik": "Derin öğrenme patlaması 2012'de başladı",
     "metin": "AlexNet adlı derin sinir ağı, 2012'deki ImageNet görüntü tanıma yarışmasını rakiplerine büyük fark atarak kazandı. "
              "Bu sonuçtan sonra derin öğrenme yapay zekânın merkezine yerleşti.",
     "konu": "Derin öğrenme"},
    {"baslik": "Türkiye'nin ilk bilgisayarı",
     "metin": "Türkiye'ye gelen ilk bilgisayar, 1960'ta Karayolları Genel Müdürlüğü'nde kurulan IBM 650'ydi. "
              "Yol projelerinin hesaplarında kullanıldı.",
     "konu": "IBM 650"},
    {"baslik": "Spam'in adı bir komedi skecinden",
     "metin": "İstenmeyen e-postalara 'spam' denmesi, Monty Python'ın her cümlede 'Spam' (bir konserve et markası) kelimesinin "
              "tekrarlandığı skecinden geliyor.",
     "konu": "Spam (elektronik)"},
    {"baslik": "Tetris bir Sovyet bilgisayarında doğdu",
     "metin": "Aleksey Pajitnov 1984'te Moskova'da çalıştığı araştırma merkezinde Elektronika 60 bilgisayarı için Tetris'i yazdı. "
              "Oyun daha sonra bütün dünyaya yayıldı.",
     "konu": "Tetris"},
    {"baslik": "'Robot' kelimesi bir tiyatro oyunundan",
     "metin": "Robot kelimesi ilk kez Karel Čapek'in 1920 tarihli R.U.R. oyununda kullanıldı. "
              "Çekçe 'robota' kelimesi zorunlu çalışma anlamına geliyor.",
     "konu": "Robot"},
    {"baslik": "Robotiğin üç yasası",
     "metin": "Bilimkurgu yazarı Isaac Asimov 1942'de robotların uyması gereken üç yasa yazdı. "
              "İlki şuydu: Bir robot bir insana zarar veremez. Bu yasalar bugün yapay zekâ etiği tartışmalarında hâlâ anılıyor.",
     "konu": "Robotiğin üç yasası"},
    {"baslik": "Wi-Fi'ın arkasında radyo astronomisi var",
     "metin": "Kablosuz ağlarda yansımalardan kaynaklanan bozulmayı çözen önemli bir patent, Avustralya'nın CSIRO kurumundaki "
              "radyo astronomi kökenli araştırmacılardan geldi.",
     "konu": "Wi-Fi"},
]


# İçerik ajanının her hafta eklediği yeni bilgiler bu dosyada (GitHub'dan git pull ile gelir).
EK_DOSYA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icerik", "bilgiler.json")


def tum_bilgiler():
    """Elle yazdığımız liste + ajanın eklediği bilgiler. Dosyayı her seferinde okuyoruz,
    böylece yeni bilgi gelince siteyi yeniden başlatmaya gerek kalmıyor."""
    try:
        with open(EK_DOSYA, encoding="utf-8") as f:
            ekler = [b for b in json.load(f) if b.get("baslik") and b.get("metin")]
    except (OSError, ValueError):
        ekler = []
    return BILGILER + ekler


def gunun_bilgisi():
    """Bugünün bilgisini döndürür. toordinal() tarihi bir sayıya çevirir (her gün 1 artar);
    % (mod) ile listenin sonuna gelince başa döneriz."""
    liste = tum_bilgiler()
    return liste[datetime.date.today().toordinal() % len(liste)]
