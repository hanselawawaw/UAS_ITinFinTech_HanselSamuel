"""PinjolGuard - aplikasi pengecek legalitas pinjol. Jalankan: python app.py"""
import hmac
import os
import re
import secrets
import time
from functools import wraps
from pathlib import Path

from flask import Flask, abort, flash, g, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

import calculator
import db
import i18n
import legality
import permissions
import risk
from i18n import PesanError, pesan_error
from security import LoginThrottle

BASE = Path(__file__).resolve().parent
USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,30}$")
PRIVACY_UPDATED = "2026-11-30"  # ubah bila isi kebijakan privasi kamu ubah
COOKIE_SETAHUN = 60 * 60 * 24 * 365
# Nomor WhatsApp untuk tombol "Hubungi Kami" (format internasional tanpa + dan tanpa 0 di depan).
# 08119209722 menjadi 628119209722. Bisa diganti lewat variabel lingkungan PINJOLGUARD_WA.
WA_KONTAK = os.environ.get("PINJOLGUARD_WA", "628119209722")


def contoh():
    """Data contoh untuk tombol 'Coba contoh'. Nama pinjol 'terdaftar' diambil dari baris pertama CSV,
    jadi contoh tetap valid setelah CSV diganti dengan data resmi OJK."""
    daftar = legality.muat_daftar()
    nama_legal = daftar[0]["nama"] if daftar else "PT Dana Contoh Nusantara"
    return {
        "ilegal": {
            "nama": "Pinjam Kilat Cair",
            "pesan": "Segera lunasi hutangmu atau foto KTP kamu kami sebarkan ke semua kontak di HP kamu.",
            "izin": ["kontak", "galeri", "sms"],
            "pokok": "3.000.000", "tenor": "14", "satuan": "hari", "bunga": "0,8", "admin": "20",
            "denda": "2", "hari_telat": "0",
        },
        "legal": {
            "nama": nama_legal,
            "pesan": "Pengingat: cicilan Anda jatuh tempo pada 25 November. Silakan bayar melalui virtual account resmi di aplikasi.",
            "izin": ["kamera"],
            "pokok": "3.000.000", "tenor": "6", "satuan": "bulan", "bunga": "1,5", "admin": "2",
            "denda": "", "hari_telat": "",
        },
    }


def _load_secret_key():
    env = os.environ.get("SECRET_KEY")
    if env:
        return env
    path = BASE / "data" / ".secret_key"
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(secrets.token_hex(32), encoding="utf-8")
    return path.read_text(encoding="utf-8").strip()


def parse_rupiah(teks, kunci):
    bersih = re.sub(r"(?i)rp|\s|\.|,", "", teks or "")
    if not bersih.isdigit():
        raise PesanError("err.rupiah", field=kunci)
    return int(bersih)


def parse_persen(teks, kunci):
    try:
        return float((teks or "").strip().replace(",", ".") or 0)
    except ValueError:
        raise PesanError("err.persen", field=kunci)


def parse_biaya(form, peringatan):
    """Kembalikan dict biaya atau None (bila bagian biaya dikosongkan). Peringatan tenor ditambahkan ke
    daftar `peringatan` (tidak menggagalkan analisis). Satuan tenor WAJIB dipilih pengguna: hari berarti
    sekali bayar di akhir, bulan berarti cicilan bulanan bunga flat."""
    kolom = ("pokok", "tenor", "bunga", "admin", "denda", "hari_telat")
    if not any((form.get(k) or "").strip() for k in kolom):
        return None
    pokok_teks = (form.get("pokok") or "").strip()
    tenor_teks = (form.get("tenor") or "").strip()
    if not pokok_teks or not tenor_teks:
        raise PesanError("err.biaya_kurang")
    satuan = (form.get("satuan") or "").strip()
    if satuan not in ("hari", "bulan"):
        raise PesanError("err.satuan")
    if not tenor_teks.isdigit():
        raise PesanError("err.int", field="tenor")
    tenor = int(tenor_teks)
    peringatan.extend(calculator.peringatan_tenor(tenor, satuan))
    biaya = {
        "mode": "sekali" if satuan == "hari" else "cicilan",
        "pokok": parse_rupiah(pokok_teks, "pokok"),
        "tenor": tenor,
        "bunga": parse_persen(form.get("bunga"), "bunga"),
        "admin": parse_persen(form.get("admin"), "admin"),
    }
    if satuan == "hari":
        biaya["denda"] = parse_persen(form.get("denda"), "denda")
        telat = (form.get("hari_telat") or "0").strip() or "0"
        if not telat.isdigit():
            raise PesanError("err.int", field="hari_telat")
        biaya["hari_telat"] = int(telat)
    return biaya


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        DB_PATH=os.environ.get("PINJOLGUARD_DB", str(db.DEFAULT_DB)),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        MAX_CONTENT_LENGTH=64 * 1024,
        LOGIN_MAX_FAILS=5,
        LOGIN_LOCK_SECONDS=300,
        TEMPLATES_AUTO_RELOAD=True,  # template baru langsung terpakai tanpa restart (enak saat development)
        PRIVACY_CONTACT=os.environ.get("PINJOLGUARD_CONTACT", ""),  # isi email/kontak pengelola (opsional)
    )
    if test_config:
        app.config.update(test_config)
    app.config["SECRET_KEY"] = app.config.get("SECRET_KEY") or _load_secret_key()
    db.init_db(app.config["DB_PATH"])
    throttle = LoginThrottle(app.config["LOGIN_MAX_FAILS"], app.config["LOGIN_LOCK_SECONDS"])

    # ---------- template helpers ----------
    app.jinja_env.globals["t"] = i18n.t
    app.jinja_env.globals["rp"] = i18n.fmt_rp

    @app.template_filter("rp")
    def filter_rp(n):
        return i18n.fmt_rp(n)

    @app.template_filter("pct")
    def filter_pct(x):
        return i18n.fmt_pct(x)

    def csrf_token():
        if not session.get("_csrf"):
            session["_csrf"] = secrets.token_urlsafe(32)
        return session["_csrf"]

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.context_processor
    def konteks():
        nxt = request.full_path if request.query_string else request.path
        return {"lang": g.get("lang", "id"), "next_url": nxt, "wa_nomor": WA_KONTAK}

    def pilih_bahasa():
        kode = request.cookies.get("pg_lang")
        if kode in i18n.LANGS:
            return kode
        return request.accept_languages.best_match(list(i18n.LANGS)) or i18n.DEFAULT_LANG

    @app.before_request
    def muat_user_dan_csrf():
        g.lang = pilih_bahasa()
        g.user = None
        if session.get("user_id"):
            g.user = db.user_by_id(app.config["DB_PATH"], session["user_id"])
            if g.user is None:
                session.clear()
        if request.method == "POST":
            ekspektasi = session.get("_csrf")
            kirim = request.form.get("_csrf", "")
            if not ekspektasi or not hmac.compare_digest(kirim.encode(), ekspektasi.encode()):
                abort(400)

    @app.after_request
    def header_keamanan(resp):
        resp.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'")
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "no-referrer"
        return resp

    @app.errorhandler(400)
    @app.errorhandler(404)
    @app.errorhandler(413)
    def galat(e):
        g.setdefault("lang", "id")
        pesan = i18n.t(f"err.{e.code}") if e.code in (400, 404, 413) else i18n.t("err.umum")
        return render_template("error.html", pesan=pesan), e.code

    def login_required(f):
        @wraps(f)
        def bungkus(*a, **kw):
            if g.user is None:
                return redirect(url_for("login"))
            return f(*a, **kw)
        return bungkus

    # ---------- bahasa dan panduan awal ----------
    @app.route("/bahasa/<kode>")
    def ganti_bahasa(kode):
        if kode not in i18n.LANGS:
            abort(404)
        tujuan = request.args.get("next", "/")
        if not tujuan.startswith("/") or tujuan.startswith("//") or "\\" in tujuan:
            tujuan = "/"
        resp = redirect(tujuan)
        resp.set_cookie("pg_lang", kode, max_age=COOKIE_SETAHUN, samesite="Lax", httponly=True)
        return resp

    @app.route("/")
    def index():
        if g.user:
            return redirect(url_for("beranda"))
        if request.cookies.get("pg_onboard"):
            return redirect(url_for("login"))
        return redirect(url_for("mulai"))

    @app.route("/mulai")
    def mulai():
        return render_template("mulai.html", jumlah=5)

    @app.route("/mulai/selesai")
    def mulai_selesai():
        """Dipanggil tombol 'Lewati semua' dan tombol di slide terakhir: tandai panduan sudah dilihat."""
        ke = request.args.get("ke", "login")
        if g.user:
            tujuan = url_for("beranda")
        else:
            tujuan = url_for("register") if ke == "register" else url_for("login")
        resp = redirect(tujuan)
        resp.set_cookie("pg_onboard", "1", max_age=COOKIE_SETAHUN, samesite="Lax", httponly=True)
        return resp

    # ---------- akun ----------
    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            pw = request.form.get("password", "")
            konfirmasi = request.form.get("konfirmasi", "")
            if not USERNAME_RE.match(username):
                flash(i18n.t("err.username"), "error")
            elif len(pw) < 8 or not re.search(r"[A-Za-z]", pw) or not re.search(r"\d", pw):
                flash(i18n.t("err.password"), "error")
            elif pw != konfirmasi:
                flash(i18n.t("err.konfirmasi"), "error")
            elif not request.form.get("setuju"):
                flash(i18n.t("err.setuju"), "error")
            else:
                try:
                    db.buat_user(app.config["DB_PATH"], username, generate_password_hash(pw))
                except ValueError as e:
                    flash(pesan_error(e), "error")
                else:
                    flash(i18n.t("ok.registrasi"), "ok")
                    return redirect(url_for("login"))
            return render_template("register.html"), 400
        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            kunci = f"{request.remote_addr}|{username.lower()}"
            if throttle.terkunci(kunci):
                flash(i18n.t("err.terkunci"), "error")
                return render_template("login.html"), 429
            user = db.user_by_name(app.config["DB_PATH"], username)
            if user and check_password_hash(user["pw_hash"], request.form.get("password", "")):
                throttle.berhasil(kunci)
                bahasa = g.lang
                session.clear()
                session["user_id"] = user["id"]
                resp = redirect(url_for("beranda"))
                resp.set_cookie("pg_onboard", "1", max_age=COOKIE_SETAHUN, samesite="Lax", httponly=True)
                resp.set_cookie("pg_lang", bahasa, max_age=COOKIE_SETAHUN, samesite="Lax", httponly=True)
                return resp
            throttle.gagal(kunci)
            flash(i18n.t("err.login"), "error")
            return render_template("login.html"), 401
        return render_template("login.html")

    @app.route("/logout", methods=["POST"])
    def logout():
        session.clear()
        return redirect(url_for("login"))

    # ---------- halaman utama ----------
    @app.route("/beranda")
    @login_required
    def beranda():
        return render_template("beranda.html")

    @app.route("/analisis", methods=["GET", "POST"])
    @login_required
    def analisis():
        if request.method == "GET":
            f = contoh().get(request.args.get("contoh"), {})
            return render_template("analisis.html", f=f, hasil=None, errors=[], peringatan=[],
                                   IZIN=permissions.IZIN)

        f = request.form.to_dict()
        f["izin"] = request.form.getlist("izin")
        nama = f.get("nama", "").strip()
        pesan = f.get("pesan", "").strip()
        telepon = f.get("telepon", "").strip()
        errors, peringatan = [], []
        if len(nama) > 100:
            errors.append(i18n.t("err.nama_len"))
        if len(pesan) > 1000:
            errors.append(i18n.t("err.pesan_len"))
        if telepon and not legality.valid_telepon(telepon):
            errors.append(i18n.t("err.telp"))
        biaya = None
        try:
            biaya = parse_biaya(f, peringatan)
        except ValueError as e:
            errors.append(pesan_error(e))
        hasil, durasi = None, None
        if not errors:
            t0 = time.perf_counter()
            try:
                hasil = risk.analisis_lengkap(nama, pesan, f["izin"], biaya, telepon)
            except ValueError as e:
                errors.append(pesan_error(e))
            durasi = time.perf_counter() - t0
        if hasil:
            # Hanya skor yang disimpan. Isi pesan, nomor telepon, izin, dan angka biaya TIDAK disimpan.
            ringkas = ", ".join(f"{k}={v}" for k, v in hasil["komponen"].items())
            db.simpan_analisis(app.config["DB_PATH"], g.user["id"], nama, hasil["skor"],
                               hasil["tingkat"], ringkas)
        return (render_template("analisis.html", f=f, hasil=hasil, durasi=durasi, errors=errors,
                                peringatan=peringatan, IZIN=permissions.IZIN), 400 if errors else 200)

    @app.route("/riwayat")
    @login_required
    def riwayat():
        return render_template("riwayat.html", baris=db.daftar_analisis(app.config["DB_PATH"], g.user["id"]))

    @app.route("/terpercaya")
    def terpercaya():
        baris, demo, tanggal, sumber = legality.daftar_publik()
        return render_template("terpercaya.html", baris=baris, demo=demo, tanggal=tanggal, sumber=sumber)

    @app.route("/saran")
    def saran():
        """Saran nama pinjol berizin saat pengguna mengetik (dipakai kolom cari dan kolom nama di Analisis)."""
        q = request.args.get("q", "")[:60]
        resp = jsonify(legality.saran(q))
        resp.headers["Cache-Control"] = "no-store"
        return resp

    @app.route("/privasi")
    def privasi():
        return render_template("privasi.html", tanggal=PRIVACY_UPDATED, kontak=app.config["PRIVACY_CONTACT"])

    return app


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    host = os.environ.get("HOST", "127.0.0.1")  # isi HOST=0.0.0.0 agar bisa dibuka dari HP di jaringan Wi-Fi yang sama
    create_app().run(host=host, port=port, debug=False)
