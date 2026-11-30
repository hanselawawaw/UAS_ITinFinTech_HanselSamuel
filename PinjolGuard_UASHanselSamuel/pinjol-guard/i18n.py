"""Terjemahan Indonesia/Inggris, format angka per bahasa, dan PesanError (galat yang bisa diterjemahkan).

Cara tambah teks: tambah satu baris di S dengan format  "kunci": ("teks Indonesia", "English text").
Placeholder {nama} harus sama persis di kedua bahasa (dicek oleh tests/test_app.py).
"""
LANGS = ("id", "en")
DEFAULT_LANG = "id"


def _lang():
    try:
        from flask import g, has_request_context
        if has_request_context():
            return g.get("lang", DEFAULT_LANG)
    except Exception:  # pragma: no cover
        pass
    return DEFAULT_LANG


def _swap(s, lang):
    """Format Inggris (1,234.5) diubah ke format Indonesia (1.234,5) bila perlu."""
    return s.replace(",", "#").replace(".", ",").replace("#", ".") if lang == "id" else s


def fmt_num(n, lang=None):
    lang = lang or _lang()
    n = float(n)
    s = f"{n:,.0f}" if n.is_integer() else f"{n:,.2f}"
    return _swap(s, lang)


def fmt_rp(n, lang=None):
    return "Rp " + fmt_num(n, lang)


def fmt_pct(x, lang=None):
    lang = lang or _lang()
    return _swap(f"{x:,.1f}", lang) + "%"


class PesanError(ValueError):
    """ValueError dengan kunci terjemahan. Dipakai agar pesan galat ikut berganti bahasa."""

    def __init__(self, key, **params):
        super().__init__(key)
        self.key, self.params = key, params


def pesan_error(e, lang=None):
    return t(e.key, lang, **e.params) if isinstance(e, PesanError) else str(e)


def _prep(kw, lang):
    out = {}
    for k, v in kw.items():
        if k == "izin_keys":
            out["izin"] = ", ".join(t("izin." + x, lang) for x in v)
        elif k == "label_key":
            out["label"] = t("label." + v, lang)
        elif k == "field":
            out[k] = t("f." + v, lang)
        elif k.startswith("rp_"):
            out[k] = fmt_rp(v, lang)
        elif k.startswith("pct_"):
            out[k] = fmt_pct(v, lang)
        elif k.startswith("n_"):
            out[k] = fmt_num(v, lang)
        elif isinstance(v, float):
            out[k] = _swap(f"{v:g}", lang)  # 7.5 menjadi 7,5 pada bahasa Indonesia
        else:
            out[k] = v
    return out


def t(key, lang=None, **kw):
    lang = lang or _lang()
    pair = S.get(key)
    if pair is None:
        return key
    txt = pair[0] if lang == "id" else pair[1]
    return txt.format(**_prep(kw, lang)) if kw else txt


S = {
    # ---------- umum ----------
    "lang.label": ("Bahasa", "Language"),
    "common.batal": ("Batal", "Cancel"),
    "common.tutup": ("Tutup", "Close"),
    "common.kembali": ("Kembali", "Back"),
    "nav.beranda": ("Beranda", "Home"),
    "nav.analisis": ("Analisis", "Analyze"),
    "nav.tepercaya": ("Tepercaya", "Trusted"),
    "nav.riwayat": ("Riwayat", "History"),
    "nav.panduan": ("Panduan", "Guide"),
    "nav.masuk": ("Masuk", "Log in"),
    "nav.daftar": ("Daftar", "Sign up"),
    "nav.keluar": ("Keluar", "Logout"),
    "nav.privasi": ("Kebijakan Privasi", "Privacy Policy"),
        "nav.kontak": ("Hubungi Kami", "Contact Us"),
    "kontak.pesan": ("Halo, saya ingin bertanya tentang PinjolGuard.", "Hello, I would like to ask about PinjolGuard."),
    "foot.disclaimer": (
        "Alat bantu edukasi. Hasil adalah indikasi risiko, bukan putusan hukum. Verifikasi selalu ke sumber resmi OJK.",
        "Educational tool. Results are risk indications, not legal rulings. Always verify with official OJK sources."),
    "logout.judul": ("Keluar dari akun?", "Log out of your account?"),
    "logout.isi": (
        "Kamu perlu masuk lagi untuk memakai PinjolGuard. Riwayat analisismu tetap tersimpan.",
        "You will need to log in again to use PinjolGuard. Your analysis history stays saved."),
    "logout.ya": ("Ya, keluar", "Yes, log out"),

    # ---------- panduan awal (onboarding) ----------
    "onb.skip": ("Lewati semua", "Skip all"),
    "onb.next": ("Lanjut", "Next"),
    "onb.back": ("Kembali", "Back"),
    "onb.dot": ("Ke langkah {i}", "Go to step {i}"),
    "onb.s1.t": ("Selamat datang di PinjolGuard", "Welcome to PinjolGuard"),
    "onb.s1.b": (
        "Teman cek sebelum kamu meminjam. PinjolGuard membantu menilai apakah sebuah pinjol relatif aman, perlu "
        "hati-hati, atau sebaiknya dihindari. Cukup beberapa menit.",
        "Your check-up buddy before you borrow. PinjolGuard helps you judge whether an online lender looks "
        "relatively safe, needs caution, or should be avoided. It only takes a few minutes."),
    "onb.s2.t": ("Cek izinnya dulu", "Check the license first"),
    "onb.s2.b": (
        "Ketik nama pinjol, lalu kami cocokkan dengan daftar penyelenggara berizin OJK. Nama yang mirip tetapi tidak "
        "sama persis akan ditandai sebagai kemungkinan peniruan.",
        "Type the lender name and we match it against the list of OJK-licensed operators. A name that looks similar "
        "but is not identical is flagged as possible impersonation."),
    "onb.s3.t": ("Kenali pesan dan izin berbahaya", "Spot risky messages and permissions"),
    "onb.s3.b": (
        "Tempel pesan penagihan yang kamu terima untuk dicek apakah mengandung ancaman. Kami juga menilai izin "
        "aplikasi, misalnya akses kontak dan galeri yang tidak seharusnya diminta.",
        "Paste a collection message you received and we check it for threats. We also rate the app permissions, "
        "such as contact and gallery access that should not be requested."),
    "onb.s4.t": ("Hitung biaya yang sebenarnya", "Work out the real cost"),
    "onb.s4.b": (
        "Masukkan pokok, tenor, bunga, dan biaya admin. Kamu akan melihat dana yang benar-benar diterima, total yang "
        "harus dibayar, dan bunga efektif per tahun.",
        "Enter the principal, tenor, interest, and admin fee. You will see the money you actually receive, the total "
        "you must repay, and the effective yearly interest."),
    "onb.s5.t": ("Datamu tetap aman", "Your data stays safe"),
    "onb.s5.b": (
        "Isi pesan dan nomor telepon yang kamu ketik tidak disimpan. Yang tersimpan hanya ringkasan skor di "
        "riwayatmu. Hasil adalah indikasi risiko, bukan putusan hukum.",
        "The message text and phone number you type are not stored. Only a score summary is kept in your history. "
        "Results are risk indications, not legal rulings."),
    "onb.daftar": ("Daftar sekarang", "Sign up now"),
    "onb.punya_akun": ("Sudah punya akun?", "Already have an account?"),
    "onb.ke_beranda": ("Ke Beranda", "Go to Home"),

    # ---------- beranda ----------
    "home.halo": ("Halo, {nama}!", "Hi, {nama}!"),
    "home.sub": ("Mau cek pinjol apa hari ini?", "Which lender do you want to check today?"),
    "home.cta": ("Mulai Analisis", "Start Analysis"),
    "home.cta_sub": ("Gratis. Hasil muncul dalam hitungan detik.", "Free. Results in seconds."),
    "home.cara": ("Cara pakai", "How it works"),
    "home.s1.t": ("Isi data yang kamu punya", "Fill in what you have"),
    "home.s1.b": ("Nama pinjol, pesan, izin, atau biaya. Cukup salah satu.",
                  "Lender name, message, permissions, or costs. Just one is enough."),
    "home.s2.t": ("Tekan tombol Analisis", "Tap the Analyze button"),
    "home.s2.b": ("Kami hitung skor risiko dari 0 sampai 100.", "We calculate a risk score from 0 to 100."),
    "home.s3.t": ("Baca hasil dan rekomendasi", "Read the result and advice"),
    "home.s3.b": ("Ikuti sarannya: relatif aman, hati-hati, atau hindari.",
                  "Follow the advice: relatively safe, be careful, or avoid."),
    "home.contoh": ("Belum punya data? Coba contoh:", "No data yet? Try an example:"),
    "home.link_tepercaya": ("Lihat pinjol tepercaya", "See trusted lenders"),
    "home.link_panduan": ("Putar ulang panduan", "Replay the guide"),
    "home.link_ojk": ("Cek status izin lewat OJK 157", "Check license status via OJK 157"),

    # ---------- analisis (form) ----------
    "an.judul": ("Analisis risiko pinjol", "Loan app risk analysis"),
    "an.intro": ("Isi bagian yang kamu punya. Minimal satu bagian, tidak harus semuanya.",
                 "Fill in the parts you have. At least one is needed, not all of them."),
    "an.contoh": ("Coba contoh:", "Try an example:"),
    "an.ex_ilegal": ("pinjol mencurigakan", "suspicious lender"),
    "an.ex_legal": ("pinjol terdaftar", "registered lender"),
    "an.info": ("Contoh", "Examples"),
    "an.info_hasil": ("Cara baca skor", "How to read"),
    "an.s1.t": ("Nama pinjol", "Lender name"),
    "an.s1.l": ("Nama penyelenggara atau aplikasi", "Operator or app name"),
    "an.s1.ph": ("Contoh: Kredit Pintar", "Example: Kredit Pintar"),
    "an.s1.saran": ("Mulai mengetik, saran dari daftar OJK akan muncul.", "Start typing and suggestions from the OJK list will appear."),
    "an.s2.t": ("Nomor telepon pinjol (opsional)", "Lender phone number (optional)"),
    "an.s2.l": ("Nomor yang menghubungimu atau tertera di aplikasi",
                "Number that contacted you or is shown in the app"),
    "an.s2.ph": ("Contoh: 0812 3456 7890", "Example: 0812 3456 7890"),
    "an.s3.t": ("Pesan yang kamu terima", "Message you received"),
    "an.s3.l": ("Tempel pesan SMS atau WhatsApp", "Paste the SMS or WhatsApp message"),
    "an.s4.t": ("Izin yang diminta aplikasi", "Permissions the app asks for"),
    "an.s5.t": ("Biaya pinjaman", "Loan cost"),
    "an.s5.sub": ("Kosongkan semua kolom di bagian ini bila tidak ingin menghitung biaya.",
                  "Leave this whole section empty if you do not want to calculate costs."),
    "an.pokok": ("Pokok pinjaman (Rp)", "Loan principal (Rp)"),
    "an.tenor": ("Tenor", "Tenor"),
    "an.satuan": ("Satuan tenor", "Tenor unit"),
    "an.satuan.pilih": ("Pilih satuan", "Choose unit"),
    "an.satuan.hari": ("Hari", "Days"),
    "an.satuan.bulan": ("Bulan", "Months"),
    "an.tenor.hint": (
        "Hari: dibayar sekali di akhir, bunga per hari. Bulan: dicicil tiap bulan, bunga flat per bulan.",
        "Days: repaid once at the end, daily interest. Months: paid in monthly installments, flat monthly interest."),
    "an.bunga.none": ("Bunga (% per hari atau % flat per bulan, ikut satuan tenor)",
                      "Interest (% per day or flat % per month, follows the tenor unit)"),
    "an.bunga.hari": ("Bunga (% per hari)", "Interest (% per day)"),
    "an.bunga.bulan": ("Bunga flat (% per bulan)", "Flat interest (% per month)"),
    "an.admin": ("Biaya admin (% dipotong di muka)", "Admin fee (% deducted upfront)"),
    "an.denda": ("Denda (% per hari)", "Late penalty (% per day)"),
    "an.hari_telat": ("Hari terlambat", "Days late"),
    "an.submit": ("Analisis sekarang", "Analyze now"),

    # ---------- popup contoh di halaman analisis ----------
    "info.nama.t": ("Cara mengisi nama pinjol", "How to fill in the lender name"),
    "info.nama.b1": (
        "Tulis nama aplikasi atau perusahaan persis seperti di Play Store, App Store, atau surat perjanjian pinjaman.",
        "Write the app or company name exactly as shown in the Play Store, App Store, or the loan agreement."),
    "info.nama.ex": ("Contoh: Kredit Pintar atau PT Kredit Pintar Indonesia", "Example: Kredit Pintar or PT Kredit Pintar Indonesia"),
    "info.nama.b2": (
        "Nama aplikasi maupun nama PT sama-sama bisa dipakai, dan awalan PT tidak berpengaruh. Saran dari daftar "
        "OJK muncul saat kamu mengetik. Nama yang mirip tetapi tidak sama persis akan ditandai sebagai kemungkinan "
        "peniruan.",
        "Either the app name or the company name works, and the PT prefix does not matter. Suggestions from the OJK "
        "list appear as you type. A name that is similar but not identical is flagged as possible impersonation."),
    "info.telp.t": ("Cara mengisi nomor telepon", "How to fill in the phone number"),
    "info.telp.b1": (
        "Isi nomor yang menghubungimu atau yang tertera di aplikasi. Format bebas, boleh dengan spasi, tanda hubung, "
        "atau awalan +62.",
        "Enter the number that contacted you or is shown in the app. Any format works, with spaces, dashes, or a "
        "+62 prefix."),
    "info.telp.ex": ("Contoh: 0812 3456 7890 atau +62 812-3456-7890", "Example: 0812 3456 7890 or +62 812-3456-7890"),
    "info.telp.b2": (
        "Nomor itu dibandingkan dengan nomor kontak resmi pinjol terdaftar bila datanya tersedia. Direktori OJK "
        "memuat situs web dan nomor izin, belum tentu nomor telepon. Hasilnya hanya peringatan tambahan dan tidak "
        "mengubah skor. Nomormu tidak disimpan.",
        "The number is compared with the registered lender's official contact number when available. The OJK "
        "directory lists the website and license number, not necessarily a phone number. The result is an extra "
        "warning only and does not change the score. Your number is not stored."),
    "info.pesan.t": ("Cara mengisi pesan", "How to fill in the message"),
    "info.pesan.b1": ("Tempel isi pesan SMS atau WhatsApp penagihan atau penawaran yang kamu terima.",
                      "Paste the text of the collection or offer SMS or WhatsApp message you received."),
    "info.pesan.ex1": ("Contoh pesan mencurigakan:", "Suspicious message example:"),
    "info.pesan.ex1b": (
        "Segera lunasi hutangmu atau foto KTP kamu kami sebarkan ke semua kontak di HP kamu.",
        "Pay your debt right away or we will spread your ID photo to every contact on your phone."),
    "info.pesan.ex2": ("Contoh pesan wajar:", "Normal message example:"),
    "info.pesan.ex2b": (
        "Pengingat: cicilan Anda jatuh tempo pada 25 November. Silakan bayar melalui virtual account resmi di aplikasi.",
        "Reminder: your installment is due on 25 November. Please pay through the official virtual account in the app."),
    "info.pesan.b2": ("Isi pesanmu tidak pernah disimpan.", "The text of your message is never stored."),
    "info.izin.t": ("Cara mengisi izin", "How to fill in permissions"),
    "info.izin.b1": (
        "Centang izin yang diminta aplikasi saat dipasang. Lihat di pengaturan HP bagian izin aplikasi bila ragu.",
        "Tick the permissions the app asks for when installed. Check the app permissions in your phone settings if "
        "unsure."),
    "info.izin.b2": (
        "Kontak, galeri, dan SMS paling berisiko karena sering disalahgunakan untuk menagih dan mengancam. Menurut "
        "SEOJK 19/SEOJK.06/2025, penyelenggara berizin hanya dapat mengakses kamera, lokasi, dan mikrofon.",
        "Contacts, gallery, and SMS are the riskiest because they are often abused for harassing collection. Under "
        "SEOJK 19/SEOJK.06/2025, licensed operators may only access the camera, location, and microphone."),
    "info.biaya.t": ("Cara mengisi biaya pinjaman", "How to fill in loan costs"),
    "info.biaya.b1": (
        "Aplikasi tidak bisa menebak apakah tenor yang kamu ketik dalam hari atau bulan, jadi kamu yang memilih "
        "satuannya. Pilih Hari bila dilunasi sekali di akhir dengan bunga per hari. Pilih Bulan bila dicicil tiap "
        "bulan dengan bunga flat per bulan.",
        "The app cannot guess whether the tenor you typed is in days or months, so you choose the unit. Choose Days "
        "if it is repaid once at the end with daily interest. Choose Months if it is paid in monthly installments "
        "with flat monthly interest."),
    "info.biaya.exA": ("Contoh A (Hari)", "Example A (Days)"),
    "info.biaya.exAb": (
        "Pokok 3.000.000, tenor 14 Hari, bunga 0,8% per hari, admin 20%. Hasilnya: dana yang kamu terima hanya "
        "Rp 2.400.000, tetapi setelah 14 hari kamu membayar Rp 3.336.000.",
        "Principal 3,000,000, tenor 14 Days, interest 0.8% per day, admin 20%. Result: you only receive "
        "Rp 2,400,000, yet after 14 days you pay Rp 3,336,000."),
    "info.biaya.exB": ("Contoh B (Bulan)", "Example B (Months)"),
    "info.biaya.exBb": (
        "Pokok 3.000.000, tenor 6 Bulan, bunga flat 1,5% per bulan, admin 2%. Hasilnya: dana diterima "
        "Rp 2.940.000, cicilan Rp 545.000 per bulan, total dibayar Rp 3.270.000.",
        "Principal 3,000,000, tenor 6 Months, flat interest 1.5% per month, admin 2%. Result: you receive "
        "Rp 2,940,000, pay Rp 545,000 per month, total repaid Rp 3,270,000."),
    "info.biaya.b2": (
        "Denda dan hari terlambat hanya muncul untuk satuan Hari. Angka yang kamu masukkan tidak disimpan.",
        "Penalty and days late only appear for the Days unit. The figures you enter are not stored."),
    "info.hasil.t": ("Cara membaca skor", "How to read the score"),
    "info.hasil.b1": (
        "Skor 0 sampai 29 berarti Rendah, 30 sampai 59 Sedang, dan 60 sampai 100 Tinggi. Pinjol yang tidak ada di "
        "daftar OJK otomatis mendapat skor minimal 70.",
        "A score of 0 to 29 means Low, 30 to 59 Medium, and 60 to 100 High. A lender that is not on the OJK list "
        "automatically gets at least 70."),
    "info.hasil.b2": (
        "Bobot skor: legalitas 35%, pesan 25%, izin 20%, biaya 20%. Bobot dan ambang ini heuristik aplikasi, bukan "
        "ketentuan regulasi.",
        "Score weights: legality 35%, message 25%, permissions 20%, cost 20%. These weights and thresholds are the "
        "app's own heuristics, not regulatory rules."),

    # ---------- hasil ----------
    "res.skor": ("Skor risiko", "Risk score"),
    "res.rek": ("Rekomendasi:", "Advice:"),
    "res.alasan": ("Alasan", "Reasons"),
    "res.komp": ("Komponen", "Component"),
    "res.komp_skor": ("Skor (0-100)", "Score (0-100)"),
    "res.lg": ("Legalitas", "Legality"),
    "res.lg_status": ("Status:", "Status:"),
    "res.lg_cocok": ("Cocok dengan: {cocok} (kemiripan {pct_k})", "Matches: {cocok} (similarity {pct_k})"),
    "res.lg_tgl": ("Data per tanggal {tgl}.", "Data as of {tgl}."),
    "res.demo": ("Daftar yang dipakai adalah DATA DEMO. Ganti dengan data resmi OJK (lihat README).",
                 "The list in use is DEMO DATA. Replace it with official OJK data (see README)."),
    "res.kontak": ("Kontak resmi:", "Official contact:"),
    "res.situs": ("Situs:", "Website:"),
    "res.izin_no": ("Surat izin OJK {no}, tanggal {tgl}.", "OJK license {no}, dated {tgl}."),
    "res.kontak_kosong": (
        "Nomor telepon tidak tercantum di direktori OJK. Bandingkan dengan situs resminya atau hubungi OJK 157.",
        "No phone number is listed in the OJK directory. Compare with the official website or call OJK 157."),
    "res.telp": ("Nomor telepon", "Phone number"),
    "res.pesan": ("Pesan", "Message"),
    "res.pesan_model": ("Model: {label} ({n_p}% ilegal).", "Model: {label} ({n_p}% illegal)."),
    "res.pesan_model0": ("Model: {label}.", "Model: {label}."),
    "res.pesan_istilah": ("Istilah yang paling berpengaruh: {x}.", "Most influential terms: {x}."),
    "res.pesan_pemicu": ("Kata pemicu aturan keyword: {x}.", "Keyword rule triggers: {x}."),
    "res.pesan_tersimpan": ("Isi pesanmu tidak disimpan.", "Your message text is not stored."),
    "res.izin": ("Izin", "Permissions"),
    "res.izin_bobot": ("{nama} (bobot risiko {b})", "{nama} (risk weight {b})"),
    "res.biaya": ("Biaya riil", "Real cost"),
    "res.skema_hari": ("Skema: dibayar sekali di akhir, tenor {n} hari", "Scheme: repaid once at the end, tenor {n} days"),
    "res.skema_bulan": ("Skema: cicilan bulanan bunga flat, tenor {n} bulan",
                        "Scheme: monthly installments with flat interest, tenor {n} months"),
    "res.b.pokok": ("Pokok pinjaman", "Principal"),
    "res.b.diterima": ("Dana yang benar-benar diterima", "Money actually received"),
    "res.b.bunga": ("Bunga", "Interest"),
    "res.b.admin": ("Biaya admin", "Admin fee"),
    "res.b.denda": ("Denda", "Penalty"),
    "res.b.cicilan": ("Cicilan per bulan", "Installment per month"),
    "res.b.total": ("Total dibayar", "Total repaid"),
    "res.b.riil": ("Biaya riil (total dibayar dikurangi dana diterima)", "Real cost (total repaid minus money received)"),
    "res.b.riil_v": ("{rp_x} ({pct_p} dari dana diterima)", "{rp_x} ({pct_p} of money received)"),
    "res.b.iklan": ("Biaya yang biasa diiklankan (hanya bunga)", "Cost usually advertised (interest only)"),
    "res.b.selisih": ("Selisih tersembunyi", "Hidden difference"),
    "res.b.flat": ("Bunga flat disetahunkan", "Flat interest per year"),
    "res.b.ear": ("Bunga efektif per tahun", "Effective interest per year"),
    "res.waktu": ("Waktu analisis: {s} detik.", "Analysis time: {s} seconds."),
    "res.lapor": (
        "Merasa jadi korban atau ragu dengan sebuah pinjol? Hubungi OJK lewat telepon 157 atau WhatsApp 081 157 157 157.",
        "Feel like a victim or unsure about a lender? Contact OJK by phone at 157 or WhatsApp 081 157 157 157."),
    "res.lapor_telp": ("Telepon 157", "Call 157"),
    "res.lapor_wa": ("WhatsApp OJK", "OJK WhatsApp"),

    # ---------- label / istilah ----------
    "tingkat.Rendah": ("Rendah", "Low"),
    "tingkat.Sedang": ("Sedang", "Medium"),
    "tingkat.Tinggi": ("Tinggi", "High"),
    "rek.Rendah": (
        "Relatif aman. Tetap baca perjanjian dan cocokkan nama aplikasi persis dengan daftar resmi.",
        "Relatively safe. Still read the agreement and match the app name exactly with the official list."),
    "rek.Sedang": (
        "Hati-hati. Verifikasi dulu izin dan biaya sebelum mengajukan, dan jangan berikan izin yang tidak perlu.",
        "Be careful. Verify the license and costs before applying, and do not grant unnecessary permissions."),
    "rek.Tinggi": (
        "Hindari. Jangan kirim data pribadi, OTP, atau uang muka. Laporkan bila perlu ke kanal pengaduan resmi.",
        "Avoid it. Do not send personal data, OTPs, or advance payments. Report it through official channels if needed."),
    "komp.legalitas": ("Legalitas", "Legality"),
    "komp.pesan": ("Pesan", "Message"),
    "komp.izin": ("Izin", "Permissions"),
    "komp.biaya": ("Biaya", "Cost"),
    "label.ilegal": ("ilegal", "illegal"),
    "label.wajar": ("wajar", "normal"),
    "label.tidak_yakin": ("tidak yakin", "uncertain"),
    "status.terdaftar": ("Terdaftar", "Registered"),
    "status.mirip": ("Mirip nama terdaftar, waspada peniruan", "Similar to a registered name, beware of impersonation"),
    "status.tidak_ditemukan": ("Tidak ditemukan di daftar berizin", "Not found in the licensed list"),
    "status.kosong": ("Tidak diisi", "Not provided"),
    "izin.kontak": ("Kontak / buku telepon", "Contacts / phonebook"),
    "izin.galeri": ("Galeri foto dan file", "Photo gallery and files"),
    "izin.sms": ("Pesan SMS", "SMS messages"),
    "izin.riwayat_telepon": ("Riwayat panggilan", "Call history"),
    "izin.lokasi": ("Lokasi", "Location"),
    "izin.mikrofon": ("Mikrofon", "Microphone"),
    "izin.kamera": ("Kamera (wajar untuk selfie e-KYC)", "Camera (normal for e-KYC selfie)"),
    "tp.cocok": ("Nomor ini cocok dengan kontak resmi di data.", "This number matches the official contact in the data."),
    "tp.beda": (
        "Nomor ini TIDAK sama dengan kontak resmi di data. Waspada, verifikasi lewat kontak resmi atau OJK 157.",
        "This number does NOT match the official contact in the data. Be careful, verify through the official "
        "contact or OJK 157."),
    "tp.tanpa_data": ("Pinjol ini terdaftar, tetapi direktori OJK tidak memuat nomor telepon, jadi nomor ini belum bisa dicocokkan. Verifikasi lewat OJK 157.",
                      "This lender is registered, but the OJK directory lists no phone number, so this number cannot be matched yet. Verify via OJK 157."),
    "tp.tidak_terdaftar": ("Nomor tidak bisa diverifikasi karena pinjolnya tidak terdaftar.",
                           "The number cannot be verified because the lender is not registered."),
    "tp.tanpa_nama": ("Isi nama pinjol juga agar nomor ini bisa dibandingkan.",
                      "Also fill in the lender name so this number can be compared."),

    # ---------- alasan hasil analisis ----------
    "r.terdaftar": ("Nama terdaftar sebagai '{cocok}' (data tanggal {tgl}).",
                    "Name is registered as '{cocok}' (data as of {tgl})."),
    "r.mirip": ("Nama mirip '{cocok}' tetapi tidak sama persis: kemungkinan peniruan nama.",
                "Name is similar to '{cocok}' but not identical: possible impersonation."),
    "r.tidak_ditemukan": ("Nama tidak ditemukan di daftar penyelenggara berizin.",
                          "Name was not found in the list of licensed operators."),
    "r.pesan_pendek": ("Pesan terlalu pendek atau tidak dikenali, sehingga tidak dinilai.",
                       "The message is too short or not recognized, so it was not scored."),
    "r.pesan": ("Pesan terindikasi {label} (probabilitas ilegal {n_p}%).", "Message flagged as {label} (illegal probability {n_p}%)."),
    "r.izin": ("Izin sensitif diminta: {izin}.", "Sensitive permissions requested: {izin}."),
    "r.biaya": (
        "Biaya riil {rp_riil} (bunga efektif sekitar {pct_ear} per tahun), selisih {rp_selisih} dari biaya yang diiklankan.",
        "Real cost {rp_riil} (effective interest about {pct_ear} per year), a difference of {rp_selisih} from the "
        "advertised cost."),
    "r.telp_cocok": ("Nomor telepon cocok dengan kontak resmi.", "Phone number matches the official contact."),
    "r.telp_beda": ("Nomor telepon berbeda dari kontak resmi ({resmi}). Hanya peringatan, skor tidak berubah.",
                    "Phone number differs from the official contact ({resmi}). Warning only, the score is unchanged."),
    "r.telp_tanpa_data": ("Nomor telepon belum bisa dicocokkan karena direktori OJK tidak memuat nomor telepon.",
                          "The phone number could not be matched because the OJK directory lists no phone numbers."),
    "r.telp_tidak_terdaftar": ("Nomor telepon tidak bisa diverifikasi karena pinjol tidak terdaftar.",
                               "The phone number cannot be verified because the lender is not registered."),
    "r.telp_tanpa_nama": ("Nomor telepon tidak bisa dibandingkan karena nama pinjol kosong.",
                          "The phone number cannot be compared because the lender name is empty."),

    # ---------- nama kolom untuk pesan galat ----------
    "f.pokok": ("Pokok pinjaman", "Principal"),
    "f.tenor": ("Tenor", "Tenor"),
    "f.bunga": ("Bunga", "Interest"),
    "f.admin": ("Biaya admin", "Admin fee"),
    "f.denda": ("Denda", "Penalty"),
    "f.hari_telat": ("Hari keterlambatan", "Days late"),
    "f.tenor_hari": ("Tenor (hari)", "Tenor (days)"),
    "f.tenor_bulan": ("Tenor (bulan)", "Tenor (months)"),
    "f.bunga_hari": ("Bunga per hari (%)", "Interest per day (%)"),
    "f.bunga_bulan": ("Bunga flat per bulan (%)", "Flat interest per month (%)"),
    "f.admin_pct": ("Biaya admin (%)", "Admin fee (%)"),
    "f.denda_pct": ("Denda per hari (%)", "Penalty per day (%)"),

    # ---------- galat ----------
    "err.rupiah": ("{field} harus berupa angka (contoh: 3.000.000).", "{field} must be a number (example: 3,000,000)."),
    "err.persen": ("{field} harus berupa angka (contoh: 0,8).", "{field} must be a number (example: 0.8)."),
    "err.int": ("{field} harus berupa bilangan bulat.", "{field} must be a whole number."),
    "err.range": ("{field} harus antara {n_min} dan {n_max}.", "{field} must be between {n_min} and {n_max}."),
    "err.satuan": ("Pilih satuan tenor: Hari atau Bulan.", "Choose the tenor unit: Days or Months."),
    "err.biaya_kurang": ("Untuk menghitung biaya, isi pokok pinjaman dan tenor.",
                         "To calculate costs, fill in the principal and the tenor."),
    "err.nama_len": ("Nama pinjol maksimal 100 karakter.", "Lender name can be at most 100 characters."),
    "err.pesan_len": ("Pesan maksimal 1000 karakter.", "The message can be at most 1000 characters."),
    "err.telp": ("Nomor telepon tidak valid. Gunakan angka, boleh dengan +, spasi, atau tanda hubung.",
                 "Invalid phone number. Use digits, optionally with +, spaces, or dashes."),
    "err.kosong": ("Isi minimal satu bagian analisis (nama, nomor telepon, pesan, izin, atau biaya).",
                   "Fill in at least one part of the analysis (name, phone number, message, permissions, or cost)."),
    "err.username_taken": ("Username sudah dipakai.", "That username is already taken."),
    "err.username": ("Username 3-30 karakter: huruf, angka, atau garis bawah.",
                     "Username must be 3-30 characters: letters, numbers, or underscore."),
    "err.password": ("Password minimal 8 karakter dan memuat huruf serta angka.",
                     "Password must be at least 8 characters and contain letters and numbers."),
    "err.konfirmasi": ("Konfirmasi password tidak sama.", "Password confirmation does not match."),
    "err.setuju": ("Kamu perlu menyetujui Kebijakan Privasi untuk mendaftar.",
                   "You need to accept the Privacy Policy to sign up."),
    "err.login": ("Username atau password salah.", "Wrong username or password."),
    "err.terkunci": ("Terlalu banyak percobaan gagal. Coba lagi beberapa menit lagi.",
                     "Too many failed attempts. Please try again in a few minutes."),
    "err.400": ("Permintaan tidak valid (token keamanan salah atau kedaluwarsa).",
                "Invalid request (security token is wrong or expired)."),
    "err.404": ("Halaman tidak ditemukan.", "Page not found."),
    "err.413": ("Data terlalu besar.", "The data is too large."),
    "err.umum": ("Terjadi kesalahan.", "Something went wrong."),
    "err.judul": ("Oops", "Oops"),

    # ---------- peringatan tenor ----------
    "w.hari_ke_bulan": (
        "Tenor {n} hari sama dengan sekitar {bulan} bulan. Kalau maksudmu {bulan} bulan dengan cicilan, ganti satuan ke Bulan.",
        "A tenor of {n} days is about {bulan} months. If you meant {bulan} months of installments, change the unit to Months."),
    "w.hari_panjang": (
        "Tenor {n} hari (sekitar {bulan} bulan) tergolong panjang untuk pinjaman sekali bayar. Pastikan satuannya benar.",
        "A tenor of {n} days (about {bulan} months) is long for a single-payment loan. Make sure the unit is right."),
    "w.bulan_ke_hari": (
        "Angka {n} lazim dipakai untuk hari. Kalau maksudmu {n} hari, ganti satuan ke Hari.",
        "The number {n} is commonly used for days. If you meant {n} days, change the unit to Days."),
    "w.bulan_panjang": (
        "Tenor {n} bulan (sekitar {tahun} tahun) sangat panjang untuk pinjol. Pastikan satuannya benar.",
        "A tenor of {n} months (about {tahun} years) is very long for an online loan. Make sure the unit is right."),
    "w.judul": ("Perlu dicek", "Please double check"),

    # ---------- login / daftar ----------
    "login.judul": ("Masuk", "Log in"),
    "login.sub": ("Masuk untuk mulai mengecek pinjol.", "Log in to start checking lenders."),
    "login.user": ("Username", "Username"),
    "login.pass": ("Password", "Password"),
    "login.belum": ("Belum punya akun?", "No account yet?"),
    "login.panduan": ("Lihat panduan aplikasi", "See the app guide"),
    "login.tepercaya": ("Lihat pinjol tepercaya", "See trusted lenders"),
    "reg.judul": ("Daftar", "Sign up"),
    "reg.sub": ("Buat akun gratis dalam setengah menit.", "Create a free account in half a minute."),
    "reg.konfirmasi": ("Konfirmasi password", "Confirm password"),
    "reg.hint": ("Password minimal 8 karakter dan memuat huruf serta angka.",
                 "Password must be at least 8 characters with letters and numbers."),
    "reg.setuju1": ("Saya sudah membaca dan menyetujui", "I have read and agree to the"),
    "reg.setuju2": ("Kebijakan Privasi", "Privacy Policy"),
    "reg.sudah": ("Sudah punya akun?", "Already have an account?"),
    "ok.registrasi": ("Registrasi berhasil. Silakan masuk.", "Registration successful. Please log in."),

    # ---------- riwayat ----------
    "his.judul": ("Riwayat analisis", "Analysis history"),
    "his.sub": ("Hanya ringkasan skor yang disimpan. Isi pesan, nomor telepon, dan angka biayamu tidak pernah disimpan.",
                "Only a score summary is stored. Your message text, phone number, and cost figures are never stored."),
    "his.waktu": ("Waktu (UTC)", "Time (UTC)"),
    "his.nama": ("Nama pinjol", "Lender name"),
    "his.skor": ("Skor", "Score"),
    "his.tingkat": ("Tingkat", "Level"),
    "his.ringkasan": ("Ringkasan komponen", "Component summary"),
    "his.kosong": ("Belum ada analisis.", "No analyses yet."),
    "his.mulai": ("Mulai analisis pertamamu", "Start your first analysis"),

    # ---------- pinjol tepercaya ----------
    "tr.judul": ("Pinjol tepercaya", "Trusted lenders"),
    "tr.intro": (
        "Daftar penyelenggara berizin OJK yang tersimpan di aplikasi. Selalu cocokkan lagi dengan daftar resmi OJK "
        "sebelum meminjam, karena daftar bisa berubah.",
        "The list of OJK-licensed operators stored in the app. Always match it against the official OJK list "
        "before borrowing, because the list can change."),
    "tr.kriteria": ("Kriteria pinjol tepercaya", "What makes a lender trustworthy"),
    "tr.k1.t": ("Berizin OJK", "Licensed by OJK"),
    "tr.k1.b": ("Namanya tercantum di direktori penyelenggara LPBBTI (pindar) berizin yang diterbitkan OJK.",
                "Its name appears in the directory of licensed LPBBTI (P2P lending) operators published by OJK."),
    "tr.k2.t": ("Nama persis sama", "Exactly the same name"),
    "tr.k2.b": ("Nama perusahaan dan aplikasi sama persis dengan daftar. Waspada nama yang hanya mirip.",
                "The company and app names match the list exactly. Beware of names that are only similar."),
    "tr.k3.t": ("Izin aplikasi wajar", "Reasonable app permissions"),
    "tr.k3.b": (
        "Hanya meminta akses kamera, lokasi, dan mikrofon. Permintaan akses kontak, galeri, atau SMS adalah tanda "
        "bahaya (SEOJK 19/SEOJK.06/2025).",
        "Only asks for camera, location, and microphone access. Requests for contacts, gallery, or SMS are red flags "
        "(SEOJK 19/SEOJK.06/2025)."),
    "tr.k4.t": ("Biaya jelas sebelum setuju", "Clear costs before you agree"),
    "tr.k4.b": ("Bunga, biaya admin, denda, dan total yang harus dibayar disampaikan sebelum kamu menyetujui perjanjian.",
                "Interest, admin fee, penalties, and the total to repay are disclosed before you accept the agreement."),
    "tr.k5.t": ("Penagihan sopan", "Respectful collection"),
    "tr.k5.b": ("Tidak mengancam, mengintimidasi, atau menyebarkan data pribadi dan foto ke kontakmu.",
                "No threats, intimidation, or spreading your personal data and photos to your contacts."),
    "tr.k6.t": ("Kontak resmi jelas", "Clear official contact"),
    "tr.k6.b": ("Punya situs resmi dan kontak yang bisa diverifikasi. Cek status lewat OJK 157 atau WhatsApp 081 157 157 157.",
                "Has an official website and contact you can verify. Check the status via OJK 157 or WhatsApp 081 157 157 157."),
    "tr.catatan": (
        "Poin 1 dan 3 mengacu pada ketentuan OJK. Poin 2 dan 4 sampai 6 adalah indikator praktik yang baik yang dipakai aplikasi ini.",
        "Points 1 and 3 refer to OJK rules. Points 2 and 4 to 6 are good-practice indicators used by this app."),
    "tr.daftar": ("Daftar penyelenggara berizin", "Licensed operators"),
    "tr.cari": ("Cari nama pinjol", "Search lender name"),
    "tr.cari_ph": ("Ketik nama, misalnya: kredit", "Type a name, for example: kredit"),
    "tr.jumlah": ("{n} penyelenggara berizin", "{n} licensed operators"),
    "tr.situs": ("Situs", "Website"),
    "tr.izin": ("Izin: {no}", "License: {no}"),
    "tr.data": ("Data per {tgl}. Sumber: {sumber}", "Data as of {tgl}. Source: {sumber}"),
    "tr.tidak_ada": ("Tidak ada hasil.", "No results."),
    "tr.demo": ("Daftar ini masih DATA DEMO (fiktif). Ganti dengan data resmi OJK sebelum dipakai.",
                "This list is still DEMO data (fictional). Replace it with official OJK data before use."),
    "tr.cek": ("Cek pinjol lain", "Check another lender"),

    # ---------- kebijakan privasi ----------
    "pv.judul": ("Kebijakan Privasi", "Privacy Policy"),
    "pv.update": ("Terakhir diperbarui: {tgl}", "Last updated: {tgl}"),
    "pv.intro": (
        "PinjolGuard membantu kamu menilai risiko pinjol. Kami memproses sesedikit mungkin data pribadi. Halaman ini "
        "menjelaskan data apa yang disimpan, apa yang tidak, dan hakmu.",
        "PinjolGuard helps you assess online lender risk. We process as little personal data as possible. This page "
        "explains what data is stored, what is not, and your rights."),
    "pv.1.t": ("1. Data yang kami simpan", "1. Data we store"),
    "pv.1.b1": ("Username dan password akunmu. Password disimpan dalam bentuk terenkripsi satu arah sehingga tidak bisa dibaca kembali, termasuk oleh pengelola aplikasi.",
                "Your account username and password. The password is stored in a one-way encrypted form so it cannot be read back, including by the app operator."),
    "pv.1.b2": ("Riwayat analisis: nama pinjol yang kamu cek, skor risiko, tingkat risiko, ringkasan skor tiap komponen, dan waktu analisis.",
                "Analysis history: the lender name you checked, risk score, risk level, a score summary per component, and the analysis time."),
    "pv.2.t": ("2. Data yang TIDAK kami simpan", "2. Data we do NOT store"),
    "pv.2.b": ("Isi pesan yang kamu tempel, nomor telepon yang kamu ketik, izin yang kamu centang, serta angka pokok, tenor, bunga, dan biaya. Semuanya hanya dipakai sesaat untuk menghitung hasil lalu dibuang.",
               "The message text you paste, the phone number you type, the permissions you tick, and the principal, tenor, interest, and fee figures. They are only used briefly to compute the result and then discarded."),
    "pv.3.t": ("3. Cara data dipakai", "3. How data is used"),
    "pv.3.b": ("Data hanya dipakai untuk menampilkan hasil analisis dan riwayatmu. Analisis berjalan di dalam aplikasi tanpa mengirim data ke layanan pihak ketiga. Kami tidak menjual atau membagikan datamu, dan tidak menampilkan iklan.",
               "Data is only used to show your analysis results and history. The analysis runs inside the app without sending data to third-party services. We do not sell or share your data, and we show no ads."),
    "pv.4.t": ("4. Cookie", "4. Cookies"),
    "pv.4.b": ("Kami memakai cookie sesi agar kamu tetap masuk, cookie pilihan bahasa, dan penanda bahwa panduan awal sudah kamu lihat. Tidak ada cookie pelacak atau iklan.",
               "We use a session cookie to keep you logged in, a language preference cookie, and a marker that you have seen the intro guide. There are no tracking or advertising cookies."),
    "pv.5.t": ("5. Keamanan", "5. Security"),
    "pv.5.b": ("Kami menerapkan perlindungan token di setiap formulir, pembatasan percobaan masuk, header keamanan, dan penyaringan input. Tidak ada sistem yang 100% aman, jadi gunakan password yang unik.",
               "We apply token protection on every form, login attempt limits, security headers, and input filtering. No system is 100% secure, so use a unique password."),
    "pv.6.t": ("6. Hakmu", "6. Your rights"),
    "pv.6.b": ("Sesuai UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi, kamu berhak mengakses, memperbaiki, dan meminta penghapusan data pribadimu. {kontak}",
               "Under Law No. 27 of 2022 on Personal Data Protection, you have the right to access, correct, and request deletion of your personal data. {kontak}"),
    "pv.6.kontak": ("Hubungi pengelola aplikasi ini untuk mengajukan permintaan.", "Contact the operator of this app to make a request."),
    "pv.7.t": ("7. Penyimpanan dan perubahan", "7. Retention and changes"),
    "pv.7.b": ("Riwayat analisis disimpan sampai kamu meminta penghapusan. Jika kebijakan ini berubah, tanggal pembaruan di atas ikut diperbarui.",
               "Analysis history is kept until you ask for deletion. If this policy changes, the update date above will change too."),
    "pv.8.t": ("8. Batasan hasil", "8. Limits of the results"),
    "pv.8.b": ("PinjolGuard adalah alat edukasi. Hasilnya indikasi risiko, bukan putusan hukum atau nasihat keuangan. Verifikasi selalu ke OJK (telepon 157).",
               "PinjolGuard is an educational tool. Results are risk indications, not legal rulings or financial advice. Always verify with OJK (call 157)."),
}
