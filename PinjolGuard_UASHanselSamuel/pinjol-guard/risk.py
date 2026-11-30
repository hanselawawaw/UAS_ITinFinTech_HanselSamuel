"""Menggabungkan semua sinyal menjadi satu skor risiko 0-100 dan rekomendasi keputusan.

Alasan hasil dikembalikan sebagai daftar {"k": kunci_terjemahan, "p": parameter} agar bisa tampil
dalam bahasa Indonesia atau Inggris (diterjemahkan di template lewat i18n.t).
"""
import calculator
import legality
import messages
import permissions
from i18n import PesanError, fmt_pct, fmt_rp

BOBOT = {"legalitas": 0.35, "pesan": 0.25, "izin": 0.20, "biaya": 0.20}
SKOR_LEGALITAS = {"terdaftar": 0, "mirip": 80, "tidak_ditemukan": 85}
LANTAI_TIDAK_BERIZIN = 70  # aturan override: pinjol tak terdaftar tidak boleh tampak "aman"
# Ambang bunga efektif untuk skor biaya: heuristik aplikasi ini, BUKAN batas regulasi.
EAR_AMAN, EAR_TINGGI = 36.0, 300.0


def rp(n):
    return fmt_rp(n, "id")


def pct(x):
    return fmt_pct(x, "id")


def skor_biaya(ear_pct):
    nilai = (ear_pct - EAR_AMAN) / (EAR_TINGGI - EAR_AMAN) * 100
    return max(0, min(100, round(nilai)))


def tingkat_dari_skor(skor):
    return "Rendah" if skor < 30 else "Sedang" if skor < 60 else "Tinggi"


def gabungkan(komponen, status_legalitas=None):
    total_bobot = sum(BOBOT[k] for k in komponen)
    skor = sum(BOBOT[k] * v for k, v in komponen.items()) / total_bobot
    if status_legalitas in ("tidak_ditemukan", "mirip"):
        skor = max(skor, LANTAI_TIDAK_BERIZIN)
    skor = int(round(skor))
    return {"skor": skor, "tingkat": tingkat_dari_skor(skor)}


def analisis_lengkap(nama="", pesan="", izin=None, biaya=None, telepon=""):
    """biaya: dict {mode, pokok, tenor, bunga, admin, denda, hari_telat} yang sudah berupa angka."""
    komponen, detail, alasan = {}, {}, []
    status = None
    lg = None

    if (nama or "").strip():
        lg = legality.cek_legalitas(nama)
        detail["legalitas"] = lg
        status = lg["status"]
        if status in SKOR_LEGALITAS:
            komponen["legalitas"] = SKOR_LEGALITAS[status]
            if status == "terdaftar":
                alasan.append({"k": "r.terdaftar", "p": {"cocok": lg["cocok"], "tgl": lg["tanggal_data"]}})
            elif status == "mirip":
                alasan.append({"k": "r.mirip", "p": {"cocok": lg["cocok"]}})
            else:
                alasan.append({"k": "r.tidak_ditemukan", "p": {}})

    if (telepon or "").strip():
        tp = legality.cek_telepon(telepon, lg)
        detail["telepon"] = tp
        p = {"resmi": ", ".join(tp["resmi"])} if tp["status"] == "beda" else {}
        alasan.append({"k": "r.telp_" + tp["status"], "p": p})

    if (pesan or "").strip():
        ps = messages.prediksi(pesan)
        detail["pesan"] = ps
        if ps["prob"] is None:
            alasan.append({"k": "r.pesan_pendek", "p": {}})
        else:
            komponen["pesan"] = round(ps["prob"] * 100)
            alasan.append({"k": "r.pesan", "p": {"label_key": ps["label"], "n_p": round(ps["prob"] * 100)}})

    iz = permissions.nilai_izin(izin) if izin else None
    if iz and iz["kunci"]:
        detail["izin"] = iz
        komponen["izin"] = iz["skor"]
        sensitif = [k for k, b in iz["rincian"] if b >= 15]
        if sensitif:
            alasan.append({"k": "r.izin", "p": {"izin_keys": sensitif}})

    if biaya:
        if biaya["mode"] == "sekali":
            hb = calculator.hitung_sekali_bayar(biaya["pokok"], biaya["tenor"], biaya["bunga"],
                                                biaya.get("admin", 0), biaya.get("denda", 0),
                                                biaya.get("hari_telat", 0))
            hb["satuan"] = "hari"
        else:
            hb = calculator.hitung_cicilan(biaya["pokok"], biaya["tenor"], biaya["bunga"],
                                           biaya.get("admin", 0))
            hb["satuan"] = "bulan"
        hb["tenor"] = biaya["tenor"]
        detail["biaya"] = hb
        komponen["biaya"] = skor_biaya(hb["ear_pct"])
        alasan.append({"k": "r.biaya", "p": {"rp_riil": hb["biaya_riil"], "pct_ear": hb["ear_pct"],
                                             "rp_selisih": hb["selisih"]}})

    if not komponen:
        raise PesanError("err.kosong")  # tidak ada satu pun bagian yang bisa diberi skor

    hasil = gabungkan(komponen, status)
    hasil.update({"komponen": komponen, "detail": detail, "alasan": alasan})
    return hasil
