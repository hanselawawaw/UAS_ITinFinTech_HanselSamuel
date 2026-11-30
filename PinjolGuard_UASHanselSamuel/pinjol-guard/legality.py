"""Cek legalitas nama pinjol terhadap daftar penyelenggara berizin (CSV offline), plus kontak resminya."""
import csv
import difflib
import re
from functools import lru_cache
from pathlib import Path

DATA_CSV = Path(__file__).resolve().parent / "data" / "penyelenggara_berizin.csv"
AMBANG_MIRIP = 0.80
_KATA_UMUM = {"pt", "tbk", "cv", "aplikasi", "app"}
_TELP_BOLEH = re.compile(r"^[0-9+\-\s().]{5,25}$")


def normalisasi(nama):
    kata = re.sub(r"[^a-z0-9]+", " ", (nama or "").lower()).split()
    return " ".join(k for k in kata if k not in _KATA_UMUM)


# ---------- nomor telepon ----------
def normalisasi_telepon(teks):
    """Ambil angkanya saja. Awalan 62 (kode negara) diubah menjadi 0 supaya +62812... sama dengan 0812..."""
    d = re.sub(r"\D", "", teks or "")
    if d.startswith("62"):
        d = "0" + d[2:]
    return d


def valid_telepon(teks):
    teks = (teks or "").strip()
    return bool(_TELP_BOLEH.match(teks)) and 5 <= len(re.sub(r"\D", "", teks)) <= 15


def daftar_telepon(teks):
    """Kolom telepon di CSV boleh berisi beberapa nomor dipisah tanda |. Teks pengisi seperti 'isi dari OJK' diabaikan."""
    hasil = []
    for bagian in (teks or "").split("|"):
        bagian = bagian.strip()
        if len(re.sub(r"\D", "", bagian)) >= 5:
            hasil.append(bagian)
    return hasil


def url_aman(teks):
    """Ubah 'www.contoh.id' menjadi 'https://www.contoh.id'. Hanya http/https yang diterima, selain itu kosong."""
    teks = (teks or "").strip()
    if not teks:
        return ""
    if "://" not in teks:
        teks = "https://" + teks
    return teks if teks.lower().startswith(("http://", "https://")) else ""


def label_entri(entri):
    """'Kredit Pintar (PT Kredit Pintar Indonesia)' bila nama aplikasi ada dan berbeda dari nama PT."""
    app, nama = entri.get("aplikasi", ""), entri["nama"]
    return f"{app} ({nama})" if app and app.lower() != nama.lower() else nama


def _info(entri, status, kemiripan, tanggal, sumber, demo):
    e = entri or {}
    return {"status": status, "cocok": label_entri(entri) if entri else None, "kemiripan": kemiripan,
            "tanggal_data": tanggal, "sumber": sumber, "demo": demo,
            "telepon": daftar_telepon(e.get("telepon", "")),
            "jenis": e.get("jenis"), "aplikasi": e.get("aplikasi") or None,
            "nomor_izin": e.get("nomor_izin") or None, "tanggal_izin": e.get("tanggal_izin") or None,
            "website": e.get("website") or None, "website_url": url_aman(e.get("website"))}


@lru_cache(maxsize=4)
def muat_daftar(path=str(DATA_CSV)):
    """Tiap entri punya _norms: nama PT dan nama aplikasinya (keduanya dianggap nama yang sah)."""
    with open(path, newline="", encoding="utf-8") as fh:
        hasil = []
        for r in csv.DictReader(fh):
            norms = tuple(dict.fromkeys(x for x in (normalisasi(r["nama"]), normalisasi(r.get("aplikasi", ""))) if x))
            hasil.append(dict(r, _norms=norms))
        return tuple(hasil)


def cek_legalitas(nama, path=str(DATA_CSV)):
    daftar = muat_daftar(path)
    n = normalisasi(nama)
    if not n:
        return _info(None, "kosong", 0.0, None, None, False)
    terbaik, skor_terbaik = None, 0.0
    for entri in daftar:
        if n in entri["_norms"]:
            return _info(entri, "terdaftar", 1.0, entri["tanggal_data"], entri["sumber"],
                         "DEMO" in entri["sumber"].upper())
        rasio = max(difflib.SequenceMatcher(None, n, x).ratio() for x in entri["_norms"])
        if rasio > skor_terbaik:
            terbaik, skor_terbaik = entri, rasio
    demo = bool(daftar) and "DEMO" in daftar[0]["sumber"].upper()
    tanggal = daftar[0]["tanggal_data"] if daftar else None
    sumber = daftar[0]["sumber"] if daftar else None
    if terbaik is not None and skor_terbaik >= AMBANG_MIRIP:
        return _info(terbaik, "mirip", round(skor_terbaik, 2), tanggal, sumber, demo)
    info = _info(None, "tidak_ditemukan", round(skor_terbaik, 2), tanggal, sumber, demo)
    return info


def cek_telepon(nomor, lg):
    """Bandingkan nomor yang diketik pengguna dengan kontak resmi pinjol hasil cek_legalitas (lg).
    Hanya informasi tambahan, tidak mengubah skor."""
    n = normalisasi_telepon(nomor)
    resmi = lg["telepon"] if lg else []
    if lg is None or lg["status"] == "kosong":
        status = "tanpa_nama"
    elif lg["status"] == "tidak_ditemukan":
        status = "tidak_terdaftar"
    elif not resmi:
        status = "tanpa_data"
    else:
        status = "cocok" if n in {normalisasi_telepon(x) for x in resmi} else "beda"
    return {"status": status, "nomor": n, "resmi": resmi}


def daftar_publik(path=str(DATA_CSV)):
    """Daftar untuk halaman Pinjol Tepercaya: (baris, info demo, tanggal data, sumber)."""
    daftar = muat_daftar(path)
    baris = []
    for r in daftar:
        baris.append({"nama": r["nama"], "aplikasi": r.get("aplikasi", ""), "jenis": r.get("jenis", ""),
                      "nomor_izin": r.get("nomor_izin", ""), "tanggal_izin": r.get("tanggal_izin", ""),
                      "website": r.get("website", ""), "website_url": url_aman(r.get("website")),
                      "telepon": daftar_telepon(r.get("telepon", "")),
                      "kunci_cari": " ".join(x.lower() for x in (r["nama"], r.get("aplikasi", "")) if x)})
    demo = bool(daftar) and "DEMO" in daftar[0]["sumber"].upper()
    tanggal = daftar[0]["tanggal_data"] if daftar else ""
    sumber = daftar[0]["sumber"] if daftar else ""
    return baris, demo, tanggal, sumber


def _kunci(teks):
    return re.sub(r"[^a-z0-9]+", " ", (teks or "").lower()).strip()


def saran(q, path=str(DATA_CSV), batas=8):
    """Saran nama saat pengguna masih mengetik. Urutan: (0) nama diawali ketikan, (1) salah satu kata diawali
    ketikan, (2) mengandung ketikan, (3) mirip (toleran salah ketik, mulai 4 huruf)."""
    qk = _kunci(q)
    if not qk:
        return []
    hasil = []
    for r in muat_daftar(path):
        terbaik = None
        for nm in (r.get("aplikasi", ""), r["nama"]):
            if not nm:
                continue
            raw, bersih = _kunci(nm), normalisasi(nm)
            if raw.startswith(qk) or bersih.startswith(qk):
                skor = 0
            elif f" {qk}" in f" {bersih}" or f" {qk}" in f" {raw}":
                skor = 1
            elif qk in bersih:
                skor = 2
            elif len(qk) >= 4 and difflib.SequenceMatcher(None, qk, bersih).ratio() >= 0.72:
                skor = 3
            else:
                continue
            terbaik = skor if terbaik is None else min(terbaik, skor)
        if terbaik is not None:
            hasil.append((terbaik, len(r.get("aplikasi") or r["nama"]), r))
    hasil.sort(key=lambda x: (x[0], x[1], (x[2].get("aplikasi") or x[2]["nama"]).lower()))
    return [{"aplikasi": r.get("aplikasi", ""), "nama": r["nama"], "jenis": r.get("jenis", "")}
            for _, _, r in hasil[:batas]]
