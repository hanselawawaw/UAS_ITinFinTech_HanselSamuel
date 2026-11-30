/* PinjolGuard: JavaScript sederhana tanpa library. File eksternal karena CSP melarang script inline. */
document.documentElement.classList.add("js");

document.addEventListener("DOMContentLoaded", function () {
  /* ---------- popup (dialog) ---------- */
  function bukaDialog(d) {
    if (!d) return;
    if (typeof d.showModal === "function") d.showModal();
    else d.setAttribute("open", "");
  }
  function tutupDialog(d) {
    if (!d) return;
    if (typeof d.close === "function") d.close();
    else d.removeAttribute("open");
  }
  document.querySelectorAll("[data-open]").forEach(function (el) {
    el.addEventListener("click", function () { bukaDialog(document.getElementById(el.dataset.open)); });
  });
  document.querySelectorAll("[data-close]").forEach(function (el) {
    el.addEventListener("click", function () { tutupDialog(el.closest("dialog")); });
  });
  document.querySelectorAll("dialog").forEach(function (d) {
    d.addEventListener("click", function (e) { if (e.target === d) tutupDialog(d); }); /* klik area gelap menutup */
  });

  /* ---------- panduan awal (slide) ---------- */
  var slides = Array.prototype.slice.call(document.querySelectorAll(".slide"));
  if (slides.length) {
    var dots = Array.prototype.slice.call(document.querySelectorAll(".dot"));
    var btnNext = document.getElementById("onb-next");
    var btnBack = document.getElementById("onb-back");
    var nav = document.getElementById("onb-nav");
    var boxAkhir = document.getElementById("onb-final");
    var idx = 0;
    var tampil = function (i) {
      idx = Math.max(0, Math.min(slides.length - 1, i));
      slides.forEach(function (s, n) { s.classList.toggle("active", n === idx); });
      dots.forEach(function (d, n) { d.classList.toggle("on", n === idx); });
      var akhir = idx === slides.length - 1;
      if (btnBack) btnBack.hidden = idx === 0;
      if (btnNext) btnNext.hidden = akhir;
      if (boxAkhir) boxAkhir.hidden = !akhir;
    };
    if (btnNext) btnNext.addEventListener("click", function () { tampil(idx + 1); });
    if (btnBack) btnBack.addEventListener("click", function () { tampil(idx - 1); });
    dots.forEach(function (d, n) { d.addEventListener("click", function () { tampil(n); }); });
    document.addEventListener("keydown", function (e) {
      if (e.key === "ArrowRight") tampil(idx + 1);
      if (e.key === "ArrowLeft") tampil(idx - 1);
    });
    var x0 = null; /* geser jari kiri/kanan di HP */
    var area = document.querySelector(".slides");
    if (area) {
      area.addEventListener("touchstart", function (e) { x0 = e.changedTouches[0].clientX; }, { passive: true });
      area.addEventListener("touchend", function (e) {
        if (x0 === null) return;
        var dx = e.changedTouches[0].clientX - x0;
        if (Math.abs(dx) > 50) tampil(idx + (dx < 0 ? 1 : -1));
        x0 = null;
      }, { passive: true });
    }
    tampil(0);
  }

  /* ---------- form biaya: satuan tenor ---------- */
  var satuan = document.getElementById("satuan");
  if (satuan) {
    var tenor = document.getElementById("tenor");
    var hint = document.getElementById("tenor-hint");
    var HARI_LAZIM = [7, 10, 14, 15, 21, 30, 45, 60, 90]; /* sama dengan calculator.HARI_LAZIM di server */
    var koma = document.documentElement.lang === "id"; /* 7.5 menjadi 7,5 di bahasa Indonesia */
    var isi = function (tpl, vars) {
      return tpl.replace(/\{(\w+)\}/g, function (_, k) {
        var v = String(vars[k]);
        return koma ? v.replace(".", ",") : v;
      });
    };
    var ganti = function () {
      var s = satuan.value;
      document.querySelectorAll(".only-hari").forEach(function (el) { el.hidden = s === "bulan"; });
      var lb = document.getElementById("label-bunga");
      if (lb) lb.textContent = s === "hari" ? lb.dataset.hari : s === "bulan" ? lb.dataset.bulan : lb.dataset.none;
    };
    var cek = function () {
      if (!hint) return;
      var n = parseInt(tenor.value, 10), s = satuan.value, d = hint.dataset, pesan = [];
      if (!isNaN(n) && n > 0) {
        if (s === "hari") {
          if (n > 180) pesan.push(isi(d.hariPanjang, { n: n, bulan: (Math.round(n / 3) / 10).toString() }));
          else if (n >= 60 && n % 30 === 0) pesan.push(isi(d.hariKeBulan, { n: n, bulan: n / 30 }));
        } else if (s === "bulan") {
          if (n >= 10 && HARI_LAZIM.indexOf(n) !== -1) pesan.push(isi(d.bulanKeHari, { n: n }));
          if (n > 36) pesan.push(isi(d.bulanPanjang, { n: n, tahun: (Math.round(n / 1.2) / 10).toString() }));
        }
      }
      hint.textContent = pesan.join(" ");
      hint.hidden = pesan.length === 0;
    };
    satuan.addEventListener("change", function () { ganti(); cek(); });
    tenor.addEventListener("input", cek);
    ganti();
    cek();
  }

  /* ---------- hasil analisis: gulir otomatis ke kartu hasil (berguna di HP) ---------- */
  var hasil = document.getElementById("hasil") || document.querySelector(".flash.error");
  if (hasil && typeof hasil.scrollIntoView === "function") {
    hasil.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  /* ---------- saran otomatis saat mengetik (nama pinjol berizin) ---------- */
  document.querySelectorAll("input[data-saran]").forEach(function (inp) {
    var box = document.createElement("ul");
    box.className = "saran"; box.setAttribute("role", "listbox"); box.hidden = true;
    inp.parentNode.appendChild(box);
    inp.setAttribute("role", "combobox"); inp.setAttribute("aria-autocomplete", "list");
    var data = [], aktif = -1, timer = null, nomor = 0;
    var tutup = function () { box.hidden = true; aktif = -1; inp.setAttribute("aria-expanded", "false"); };
    var tandai = function () {
      Array.prototype.forEach.call(box.children, function (li, i) { li.classList.toggle("on", i === aktif); });
    };
    var pilih = function (i) {
      var d = data[i]; if (!d) return;
      inp.value = d.aplikasi || d.nama;
      tutup();
      inp.dataset.lewati = "1"; /* set SEBELUM dispatch: abaikan satu event input ini agar saran tidak muncul lagi */
      inp.dispatchEvent(new Event("input", { bubbles: true }));
    };
    var sorot = function (teks, q) { /* cetak tebal bagian yang cocok dengan ketikan, tanpa innerHTML */
      var frag = document.createDocumentFragment(), i = teks.toLowerCase().indexOf(q.toLowerCase());
      if (!q || i < 0) { frag.appendChild(document.createTextNode(teks)); return frag; }
      frag.appendChild(document.createTextNode(teks.slice(0, i)));
      var b = document.createElement("b"); b.textContent = teks.slice(i, i + q.length); frag.appendChild(b);
      frag.appendChild(document.createTextNode(teks.slice(i + q.length)));
      return frag;
    };
    var gambar = function (q) {
      box.textContent = "";
      data.forEach(function (d, i) {
        var li = document.createElement("li"); li.setAttribute("role", "option");
        var utama = document.createElement("span"); utama.appendChild(sorot(d.aplikasi || d.nama, q));
        li.appendChild(utama);
        if (d.aplikasi) { var kecil = document.createElement("small"); kecil.textContent = d.nama + " \u00b7 " + d.jenis; li.appendChild(kecil); }
        li.addEventListener("mousedown", function (e) { e.preventDefault(); pilih(i); }); /* mousedown agar tidak kalah dengan blur */
        box.appendChild(li);
      });
      box.hidden = data.length === 0; aktif = -1;
      inp.setAttribute("aria-expanded", box.hidden ? "false" : "true");
    };
    inp.addEventListener("input", function () {
      if (inp.dataset.lewati) { delete inp.dataset.lewati; return; }
      var q = inp.value.trim();
      clearTimeout(timer);
      if (!q) { data = []; tutup(); return; }
      timer = setTimeout(function () {
        var saya = ++nomor;
        fetch("/saran?q=" + encodeURIComponent(q), { headers: { Accept: "application/json" } })
          .then(function (r) { return r.json(); })
          .then(function (hasil) { if (saya === nomor) { data = hasil; gambar(q); } })
          .catch(function () { tutup(); });
      }, 120);
    });
    inp.addEventListener("keydown", function (e) {
      if (box.hidden) return;
      if (e.key === "ArrowDown") { e.preventDefault(); aktif = (aktif + 1) % data.length; tandai(); }
      else if (e.key === "ArrowUp") { e.preventDefault(); aktif = (aktif - 1 + data.length) % data.length; tandai(); }
      else if (e.key === "Enter" && aktif >= 0) { e.preventDefault(); pilih(aktif); }
      else if (e.key === "Escape") { tutup(); }
    });
    inp.addEventListener("blur", function () { setTimeout(tutup, 150); });
    inp.addEventListener("focus", function () { if (data.length && inp.value.trim()) { box.hidden = false; } });
  });

  /* ---------- daftar pinjol tepercaya: pencarian ---------- */
  var cari = document.getElementById("cari");
  if (cari) {
    var item = Array.prototype.slice.call(document.querySelectorAll(".lender"));
    var kosong = document.getElementById("cari-kosong");
    cari.addEventListener("input", function () {
      var q = cari.value.trim().toLowerCase(), ada = 0;
      item.forEach(function (el) {
        var cocok = !q || el.dataset.nama.indexOf(q) !== -1;
        el.hidden = !cocok;
        if (cocok) ada++;
      });
      if (kosong) kosong.hidden = ada > 0;
    });
  }
});
