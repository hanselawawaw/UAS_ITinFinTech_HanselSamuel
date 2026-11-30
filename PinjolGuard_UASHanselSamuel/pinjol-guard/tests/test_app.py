"""Uji otomatis. Jalankan: python -m pytest -v   (atau: python -m unittest discover -v)"""
import csv
import os
import re
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import calculator
import i18n
import legality
import messages
import permissions
import risk
from app import contoh, create_app

ROOT = Path(__file__).resolve().parent.parent
NAMA_LEGAL = legality.muat_daftar()[0]["nama"]


# ======================================================================= logika inti
class TestKalkulator(unittest.TestCase):
    def test_sekali_bayar_biaya_riil_dan_selisih(self):
        h = calculator.hitung_sekali_bayar(1_000_000, 10, 1.0, admin_pct=10)
        self.assertEqual(h["dana_diterima"], 900_000)
        self.assertEqual(h["total_bayar"], 1_100_000)
        self.assertEqual(h["biaya_riil"], 200_000)
        self.assertEqual(h["selisih"], 100_000)  # biaya tersembunyi = admin
        self.assertGreater(h["ear_pct"], 1000)

    def test_cicilan_efektif_lebih_besar_dari_flat(self):
        h = calculator.hitung_cicilan(1_200_000, 12, 1.0)
        self.assertEqual(h["cicilan_per_bulan"], 112_000)
        self.assertEqual(h["flat_tahunan_pct"], 12.0)
        self.assertTrue(20 < h["ear_pct"] < 30)

    def test_tanpa_biaya_bunga_efektif_nol(self):
        self.assertEqual(calculator.hitung_cicilan(1_000_000, 6, 0.0)["ear_pct"], 0.0)

    def test_input_tidak_valid_ditolak(self):
        with self.assertRaises(ValueError):
            calculator.hitung_sekali_bayar(50, 10, 1.0)
        with self.assertRaises(ValueError):
            calculator.hitung_sekali_bayar(1_000_000, 0, 1.0)
        with self.assertRaises(ValueError):
            calculator.hitung_cicilan(1_000_000, 12, -1)

    def test_contoh_popup_sesuai_hitungan(self):
        """Angka di popup contoh (analisis) harus sama dengan hasil kalkulator."""
        a = calculator.hitung_sekali_bayar(3_000_000, 14, 0.8, admin_pct=20)
        self.assertEqual((a["dana_diterima"], a["total_bayar"]), (2_400_000, 3_336_000))
        b = calculator.hitung_cicilan(3_000_000, 6, 1.5, admin_pct=2)
        self.assertEqual((b["dana_diterima"], b["cicilan_per_bulan"], b["total_bayar"]),
                         (2_940_000, 545_000, 3_270_000))

    def test_peringatan_tenor(self):
        kunci = lambda n, s: [k for k, _ in calculator.peringatan_tenor(n, s)]
        self.assertEqual(kunci(14, "hari"), [])
        self.assertEqual(kunci(6, "bulan"), [])
        self.assertEqual(kunci(90, "hari"), ["w.hari_ke_bulan"])
        self.assertEqual(kunci(360, "hari"), ["w.hari_panjang"])
        self.assertEqual(kunci(14, "bulan"), ["w.bulan_ke_hari"])
        self.assertEqual(kunci(90, "bulan"), ["w.bulan_ke_hari", "w.bulan_panjang"])
        self.assertEqual(kunci(7, "bulan"), [])  # 7 bulan wajar, bukan tebakan hari


class TestLegalitasDanIzin(unittest.TestCase):
    def test_terdaftar_abaikan_huruf_besar_dan_pt(self):
        self.assertEqual(legality.cek_legalitas("pt PASAR dana pinjaman")["status"], "terdaftar")

    def test_nama_aplikasi_dan_nama_pt_sama_sama_dikenali(self):
        a = legality.cek_legalitas("kredit pintar")
        b = legality.cek_legalitas("PT Kredit Pintar Indonesia")
        self.assertEqual((a["status"], b["status"]), ("terdaftar", "terdaftar"))
        self.assertEqual(a["cocok"], b["cocok"])
        self.assertEqual(a["nomor_izin"], "KEP-83/D.05/2019")
        self.assertEqual(a["website_url"], "https://www.kreditpintar.com/")

    def test_nama_mirip_ditandai_peniruan(self):
        self.assertEqual(legality.cek_legalitas("PT Pasar Dana Pinjamn")["status"], "mirip")
        self.assertEqual(legality.cek_legalitas("kredit pintr")["status"], "mirip")

    def test_tidak_ditemukan_dan_kosong(self):
        self.assertEqual(legality.cek_legalitas("Pinjam Kilat Cair")["status"], "tidak_ditemukan")
        self.assertEqual(legality.cek_legalitas("   ")["status"], "kosong")

    def test_skor_izin_dan_kunci_tak_dikenal_diabaikan(self):
        r = permissions.nilai_izin(["kontak", "galeri", "kamera", "bukan_izin"])
        self.assertEqual(r["skor"], 60)
        self.assertNotIn("bukan_izin", r["kunci"])


class TestTelepon(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.path = os.path.join(self.tmp, "izin.csv")
        with open(self.path, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["nama", "jenis", "telepon", "tanggal_data", "sumber"])
            w.writerow(["PT Contoh Satu", "Pendanaan bersama", "021-5551234 | 0812 3456 7890", "2026-01-01", "UJI"])
            w.writerow(["PT Contoh Dua", "Pendanaan bersama", "isi dari OJK", "2026-01-01", "UJI"])
        legality.muat_daftar.cache_clear()

    def lg(self, nama):
        return legality.cek_legalitas(nama, path=self.path)

    def test_normalisasi_awalan_62_sama_dengan_0(self):
        self.assertEqual(legality.normalisasi_telepon("+62 812-3456-7890"), "081234567890")
        self.assertEqual(legality.normalisasi_telepon("0812 3456 7890"), "081234567890")

    def test_validasi_format(self):
        self.assertTrue(legality.valid_telepon("0812 3456 7890"))
        self.assertFalse(legality.valid_telepon("abc"))
        self.assertFalse(legality.valid_telepon("<script>"))
        self.assertFalse(legality.valid_telepon("12"))

    def test_teks_pengisi_bukan_nomor(self):
        self.assertEqual(legality.daftar_telepon("isi dari OJK"), [])
        self.assertEqual(len(legality.daftar_telepon("021-5551234 | 0812 3456 7890")), 2)

    def test_status_cocok_beda_dan_tanpa_data(self):
        satu = self.lg("PT Contoh Satu")
        self.assertEqual(satu["telepon"], ["021-5551234", "0812 3456 7890"])
        self.assertEqual(legality.cek_telepon("+62 812 3456 7890", satu)["status"], "cocok")
        self.assertEqual(legality.cek_telepon("0899 9999 9999", satu)["status"], "beda")
        self.assertEqual(legality.cek_telepon("0899 9999 9999", self.lg("PT Contoh Dua"))["status"], "tanpa_data")
        self.assertEqual(legality.cek_telepon("0899 9999 9999", self.lg("Tidak Ada Sama Sekali"))["status"],
                         "tidak_terdaftar")
        self.assertEqual(legality.cek_telepon("0899 9999 9999", None)["status"], "tanpa_nama")

    def test_telepon_tidak_mengubah_skor(self):
        asli = legality.cek_legalitas
        with mock.patch.object(legality, "cek_legalitas", side_effect=lambda n: asli(n, path=self.path)):
            a = risk.analisis_lengkap(nama="PT Contoh Satu", izin=["kamera"])
            b = risk.analisis_lengkap(nama="PT Contoh Satu", izin=["kamera"], telepon="0899 9999 9999")
        self.assertEqual(a["skor"], b["skor"])
        self.assertEqual(b["detail"]["telepon"]["status"], "beda")

    def tearDown(self):
        legality.muat_daftar.cache_clear()


class TestPesanDanRisiko(unittest.TestCase):
    def test_pesan_ancaman_terdeteksi_dan_pengingat_wajar(self):
        self.assertEqual(messages.prediksi(
            "Segera bayar atau kami sebarkan fotomu ke semua kontak di HP kamu")["label"], "ilegal")
        self.assertEqual(messages.prediksi(
            "Pengingat: cicilan Anda jatuh tempo 25 November, bayar lewat virtual account resmi")["label"], "wajar")

    def test_pesan_terlalu_pendek_tidak_ditebak(self):
        self.assertIsNone(messages.prediksi("halo")["prob"])

    def test_evaluasi_dapat_direproduksi_dan_model_lebih_baik_pada_recall(self):
        messages.evaluasi.cache_clear()
        a = messages.evaluasi()
        messages.evaluasi.cache_clear()
        b = messages.evaluasi()
        self.assertEqual(a, b)
        self.assertGreater(a["model"]["recall"], a["baseline"]["recall"])
        self.assertGreater(a["model"]["f1"], a["baseline"]["f1"])

    def test_pinjol_tak_berizin_tidak_pernah_rendah(self):
        h = risk.analisis_lengkap(nama="Pinjam Kilat Cair", izin=["kamera"])
        self.assertGreaterEqual(h["skor"], 70)
        self.assertEqual(h["tingkat"], "Tinggi")

    def test_pinjol_terdaftar_dan_wajar_berisiko_rendah(self):
        h = risk.analisis_lengkap(nama=NAMA_LEGAL, izin=["kamera"],
                                  biaya={"mode": "cicilan", "pokok": 3_000_000, "tenor": 6, "bunga": 1.5, "admin": 2})
        self.assertEqual(h["tingkat"], "Rendah")

    def test_analisis_kosong_ditolak(self):
        with self.assertRaises(ValueError):
            risk.analisis_lengkap()


class TestDataOjk(unittest.TestCase):
    """Integritas data/penyelenggara_berizin.csv (disusun dari Direktori LPBBTI OJK per 31 Juli 2026)."""

    @classmethod
    def setUpClass(cls):
        with open(ROOT / "data" / "penyelenggara_berizin.csv", newline="", encoding="utf-8") as fh:
            cls.baris = list(csv.DictReader(fh))

    def test_jumlah_sesuai_direktori_ojk(self):
        self.assertEqual(len(self.baris), 94)  # "sebanyak 94 perusahaan" per 31 Juli 2026
        self.assertEqual(sum(1 for r in self.baris if r["jenis"] == "Syariah"), 7)

    def test_kolom_wajib_terisi_dan_tanggal_valid(self):
        import datetime
        for r in self.baris:
            for k in ("nama", "aplikasi", "jenis", "nomor_izin", "tanggal_izin", "website", "tanggal_data", "sumber"):
                self.assertTrue(r[k].strip(), (r["nama"], k))
            self.assertTrue(r["nama"].startswith("PT "), r["nama"])
            self.assertRegex(r["nomor_izin"], r"^KEP-\d+/D\.05/\d{4}$")
            datetime.date.fromisoformat(r["tanggal_izin"])
            self.assertTrue(legality.url_aman(r["website"]).startswith("http"), r["website"])
        self.assertEqual(len({(r["nomor_izin"], r["tanggal_izin"]) for r in self.baris}), 94)
        self.assertNotIn("DEMO", " ".join(r["sumber"] for r in self.baris).upper())

    def test_telepon_sengaja_kosong_karena_direktori_tidak_memuatnya(self):
        self.assertTrue(all(r["telepon"] == "" for r in self.baris))

    def test_setiap_entri_bisa_ditemukan_lewat_nama_pt_dan_nama_aplikasi(self):
        for r in self.baris:
            self.assertEqual(legality.cek_legalitas(r["nama"])["status"], "terdaftar", r["nama"])
            self.assertEqual(legality.cek_legalitas(r["aplikasi"])["status"], "terdaftar", r["aplikasi"])

    def test_nama_ilegal_contoh_tidak_salah_cocok(self):
        self.assertEqual(legality.cek_legalitas("Pinjam Kilat Cair")["status"], "tidak_ditemukan")


# ======================================================================= terjemahan
class TestTerjemahan(unittest.TestCase):
    def test_semua_kunci_punya_dua_bahasa_dan_placeholder_sama(self):
        for kunci, (idn, eng) in i18n.S.items():
            self.assertTrue(idn.strip() and eng.strip(), kunci)
            self.assertEqual(set(re.findall(r"\{(\w+)\}", idn)), set(re.findall(r"\{(\w+)\}", eng)), kunci)

    def _kunci_di_template(self):
        pola = re.compile(r"""\bt\(\s*['"]([\w.]+)['"]""")
        pola_dinamis = re.compile(r"""\bt\(\s*['"]([\w.]+)%d([\w.]*)['"]""")
        ada, dinamis = set(), set()
        for f in (ROOT / "templates").glob("*.html"):
            teks = f.read_text(encoding="utf-8")
            ada.update(pola.findall(teks))
            dinamis.update(pola_dinamis.findall(teks))
        return ada, dinamis

    def test_semua_kunci_di_template_ada(self):
        ada, dinamis = self._kunci_di_template()
        hilang = [k for k in ada if k not in i18n.S and not k.endswith(".")]  # "komp." dst. disambung variabel, dicek di test_kunci_dinamis_lengkap
        self.assertEqual(hilang, [])
        for awal, akhir in dinamis:  # t('onb.s%d.t' % i) dan sejenisnya
            self.assertTrue(any(k.startswith(awal) and k.endswith(akhir) for k in i18n.S), awal + akhir)

    def test_kunci_dinamis_lengkap(self):
        for i in range(1, 6):
            for sfx in ("t", "b"):
                self.assertIn(f"onb.s{i}.{sfx}", i18n.S)
        for i in range(1, 4):
            for sfx in ("t", "b"):
                self.assertIn(f"home.s{i}.{sfx}", i18n.S)
        for i in range(1, 7):
            for sfx in ("t", "b"):
                self.assertIn(f"tr.k{i}.{sfx}", i18n.S)
        for k in permissions.IZIN:
            self.assertIn(f"izin.{k}", i18n.S)
        for k in ("Rendah", "Sedang", "Tinggi"):
            self.assertIn(f"tingkat.{k}", i18n.S)
            self.assertIn(f"rek.{k}", i18n.S)
        for k in ("terdaftar", "mirip", "tidak_ditemukan", "kosong"):
            self.assertIn(f"status.{k}", i18n.S)
        for k in ("cocok", "beda", "tanpa_data", "tidak_terdaftar", "tanpa_nama"):
            self.assertIn(f"tp.{k}", i18n.S)
            self.assertIn(f"r.telp_{k}", i18n.S)
        for k in ("ilegal", "wajar", "tidak_yakin"):
            self.assertIn(f"label.{k}", i18n.S)
        for k in ("legalitas", "pesan", "izin", "biaya"):
            self.assertIn(f"komp.{k}", i18n.S)

    def test_kunci_di_kode_python_ada(self):
        teks = " ".join((ROOT / f).read_text(encoding="utf-8") for f in
                        ("app.py", "risk.py", "calculator.py", "db.py", "legality.py"))
        kunci = set(re.findall(r"""PesanError\(\s*["']([\w.]+)["']""", teks))
        kunci |= set(re.findall(r"""["']k["']:\s*["']([\w.]+)["']""", teks))
        kunci |= set(re.findall(r"""["'](w\.[\w]+)["']""", teks))
        kunci |= set(re.findall(r"""i18n\.t\(\s*["']([\w.]+)["']""", teks))
        for k in kunci:
            if k.endswith("_") or k.endswith("."):  # awalan yang disambung variabel (mis. "r.telp_" + status)
                continue
            self.assertIn(k, i18n.S, k)

    def test_format_angka_per_bahasa(self):
        self.assertEqual(i18n.fmt_rp(3_000_000, "id"), "Rp 3.000.000")
        self.assertEqual(i18n.fmt_rp(3_000_000, "en"), "Rp 3,000,000")
        self.assertEqual(i18n.fmt_pct(36.5, "id"), "36,5%")
        self.assertEqual(i18n.fmt_pct(36.5, "en"), "36.5%")


# ======================================================================= aplikasi
def _token(client, path):
    html = client.get(path).get_data(as_text=True)
    return re.search(r'name="_csrf" value="([^"]+)"', html).group(1)


class AppBase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.dbpath = os.path.join(self.dir, "t.db")
        self.app = create_app({"DB_PATH": self.dbpath, "SECRET_KEY": "kunci-uji", "LOGIN_MAX_FAILS": 3})
        self.c = self.app.test_client()

    def daftar(self, user="rina", pw="Rahasia123", setuju=True):
        data = {"_csrf": _token(self.c, "/register"), "username": user, "password": pw, "konfirmasi": pw}
        if setuju:
            data["setuju"] = "1"
        return self.c.post("/register", data=data)

    def daftar_dan_masuk(self, user="rina", pw="Rahasia123"):
        self.daftar(user, pw)
        return self.c.post("/login", data={"_csrf": _token(self.c, "/login"), "username": user, "password": pw})

    def analisis(self, **data):
        data["_csrf"] = _token(self.c, "/analisis")
        return self.c.post("/analisis", data=data)


class TestAplikasiDanKeamanan(AppBase):
    def test_halaman_analisis_butuh_login(self):
        r = self.c.get("/analisis")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/login", r.headers["Location"])

    def test_register_login_dan_password_disimpan_sebagai_hash(self):
        self.assertEqual(self.daftar_dan_masuk().status_code, 302)
        self.assertEqual(self.c.get("/analisis").status_code, 200)
        row = sqlite3.connect(self.dbpath).execute("SELECT pw_hash FROM users").fetchone()
        self.assertNotIn("Rahasia123", row[0])

    def test_password_lemah_ditolak(self):
        r = self.c.post("/register", data={"_csrf": _token(self.c, "/register"), "username": "abc",
                                           "password": "pendek", "konfirmasi": "pendek", "setuju": "1"})
        self.assertEqual(r.status_code, 400)

    def test_post_tanpa_csrf_ditolak(self):
        self.assertEqual(self.c.post("/login", data={"username": "a", "password": "b"}).status_code, 400)

    def test_login_dikunci_setelah_gagal_berulang(self):
        self.daftar_dan_masuk()
        self.c.post("/logout", data={"_csrf": _token(self.c, "/analisis")})
        for _ in range(3):
            r = self.c.post("/login", data={"_csrf": _token(self.c, "/login"), "username": "rina", "password": "salah"})
            self.assertEqual(r.status_code, 401)
        r = self.c.post("/login", data={"_csrf": _token(self.c, "/login"), "username": "rina", "password": "Rahasia123"})
        self.assertEqual(r.status_code, 429)

    def test_xss_di_nama_pinjol_di_escape(self):
        self.daftar_dan_masuk()
        html = self.analisis(nama="<script>alert(1)</script>").get_data(as_text=True)
        self.assertNotIn("<script>alert(1)</script>", html)

    def test_isi_pesan_dan_telepon_tidak_disimpan_dan_header_keamanan_ada(self):
        self.daftar_dan_masuk()
        rahasia = "kami sebarkan fotomu ke semua kontak RAHASIA-XYZ"
        r = self.analisis(pesan=rahasia, telepon="0899 1234 5678", nama="Pinjam Kilat Cair",
                          pokok="3.000.000", tenor="14", satuan="hari", bunga="0,8")
        self.assertEqual(r.status_code, 200)
        csp = r.headers["Content-Security-Policy"]
        self.assertIn("frame-ancestors", csp)
        self.assertNotIn("unsafe-inline", csp)
        isi_db = " ".join(str(x) for t in ("analyses", "users")
                          for row in sqlite3.connect(self.dbpath).execute(f"SELECT * FROM {t}") for x in row)
        for tak_boleh in ("RAHASIA-XYZ", "0899", "3000000", "3.000.000"):
            self.assertNotIn(tak_boleh, isi_db)

    def test_alur_demo_contoh_ilegal_berisiko_tinggi(self):
        self.daftar_dan_masuk()
        data = dict(contoh()["ilegal"])
        r = self.analisis(**data)
        self.assertEqual(r.status_code, 200)
        self.assertIn("Tinggi", r.get_data(as_text=True))
        self.assertIn("Pinjam Kilat Cair", self.c.get("/riwayat").get_data(as_text=True))

    def test_alur_demo_contoh_legal_berisiko_rendah(self):
        self.daftar_dan_masuk()
        r = self.analisis(**contoh()["legal"])
        self.assertEqual(r.status_code, 200)
        self.assertIn("tingkat-rendah", r.get_data(as_text=True))

    def test_input_biaya_tidak_valid_menghasilkan_400(self):
        self.daftar_dan_masuk()
        r = self.analisis(pokok="abc", tenor="10", satuan="hari", bunga="1")
        self.assertEqual(r.status_code, 400)

    def test_analisis_kosong_400(self):
        self.daftar_dan_masuk()
        self.assertEqual(self.analisis().status_code, 400)


# ======================================================================= revisi 1 dan 5
class TestPanduanDanBeranda(AppBase):
    def test_kunjungan_pertama_diarahkan_ke_panduan(self):
        r = self.c.get("/")
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r.headers["Location"].endswith("/mulai"))

    def test_panduan_ada_5_slide_skip_all_dan_dua_bahasa(self):
        html = self.c.get("/mulai").get_data(as_text=True)
        self.assertEqual(len(re.findall(r'class="slide(?: active)?"', html)), 5)
        self.assertIn("Lewati semua", html)
        self.assertIn('id="onb-next"', html)
        self.c.get("/bahasa/en")
        html_en = self.c.get("/mulai").get_data(as_text=True)
        self.assertIn("Skip all", html_en)
        self.assertIn("Welcome to PinjolGuard", html_en)

    def test_skip_all_menandai_selesai_dan_ke_login(self):
        r = self.c.get("/mulai/selesai?ke=login")
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r.headers["Location"].endswith("/login"))
        self.assertIn("pg_onboard=1", ",".join(r.headers.getlist("Set-Cookie")))
        self.assertTrue(self.c.get("/").headers["Location"].endswith("/login"))  # tidak diulang lagi

    def test_slide_terakhir_bisa_langsung_ke_daftar(self):
        r = self.c.get("/mulai/selesai?ke=register")
        self.assertTrue(r.headers["Location"].endswith("/register"))

    def test_setelah_login_ke_beranda_dengan_tombol_analisis_di_tengah(self):
        r = self.daftar_dan_masuk()
        self.assertTrue(r.headers["Location"].endswith("/beranda"))
        html = self.c.get("/beranda").get_data(as_text=True)
        self.assertIn('class="cta"', html)
        self.assertIn('href="/analisis"', html)
        self.assertIn("Mulai Analisis", html)
        self.assertIn("Cara pakai", html)
        self.assertIn("/mulai", html)  # panduan bisa diputar ulang

    def test_user_login_dibawa_dari_panduan_ke_beranda(self):
        self.daftar_dan_masuk()
        r = self.c.get("/mulai/selesai?ke=register")
        self.assertTrue(r.headers["Location"].endswith("/beranda"))


# ======================================================================= revisi 2, 4, 6, 10, 11
class TestHeaderRegisterPrivasiBahasa(AppBase):
    def test_register_tidak_menyebut_hash_dan_ada_persetujuan_privasi(self):
        html = self.c.get("/register").get_data(as_text=True)
        self.assertNotIn("hash", html.lower())
        self.assertIn('name="setuju"', html)
        self.assertIn('href="/privasi"', html)

    def test_register_tanpa_setuju_ditolak(self):
        self.assertEqual(self.daftar(setuju=False).status_code, 400)
        self.assertIsNone(sqlite3.connect(self.dbpath).execute("SELECT id FROM users").fetchone())

    def test_header_tanpa_persona_dan_metrik(self):
        self.daftar_dan_masuk()
        html = self.c.get("/beranda").get_data(as_text=True)
        for kata in ("/persona", "/metrik", "Persona", "Metrik"):
            self.assertNotIn(kata, html)
        self.assertEqual(self.c.get("/persona").status_code, 404)
        self.assertEqual(self.c.get("/metrik").status_code, 404)

    def test_header_ada_logout_merah_tanpa_username_dan_popup_konfirmasi(self):
        self.daftar_dan_masuk(user="rinaunik")
        html = self.c.get("/analisis").get_data(as_text=True)
        header = html.split("</header>")[0]
        self.assertNotIn("rinaunik", header)
        self.assertNotIn("Keluar (", html)
        self.assertIn('class="hbtn red"', header)
        self.assertIn("Keluar", header)
        self.assertIn('id="dlg-logout"', html)
        self.assertIn("Keluar dari akun?", html)
        self.assertIn('action="/logout"', html)

    def test_logout_post_mengakhiri_sesi(self):
        self.daftar_dan_masuk()
        self.c.post("/logout", data={"_csrf": _token(self.c, "/beranda")})
        self.assertEqual(self.c.get("/analisis").status_code, 302)

    def test_privasi_publik_dan_isi_penting(self):
        html = self.c.get("/privasi").get_data(as_text=True)
        self.assertIn("Kebijakan Privasi", html)
        self.assertIn("27 Tahun 2022", html)
        self.assertIn("TIDAK kami simpan", html)

    def test_pilihan_bahasa_di_ujung_header_dan_tersimpan(self):
        html = self.c.get("/login").get_data(as_text=True)
        header = html.split("</header>")[0]
        self.assertIn(">ID<", header)
        self.assertIn(">EN<", header)
        r = self.c.get("/bahasa/en?next=/login")
        self.assertTrue(r.headers["Location"].endswith("/login"))
        en = self.c.get("/login").get_data(as_text=True)
        self.assertIn("Log in", en)
        self.assertIn('<html lang="en">', en)
        self.c.get("/bahasa/id?next=/login")
        self.assertIn('<html lang="id">', self.c.get("/login").get_data(as_text=True))

    def test_ganti_bahasa_tidak_bisa_dipakai_open_redirect(self):
        for jahat in ("//evil.com", "https://evil.com", "/\\evil.com"):
            r = self.c.get("/bahasa/en", query_string={"next": jahat})
            self.assertTrue(r.headers["Location"].endswith("/") and "evil" not in r.headers["Location"], jahat)
        self.assertEqual(self.c.get("/bahasa/xx").status_code, 404)

    def test_hasil_dan_galat_ikut_bahasa_inggris(self):
        self.daftar_dan_masuk()
        self.c.get("/bahasa/en")
        r = self.analisis(**contoh()["ilegal"])
        html = r.get_data(as_text=True)
        self.assertIn("Risk score", html)
        self.assertIn("High", html)
        self.assertIn("Rp 3,000,000", html)
        self.assertNotIn("Rekomendasi", html)
        r2 = self.analisis(pokok="abc", tenor="10", satuan="hari")
        self.assertIn("must be a number", r2.get_data(as_text=True))

    def test_halaman_publik_berfungsi_di_dua_bahasa(self):
        for kode in ("id", "en"):
            self.c.get(f"/bahasa/{kode}")
            for path in ("/mulai", "/login", "/register", "/privasi", "/terpercaya"):
                self.assertEqual(self.c.get(path).status_code, 200, (kode, path))
        self.daftar_dan_masuk()
        for kode in ("id", "en"):
            self.c.get(f"/bahasa/{kode}")
            for path in ("/beranda", "/analisis", "/riwayat", "/analisis?contoh=legal"):
                self.assertEqual(self.c.get(path).status_code, 200, (kode, path))


# ======================================================================= revisi 3 dan 4 (daftar tepercaya)
class TestAnalisisPopupTenorTelepon(AppBase):
    def setUp(self):
        super().setUp()
        self.daftar_dan_masuk()

    def test_popup_contoh_ada_untuk_semua_bagian(self):
        html = self.c.get("/analisis").get_data(as_text=True)
        for dlg in ("dlg-nama", "dlg-telp", "dlg-pesan", "dlg-izin", "dlg-biaya"):
            self.assertIn(f'id="{dlg}"', html)
            self.assertIn(f'data-open="{dlg}"', html)
        self.assertIn("Contoh A (Hari)", html)
        self.assertIn("Contoh B (Bulan)", html)

    def test_form_punya_kolom_telepon_dan_satuan_tenor(self):
        html = self.c.get("/analisis").get_data(as_text=True)
        self.assertIn('name="telepon"', html)
        self.assertIn('name="satuan"', html)
        self.assertIn('value="hari"', html)
        self.assertIn('value="bulan"', html)

    def test_tenor_tanpa_satuan_ditolak(self):
        r = self.analisis(pokok="3.000.000", tenor="14", bunga="1")
        self.assertEqual(r.status_code, 400)
        self.assertIn("satuan tenor", r.get_data(as_text=True))

    def test_tenor_tanpa_pokok_ditolak(self):
        self.assertEqual(self.analisis(tenor="14", satuan="hari").status_code, 400)

    def test_satuan_menentukan_skema_hitungan(self):
        hari = self.analisis(pokok="3.000.000", tenor="14", satuan="hari", bunga="0,8", admin="20").get_data(as_text=True)
        self.assertIn("Rp 3.336.000", hari)
        self.assertIn("tenor 14 hari", hari)
        bulan = self.analisis(pokok="3.000.000", tenor="6", satuan="bulan", bunga="1,5", admin="2").get_data(as_text=True)
        self.assertIn("Rp 545.000", bulan)
        self.assertIn("tenor 6 bulan", bulan)

    def test_contoh_user_90_untuk_cicilan_memicu_peringatan(self):
        r = self.analisis(pokok="3.000.000", tenor="90", satuan="bulan", bunga="1,5")
        html = r.get_data(as_text=True)
        self.assertEqual(r.status_code, 400)  # 90 bulan melewati batas 60 bulan
        self.assertIn("lazim dipakai untuk hari", html)
        self.assertIn("Perlu dicek", html)

    def test_desimal_pakai_koma_di_indonesia_dan_titik_di_inggris(self):
        html = self.analisis(pokok="3.000.000", tenor="90", satuan="bulan", bunga="1,5").get_data(as_text=True)
        self.assertIn("7,5 tahun", html)
        self.c.get("/bahasa/en")
        html_en = self.analisis(pokok="3.000.000", tenor="90", satuan="bulan", bunga="1,5").get_data(as_text=True)
        self.assertIn("7.5 years", html_en)

    def test_tombol_info_hasil_berlabel_cara_baca_dan_tanpa_teks_melayang(self):
        html = self.analisis(**contoh()["ilegal"]).get_data(as_text=True)
        self.assertIn("Cara baca skor", html)
        self.assertIn('id="dlg-hasil"', html)
        self.assertNotIn("Isi minimal satu bagian</p>", html.split('class="submit-bar"')[1].split("</div>")[0])

    def test_90_hari_memberi_saran_mungkin_3_bulan_tapi_tetap_dihitung(self):
        r = self.analisis(pokok="3.000.000", tenor="90", satuan="hari", bunga="0,5")
        html = r.get_data(as_text=True)
        self.assertEqual(r.status_code, 200)
        self.assertIn("sekitar 3 bulan", html)
        self.assertIn('id="hasil"', html)

    def test_denda_diabaikan_untuk_satuan_bulan(self):
        r = self.analisis(pokok="3.000.000", tenor="6", satuan="bulan", bunga="1,5", denda="2", hari_telat="5")
        self.assertEqual(r.status_code, 200)

    def test_telepon_tidak_valid_ditolak(self):
        r = self.analisis(nama="Pinjam Kilat Cair", telepon="<b>hai</b>")
        self.assertEqual(r.status_code, 400)

    def test_kontak_resmi_dan_cek_nomor_tampil_di_hasil(self):
        tmp = os.path.join(tempfile.mkdtemp(), "izin.csv")
        with open(tmp, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["nama", "jenis", "telepon", "tanggal_data", "sumber"])
            w.writerow(["PT Contoh Satu", "Pendanaan bersama", "021-5551234", "2026-01-01", "UJI"])
        asli = legality.cek_legalitas
        with mock.patch.object(legality, "cek_legalitas", side_effect=lambda n: asli(n, path=tmp)):
            html = self.analisis(nama="PT Contoh Satu", telepon="0899 1111 2222").get_data(as_text=True)
        self.assertIn("021-5551234", html)
        self.assertIn('href="tel:021-5551234"', html)
        self.assertIn("TIDAK sama dengan kontak resmi", html)
        legality.muat_daftar.cache_clear()

    def test_hasil_terdaftar_menampilkan_situs_dan_nomor_izin_tanpa_peringatan_demo(self):
        html = self.analisis(nama="Kredit Pintar").get_data(as_text=True)
        self.assertIn('href="https://www.kreditpintar.com/"', html)
        self.assertIn("KEP-83/D.05/2019", html)
        self.assertIn("tidak tercantum di direktori OJK", html)  # direktori OJK tidak memuat nomor telepon
        self.assertNotIn("DATA DEMO", html)

    def test_hasil_tinggi_menampilkan_kontak_ojk(self):
        html = self.analisis(**contoh()["ilegal"]).get_data(as_text=True)
        self.assertIn('href="tel:157"', html)
        self.assertIn("081 157 157 157", html)

    def test_halaman_pinjol_tepercaya(self):
        html = self.c.get("/terpercaya").get_data(as_text=True)
        self.assertIn("Kriteria pinjol tepercaya", html)
        self.assertEqual(html.count('class="it"'), 6)
        self.assertEqual(html.count('class="lender"'), 94)
        self.assertIn("94 penyelenggara berizin", html)
        self.assertIn("Kredit Pintar", html)
        self.assertIn("KEP-83/D.05/2019", html)
        self.assertIn('href="https://www.kreditpintar.com/"', html)
        self.assertIn("31 Juli 2026", html)
        self.assertNotIn("DATA DEMO", html)
        self.assertIn("kamera, lokasi, dan mikrofon", html)
        self.assertIn("data-saran", html)


# ======================================================================= revisi 7, 8, 9 (tampilan HP)
class TestTampilanDanAset(AppBase):
    def test_viewport_mobile_dan_logo_baru(self):
        html = self.c.get("/login").get_data(as_text=True)
        self.assertIn("width=device-width, initial-scale=1, viewport-fit=cover", html)
        self.assertIn("logo.svg", html)
        self.assertEqual(self.c.get("/static/logo.svg").status_code, 200)
        self.assertEqual(self.c.get("/static/app.js").status_code, 200)

    def test_css_hijau_dan_mobile_first(self):
        css = self.c.get("/static/style.css").get_data(as_text=True)
        self.assertIn("#03ac0e", css)
        self.assertIn("min-width: 640px", css)  # gaya dasar untuk HP, layar lebar ditambahkan kemudian
        self.assertIn(".tabs", css)

    def test_navigasi_bawah_hp_ada_setelah_login(self):
        self.daftar_dan_masuk()
        html = self.c.get("/beranda").get_data(as_text=True)
        self.assertIn('class="tabs"', html)
        for tujuan in ("/beranda", "/terpercaya", "/analisis", "/riwayat", "/mulai"):
            self.assertIn(f'href="{tujuan}"', html.split('class="tabs"')[1])

    def test_tidak_ada_script_atau_style_inline_karena_csp(self):
        self.daftar_dan_masuk()
        for path in ("/mulai", "/beranda", "/analisis", "/terpercaya", "/privasi", "/riwayat", "/login"):
            html = self.c.get(path).get_data(as_text=True)
            self.assertNotRegex(html, r"<script(?![^>]*\bsrc=)[^>]*>", path)
            self.assertNotIn("<style", html, path)
            self.assertNotRegex(html, r'\sstyle="', path)
            self.assertNotRegex(html, r'\son\w+="', path)


class TestSaran(AppBase):
    def test_saran_berdasarkan_awalan_huruf(self):
        hasil = legality.saran("kre")
        nama = [h["aplikasi"] for h in hasil]
        self.assertIn("KreditOK", nama)
        self.assertIn("Kredinesia", nama)
        self.assertLessEqual(len(hasil), 8)

    def test_saran_mencocokkan_kata_di_tengah_dan_nama_pt(self):
        self.assertIn("Kredit Pintar", [h["aplikasi"] for h in legality.saran("pintar")])
        self.assertIn("Kredit Pintar", [h["aplikasi"] for h in legality.saran("pt kredit pin")])

    def test_saran_toleran_salah_ketik_dan_kosong_bila_tak_ada(self):
        self.assertEqual(legality.saran("kredt pintar")[0]["aplikasi"], "Kredit Pintar")
        self.assertEqual(legality.saran("zzzzqq"), [])
        self.assertEqual(legality.saran(""), [])
        self.assertEqual(legality.saran("  "), [])

    def test_awalan_didahulukan_dari_kecocokan_di_tengah(self):
        hasil = [h["aplikasi"] for h in legality.saran("ada")]
        self.assertTrue(all(x.lower().startswith("ada") for x in hasil[:3]), hasil)

    def test_endpoint_saran_publik_json_dan_tidak_di_cache(self):
        r = self.c.get("/saran?q=kre")  # tanpa login: halaman Tepercaya memang publik
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.mimetype, "application/json")
        self.assertEqual(r.headers["Cache-Control"], "no-store")
        self.assertTrue(r.get_json()[0]["aplikasi"].lower().startswith("kre"))
        self.assertEqual(self.c.get("/saran").get_json(), [])

    def test_endpoint_saran_aman_dari_input_aneh(self):
        for q in ("<script>", "'; DROP TABLE users;--", "%00", "a" * 500, "\u202e"):
            self.assertEqual(self.c.get("/saran", query_string={"q": q}).status_code, 200)

    def test_kolom_nama_di_analisis_punya_saran(self):
        self.daftar_dan_masuk()
        html = self.c.get("/analisis").get_data(as_text=True)
        self.assertIn('name="nama" maxlength="100" data-saran', html)
        self.assertIn("saran dari daftar OJK", html)


if __name__ == "__main__":
    unittest.main()
