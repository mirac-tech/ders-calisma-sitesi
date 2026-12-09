// ÖzetLab ortak JavaScript'i: quiz, flashcard, soru-cevap, konfeti, parçacıklar.
// Hem index.html hem konu.html bu dosyayı kullanır.
// ---------- Giriş animasyonu: her öğe biraz daha geç gelsin (sırayla) ----------
document.querySelectorAll(".giris").forEach(function (oge, i) {
  oge.style.animationDelay = (i * 0.12) + "s";
});

// ---------- Flashcard: tıklayınca dön, ilk açılışta konfeti patlat ----------
document.querySelectorAll(".flashcard").forEach(function (kart) {
  kart.addEventListener("click", function (e) {
    kart.classList.toggle("dondu");
    if (kart.classList.contains("dondu")) {
      konfetiPatlat(e.clientX, e.clientY);
    }
  });
});

// ---------- Eğilen kartlar: fare nerede ise o yöne eğil ----------
document.querySelectorAll(".egilen").forEach(function (kart) {
  kart.addEventListener("mousemove", function (e) {
    var r = kart.getBoundingClientRect();
    var x = (e.clientX - r.left) / r.width - 0.5;
    var y = (e.clientY - r.top) / r.height - 0.5;
    kart.style.transform = "perspective(900px) rotateY(" + (x * 8) + "deg) rotateX(" + (-y * 8) + "deg)";
  });
  kart.addEventListener("mouseleave", function () { kart.style.transform = ""; });
});

// ---------- Quiz ----------
// SORULAR listesi sayfanın kendisinde (HTML'de) tanımlanır, çünkü Python'dan gelir.
//
// İki çeşit quiz var:
//  1) PRATİK (PDF / konu dokümanı): soruların cevabı sayfada var, kontrolü burada yaparız. Puan yok.
//  2) YARIŞMA / DÜELLO: cevap sayfada YOK (hile yapılmasın diye). Seçilen şıkkı sunucuya
//     göndeririz, doğru mu ve kaç puan kazandığımızı sunucu söyler.
// Sayfa isterse QUIZ_AYAR ile ayarları değiştirir:
//   { cevapAdresi: "/cevapla", baslaAdresi: "/soru_basla", sureli: true, tekrarYok: false }
var AYAR = Object.assign({ cevapAdresi: "/cevapla", baslaAdresi: "/soru_basla", sureli: false, tekrarYok: false },
                         typeof QUIZ_AYAR !== "undefined" ? QUIZ_AYAR : {});
var tur = [];          // bu turda sorulacak sorular
var sira = 0;          // şu an kaçıncı sorudayız
var dogruSayisi = 0;
var yanlislar = [];    // yanlış yapılan sorular (sonra tekrar sorulacak)
var turPuani = 0;      // bu turda kazanılan puan (yarışma modunda)
var sayac = null;      // süreli modun geri sayımı (setInterval)

function quizBaslat(liste) {
  tur = liste.slice();              // listenin kopyası
  tur.sort(function () { return Math.random() - 0.5; });   // karıştır
  sira = 0; dogruSayisi = 0; yanlislar = []; turPuani = 0;
  soruGoster();
}

function skoruGuncelle() {
  document.getElementById("quiz-skor").innerHTML = "✅ " + dogruSayisi + " &nbsp; ❌ " + yanlislar.length +
    (turPuani ? " &nbsp; ⭐ " + turPuani : "");
  document.getElementById("quiz-ilerleme").style.width = (sira / tur.length * 100) + "%";
}

function soruGoster() {
  skoruGuncelle();
  if (sira >= tur.length) { sonucGoster(); return; }
  var s = tur[sira];
  var alan = document.getElementById("quiz-alan");
  alan.innerHTML = "";

  var baslik = document.createElement("div");
  baslik.className = "ipucu mb-1";
  baslik.textContent = "Soru " + (sira + 1) + " / " + tur.length +
    (s.cevap === undefined && s.puan ? "  ·  ⭐ " + s.puan + " puan" : "");
  alan.appendChild(baslik);

  // Süreli mod: geri sayım çubuğu
  if (AYAR.sureli) {
    var cubuk = document.createElement("div");
    cubuk.className = "sure-cubugu";
    cubuk.innerHTML = '<div id="sure-dolgu"></div><span id="sure-yazi"></span>';
    alan.appendChild(cubuk);
  }

  var soru = document.createElement("div");
  soru.className = "quiz-soru";
  soru.textContent = s.soru;        // textContent: metni güvenli şekilde yazar
  alan.appendChild(soru);

  s.secenekler.forEach(function (secenek) {
    var btn = document.createElement("button");
    btn.className = "sik";
    btn.textContent = secenek;
    btn.onclick = function (e) { cevapla(btn, secenek, s, e.clientX, e.clientY); };
    alan.appendChild(btn);
  });

  if (AYAR.sureli) sureyiBaslat(s);
}

function sureyiBaslat(s) {
  // Sunucuya "soru başladı" deriz; süreyi sunucu ölçer, biz sadece gösteririz
  if (s.id) postJson(AYAR.baslaAdresi, { soru_id: s.id });
  var toplam = 20, kalan = toplam;
  sureyiCiz(kalan, toplam);
  clearInterval(sayac);
  sayac = setInterval(function () {
    kalan -= 0.1;
    sureyiCiz(kalan, toplam);
    if (kalan <= 0) {               // süre bitti: boş cevap = yanlış
      clearInterval(sayac);
      cevapla(null, "", s, innerWidth / 2, innerHeight / 2);
    }
  }, 100);
}

function sureyiCiz(kalan, toplam) {
  var dolgu = document.getElementById("sure-dolgu");
  if (!dolgu) return;
  dolgu.style.width = Math.max(0, kalan / toplam * 100) + "%";
  dolgu.style.background = kalan > 10 ? "#38ef7d" : kalan > 5 ? "#ffd200" : "#ff3d6e";
  document.getElementById("sure-yazi").textContent = "⏱️ " + Math.max(0, Math.ceil(kalan)) + " sn";
}

function postJson(adres, veri) {
  return fetch(adres, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(veri)
  }).then(function (c) { return c.json(); });
}

function cevapla(btn, secilen, s, x, y) {
  clearInterval(sayac);
  // Bütün şıkları kilitle (iki kez tıklanmasın)
  document.querySelectorAll("#quiz-alan .sik").forEach(function (b) { b.disabled = true; });

  if (s.cevap !== undefined) {
    // PRATİK: cevap elimizde, hemen göster
    sonucuIsle(btn, secilen, s, { dogru: secilen === s.cevap, cevap: s.cevap }, x, y);
  } else {
    // YARIŞMA: sunucuya sor
    postJson(AYAR.cevapAdresi, { soru_id: s.id, secilen: secilen })
      .then(function (veri) { sonucuIsle(btn, secilen, s, veri, x, y); });
  }
}

function sonucuIsle(btn, secilen, s, veri, x, y) {
  if (veri.kilitli) {                 // yarışma sorusu + giriş yok: cevabı göstermiyoruz
    document.getElementById("quiz-alan").innerHTML =
      '<div class="text-center py-3"><p>Yarışma sorularını çözmek için giriş yapmalısın 🔐</p>' +
      '<a class="btn btn-primary" href="/giris">Giriş yap</a></div>';
    return;
  }
  document.querySelectorAll("#quiz-alan .sik").forEach(function (b) {
    if (b.textContent === veri.cevap) b.classList.add("dogru");
  });
  if (veri.dogru) {
    dogruSayisi++;
    konfetiPatlat(x, y);
  } else {
    if (btn) btn.classList.add("yanlis");
    yanlislar.push(s);              // tekrar sormak için sakla
  }
  puanGoster(veri, x, y);
  sira++;
  skoruGuncelle();

  var ileri = document.createElement("button");
  ileri.className = "btn btn-primary mt-2";
  ileri.textContent = sira < tur.length ? "Sonraki soru ➜" : "Sonucu gör";
  ileri.onclick = soruGoster;
  document.getElementById("quiz-alan").appendChild(ileri);
}

// ---------- Puan balonları ----------
var girisUyarisiGosterildi = false;
function puanGoster(veri, x, y) {
  if (veri.giris_yok) {
    if (!girisUyarisiGosterildi) {
      girisUyarisiGosterildi = true;
      puanBalonu(x, y, "Puan için giriş yap 🔐", "#ff0");
    }
    return;
  }
  if (veri.kazanilan > 0) {
    turPuani += veri.kazanilan;
    puanBalonu(x, y, "+" + veri.kazanilan + " puan" + (veri.bonus ? " (⚡ +" + veri.bonus + " hız)" : "") + " ⭐", "#38ef7d");
  } else if (veri.dogru && veri.ilk_deneme === false) {
    puanBalonu(x, y, "Bu soruyu daha önce çözdün", "#0ff");
  }
}

// Tıklanan yerden yukarı uçup kaybolan yazı ("+20 puan")
function puanBalonu(x, y, yazi, renk) {
  var b = document.createElement("div");
  b.className = "puan-balonu";
  b.textContent = yazi;
  b.style.left = x + "px";
  b.style.top = y + "px";
  b.style.color = renk;
  document.body.appendChild(b);
  b.animate([
    { transform: "translate(-50%, 0) scale(0.8)", opacity: 1 },
    { transform: "translate(-50%, -90px) scale(1.2)", opacity: 0 }
  ], { duration: 1600, easing: "ease-out" });
  setTimeout(function () { b.remove(); }, 1600);
}

function sonucGoster() {
  var alan = document.getElementById("quiz-alan");
  var yuzde = Math.round(dogruSayisi / tur.length * 100);
  alan.innerHTML =
    '<div class="text-center py-3">' +
    '<div style="font-size:3rem">' + (yuzde === 100 ? "🏆" : yuzde >= 50 ? "👏" : "💪") + '</div>' +
    '<h3 class="logo" style="font-size:2rem">' + dogruSayisi + " / " + tur.length + " doğru</h3>" +
    (turPuani ? '<p class="skor" style="font-size:1.3rem">⭐ Bu turda ' + turPuani + " puan kazandın!</p>" : "") +
    (AYAR.tekrarYok ? "" : '<p>' + (yanlislar.length ? yanlislar.length + " soruyu yanlış yaptın. Onları tekrar çözelim mi?" : "Hepsi doğru, harika!") + "</p>") +
    '<div id="sonuc-butonlar" class="d-flex gap-2 justify-content-center"></div></div>';

  var butonlar = document.getElementById("sonuc-butonlar");
  if (yanlislar.length && !AYAR.tekrarYok) {
    var tekrar = document.createElement("button");
    tekrar.className = "btn btn-primary";
    tekrar.textContent = "🔁 Yanlışları tekrar sor (" + yanlislar.length + ")";
    var eskiYanlislar = yanlislar;
    tekrar.onclick = function () { quizBaslat(eskiYanlislar); };
    butonlar.appendChild(tekrar);
  }
  if (AYAR.tekrarYok) { if (AYAR.bitince) AYAR.bitince(); return; }
  var bastan = document.createElement("button");
  bastan.className = "btn btn-neon";
  bastan.textContent = "Baştan başla";
  bastan.onclick = function () { quizBaslat(SORULAR); };
  butonlar.appendChild(bastan);
  if (yuzde === 100) konfetiPatlat(innerWidth / 2, innerHeight / 2);
}

if (SORULAR.length && AYAR.otomatik !== false) quizBaslat(SORULAR);   // otomatik: false ise sayfa kendisi başlatır

// ---------- Soru-cevap ----------
// Sayfa yenilenmeden soruyu sunucuya (/sor) gönderiyoruz: buna "fetch" denir.
var soruFormu = document.getElementById("soru-formu");
if (soruFormu) {
  soruFormu.addEventListener("submit", function (e) {
    e.preventDefault();                       // formun sayfayı yenilemesini engelle
    var soru = document.getElementById("soru-kutusu").value;
    var alan = document.getElementById("cevap-alan");
    alan.textContent = "Aranıyor...";
    fetch("/sor", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ soru: soru })
    })
      .then(function (cevap) { return cevap.json(); })
      .then(function (veri) {
        alan.innerHTML = "";
        if (veri.hata) { alan.textContent = veri.hata; return; }
        if (!veri.cevaplar.length) { alan.textContent = "Bu soruyla ilgili bir bölüm bulamadım 😕"; return; }
        // Sorudaki kelimelerin ilk 5 harfini bul, paragrafta bunlarla başlayan kelimeleri vurgula
        var kokler = soru.toLocaleLowerCase("tr").match(/[a-zçğıöşü]{4,}/g) || [];
        kokler = kokler.map(function (k) { return k.slice(0, 5); });
        veri.cevaplar.forEach(function (c, i) {
          var kart = document.createElement("div");
          kart.className = "cevap-kart";
          var baslik = document.createElement("div");
          baslik.className = "ipucu mt-0 mb-1";
          baslik.textContent = (i === 0 ? "🎯 En alakalı bölüm" : "Diğer ilgili bölüm") + " · benzerlik %" + c.puan;
          kart.appendChild(baslik);
          c.paragraf.split(/(\s+)/).forEach(function (kelime) {
            var kucuk = kelime.toLocaleLowerCase("tr");
            var vurgula = kokler.some(function (k) { return kucuk.startsWith(k); });
            var parca = document.createElement(vurgula ? "mark" : "span");
            parca.textContent = kelime;
            kart.appendChild(parca);
          });
          alan.appendChild(kart);
        });
      });
  });
}

// ---------- Konfeti ----------
function konfetiPatlat(x, y) {
  var renkler = ["#0ff", "#f0f", "#ff0", "#0f0", "#f80", "#fff"];
  for (var i = 0; i < 40; i++) {
    var p = document.createElement("div");
    p.className = "konfeti";
    p.style.background = renkler[i % renkler.length];
    p.style.left = x + "px";
    p.style.top = y + "px";
    document.body.appendChild(p);
    var aci = Math.random() * Math.PI * 2;
    var hiz = 100 + Math.random() * 200;
    p.animate([
      { transform: "translate(0,0) rotate(0deg)", opacity: 1 },
      { transform: "translate(" + Math.cos(aci) * hiz + "px," + (Math.sin(aci) * hiz + 250) + "px) rotate(" + (Math.random() * 720) + "deg)", opacity: 0 }
    ], { duration: 1200 + Math.random() * 600, easing: "cubic-bezier(.2,.8,.4,1)" });
    setTimeout(function (el) { el.remove(); }, 1900, p);
  }
}

// ---------- Uçuşan parçacıklar (fareye yakın olanlar birbirine çizgiyle bağlanır) ----------
var tuval = document.getElementById("parcaciklar");
var ctx = tuval.getContext("2d");
var noktalar = [];
var fare = { x: -1000, y: -1000 };

function boyutla() { tuval.width = innerWidth; tuval.height = innerHeight; }
boyutla();
addEventListener("resize", boyutla);
addEventListener("mousemove", function (e) { fare.x = e.clientX; fare.y = e.clientY; });

for (var i = 0; i < 80; i++) {
  noktalar.push({
    x: Math.random() * innerWidth, y: Math.random() * innerHeight,
    vx: (Math.random() - 0.5) * 0.6, vy: (Math.random() - 0.5) * 0.6
  });
}

function ciz() {
  ctx.clearRect(0, 0, tuval.width, tuval.height);
  noktalar.forEach(function (n) {
    n.x += n.vx; n.y += n.vy;
    if (n.x < 0 || n.x > tuval.width)  n.vx *= -1;
    if (n.y < 0 || n.y > tuval.height) n.vy *= -1;

    var dx = n.x - fare.x, dy = n.y - fare.y;
    var uzaklik = Math.sqrt(dx * dx + dy * dy);
    if (uzaklik < 150) {                 // fareye yakınsa çizgi çek
      ctx.strokeStyle = "rgba(0,255,255," + (1 - uzaklik / 150) + ")";
      ctx.beginPath(); ctx.moveTo(n.x, n.y); ctx.lineTo(fare.x, fare.y); ctx.stroke();
    }
    ctx.fillStyle = "rgba(255,255,255,0.7)";
    ctx.beginPath(); ctx.arc(n.x, n.y, 2, 0, Math.PI * 2); ctx.fill();
  });
  requestAnimationFrame(ciz);
}
ciz();
