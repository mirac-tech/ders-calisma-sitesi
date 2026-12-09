"""Rozetler (başarı rozetleri).

Rozetleri veritabanına kaydetmiyoruz: kullanıcının istatistiklerine bakıp
her seferinde "bu şartı sağlıyor mu?" diye hesaplıyoruz. Böylece şart
değişirse ya da yeni rozet eklenirse herkes için otomatik güncellenir.

Her rozetin bir "sart" fonksiyonu var. lambda, tek satırlık isimsiz fonksiyondur:
  lambda i: i["cozulen"] >= 10      (Java'da:  i -> i.get("cozulen") >= 10)
"""

ROZETLER = [
    {"ikon": "🐣", "ad": "İlk adım",       "aciklama": "İlk sorunu çöz",                   "sart": lambda i: i["cozulen"] >= 1},
    {"ikon": "🔟", "ad": "Onluk",          "aciklama": "10 soru çöz",                      "sart": lambda i: i["cozulen"] >= 10},
    {"ikon": "📝", "ad": "Soru avcısı",    "aciklama": "50 soru çöz",                      "sart": lambda i: i["cozulen"] >= 50},
    {"ikon": "💯", "ad": "Yüzlük",         "aciklama": "100 puana ulaş",                   "sart": lambda i: i["puan"] >= 100},
    {"ikon": "🚀", "ad": "Roket",          "aciklama": "500 puana ulaş",                   "sart": lambda i: i["puan"] >= 500},
    {"ikon": "🏅", "ad": "Usta",           "aciklama": "1000 puana ulaş",                  "sart": lambda i: i["puan"] >= 1000},
    {"ikon": "🎯", "ad": "Keskin nişancı", "aciklama": "En az 20 soruda %90 başarı",       "sart": lambda i: i["cozulen"] >= 20 and i["basari"] >= 90},
    {"ikon": "⚡", "ad": "Şimşek",         "aciklama": "Süreli modda hız bonusu kazan",    "sart": lambda i: i["hizli"] >= 1},
    {"ikon": "🌩️", "ad": "Fırtına",        "aciklama": "25 soruda hız bonusu kazan",       "sart": lambda i: i["hizli"] >= 25},
    {"ikon": "📚", "ad": "Kitap kurdu",    "aciklama": "5 farklı konu çalış",              "sart": lambda i: i["konu_sayisi"] >= 5},
    {"ikon": "⚔️", "ad": "Düellocu",       "aciklama": "Bir düello kazan",                 "sart": lambda i: i.get("duello_galibiyet", 0) >= 1},
    {"ikon": "💬", "ad": "Sohbetçi",       "aciklama": "Forumda 5 mesaj yaz",              "sart": lambda i: i.get("forum_mesaj", 0) >= 5},
    {"ikon": "👑", "ad": "Lider",          "aciklama": "Skor tablosunda 1. ol",            "sart": lambda i: i["sira"] == 1 and i["puan"] > 0},
]


def rozetleri_hesapla(istatistik):
    """Her rozet için kazanılıp kazanılmadığını döndürür:
    [{"ikon": "🐣", "ad": "İlk adım", "aciklama": "...", "kazanildi": True}, ...]"""
    return [
        {"ikon": r["ikon"], "ad": r["ad"], "aciklama": r["aciklama"], "kazanildi": r["sart"](istatistik)}
        for r in ROZETLER
    ]
