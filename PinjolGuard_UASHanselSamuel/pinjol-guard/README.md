# PinjolGuard

Aplikasi pengecek legalitas dan risiko pinjol (versi revisi, mobile-first, bahasa Indonesia dan Inggris).
Cek nama terhadap daftar penyelenggara berizin OJK (termasuk deteksi nama tiruan dan saran saat mengetik), cek nomor telepon, klasifikasi pesan
penagihan ilegal, penilaian risiko izin aplikasi, dan kalkulator biaya riil. Semua berjalan OFFLINE, tanpa API key.

## Menjalankan

    pip install -r requirements.txt
    python app.py

Buka http://127.0.0.1:5000. Windows PowerShell: `pip install -r requirements.txt; python app.py`

**Mencoba di HP** (HP dan laptop di Wi-Fi yang sama): jalankan `HOST=0.0.0.0 python app.py`
(PowerShell: `$env:HOST="0.0.0.0"; python app.py`), lalu buka `http://IP-LAPTOP:5000` dari HP.

## Alur pengguna

1. Kunjungan pertama: panduan 5 slide (Lanjut, Kembali, **Lewati semua**). Bisa diputar ulang lewat tab Panduan.
2. Daftar (wajib centang Kebijakan Privasi), lalu masuk.
3. **Beranda** dengan tombol besar "Mulai Analisis" di tengah.
4. Halaman Analisis: 5 bagian, tiap bagian punya popup Contoh. Tenor memakai satuan **Hari** atau **Bulan** yang dipilih pengguna.
5. Tab Tepercaya: kriteria pinjol tepercaya dan daftar penyelenggara berizin.
6. Keluar: teks merah di header, ada popup konfirmasi. Pilihan bahasa ID/EN ada di ujung kanan header.

## Aturan tenor (hari atau bulan)

| Satuan | Skema | Bunga |
|---|---|---|
| Hari | Dibayar sekali di akhir | % per hari (ada denda dan hari terlambat) |
| Bulan | Cicilan bulanan | % flat per bulan |

Peringatan muncul bila angka terlihat tidak wajar, misalnya 90 + Bulan ("angka 90 lazim untuk hari") atau 90 + Hari
("sekitar 3 bulan"). Aturan ada di `calculator.peringatan_tenor` dan dicerminkan di `static/app.js`. Ini heuristik
aplikasi, bukan ketentuan regulasi.

## Data penyelenggara berizin (data OJK asli)

`data/penyelenggara_berizin.csv` berisi **94 penyelenggara LPBBTI berizin per 31 Juli 2026**, disalin dari lampiran
PDF resmi "Direktori Layanan Pendanaan Bersama Berbasis Teknologi Informasi Juli 2026" di ojk.go.id
(87 konvensional, 7 syariah). Kolom: `nama` (PT), `aplikasi`, `jenis`, `nomor_izin`, `tanggal_izin`, `website`,
`telepon`, `tanggal_data`, `sumber`.

- Nama PT dan nama aplikasi sama-sama dikenali (mengetik "Kredit Pintar" atau "PT Kredit Pintar Indonesia" sama saja).
- **Direktori OJK tidak memuat nomor telepon**, jadi kolom `telepon` sengaja kosong dan tidak diisi dari sumber lain.
  Hasil analisis menampilkan situs web dan nomor izin sebagai kontak resmi, dan mengarahkan ke OJK 157 untuk verifikasi.
  Kalau kamu punya nomor resmi dari sumber yang bisa kamu rujuk, isi di kolom `telepon` (lebih dari satu dipisah `|`)
  dan fitur cek nomor otomatis aktif untuk pinjol itu.
- Nama PT nomor 16 tertulis "PT Mekar InvestamaTeknologi" (tanpa spasi) persis seperti di PDF OJK. Dibiarkan apa adanya
  supaya mudah dicocokkan dengan sumber. Perbaiki di `tools/buat_csv_ojk.py` bila perlu.
- **Memperbarui tiap bulan:** OJK menerbitkan direktori baru tiap bulan. Ganti isi `DATA` dan `TANGGAL_DATA` di
  `tools/buat_csv_ojk.py` dengan direktori terbaru, lalu jalankan `python tools/buat_csv_ojk.py`. Skrip memeriksa jumlah
  baris dan keunikan nomor izin. Ubah angka 94 di skrip itu dan di `tests/test_app.py` (TestDataOjk) bila jumlahnya berubah.
- Catat tanggal data di bab metodologi skripsi, karena daftar ini bisa berubah (izin dicabut atau ditambah).

## Saran otomatis saat mengetik

Kolom cari di tab Tepercaya dan kolom nama di halaman Analisis menampilkan saran dari daftar OJK sambil mengetik
(awalan huruf, kata di tengah nama, nama PT, dan toleran salah ketik mulai 4 huruf). Operasi pencarian ada di
`legality.saran`, dilayani endpoint `/saran?q=...`, dan komponennya ada di `static/app.js`. Bisa dipakai dengan
keyboard (panah atas/bawah, Enter, Escape) maupun sentuhan.

## Yang masih perlu kamu kerjakan

1. Dataset pesan SINTETIS (dari templat). Tulis sebagai keterbatasan di laporan. `python evaluate.py` masih
   mencetak metrik sebelum dan sesudah (halaman Metrik di aplikasi sudah dihapus sesuai revisi).
2. Kebijakan Privasi (`templates/privasi.html`, teks di `i18n.py` kunci `pv.*`): sesuaikan dan minta ditinjau.
   Isi kontak pengelola lewat variabel lingkungan `PINJOLGUARD_CONTACT`. Ubah `PRIVACY_UPDATED` di `app.py` bila teks berubah.
3. Saat dipasang di server publik, pasang HTTPS dan set `SESSION_COOKIE_SECURE=True`.

## Rujukan regulasi yang dipakai di aplikasi (sudah dicek di ojk.go.id)

- POJK 40 Tahun 2024 tentang LPBBTI (berlaku 27 Desember 2024).
- SEOJK 19/SEOJK.06/2025: penyelenggara hanya dapat mengakses kamera, lokasi, dan mikrofon pada gawai pengguna.
- Kontak OJK 157, WhatsApp 081 157 157 157.
- UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi.

## Terjemahan

Semua teks ada di `i18n.py` dengan format `"kunci": ("Indonesia", "English")`. Tes memastikan tidak ada kunci
yang hilang dan placeholder `{...}` sama di kedua bahasa. Ingin tombol keluar bertuliskan "Logout" di versi Indonesia?
Ubah kunci `nav.keluar`.

## Uji otomatis

    python -m pytest -v

85 uji: kalkulator, tenor, legalitas, integritas data OJK (94 baris), saran otomatis, nomor telepon, klasifikasi pesan, skor risiko, terjemahan, panduan awal,
beranda, popup, privasi, login, CSRF, pembatasan login, XSS, CSP (tanpa script/style inline), dan memastikan isi pesan,
nomor telepon, dan angka biaya tidak disimpan.

## Struktur

| File | Fungsi |
|---|---|
| app.py | Rute Flask: panduan, daftar, masuk, beranda, analisis, riwayat, tepercaya, privasi, bahasa |
| i18n.py | Semua teks ID/EN, format angka, galat yang bisa diterjemahkan |
| calculator.py | Biaya riil, bunga efektif (EAR), IRR cicilan, peringatan tenor |
| legality.py | Cek nama (PT dan aplikasi), nomor telepon, dan saran otomatis terhadap CSV daftar resmi |
| tools/buat_csv_ojk.py | Menyusun CSV dari Direktori LPBBTI OJK |
| messages.py, permissions.py, risk.py | Klasifikasi pesan, skor izin, skor gabungan |
| db.py, security.py | SQLite dan pembatasan percobaan login |
| templates/, static/ | Tampilan, `style.css` (mobile-first), `app.js`, `logo.svg` |
| tests/ | Uji otomatis |
