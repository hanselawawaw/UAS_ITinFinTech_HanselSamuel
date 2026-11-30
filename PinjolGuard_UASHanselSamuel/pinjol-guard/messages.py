"""Klasifikasi pesan penagihan/penawaran pinjol: baseline keyword vs model TF-IDF + regresi logistik.

Dataset SINTETIS (dibuat dari templat, seed tetap) sehingga hasil selalu bisa direproduksi.
Evaluasi memakai pembagian per-templat: kalimat uji TIDAK pernah dilihat saat pelatihan.
"""
import csv
import random
from functools import lru_cache
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

SEED = 42
VARIAN = 12
DATA_PESAN = Path(__file__).resolve().parent / "data" / "pesan_sintetis.csv"

ILEGAL = [  # label 1
    "Segera lunasi hutangmu hari ini atau foto KTP kamu kami sebarkan ke semua kontak di HP kamu.",
    "Kalau tidak bayar Rp {nominal} malam ini, kami datangi rumah dan kantormu.",
    "Kamu penipu dan pengemplang. Data dirimu akan kami viralkan di media sosial.",
    "Pinjaman Rp {nominal} cair 5 menit tanpa BI checking, cukup KTP. Klik link berikut sekarang.",
    "Dana langsung cair tanpa verifikasi, transfer biaya admin Rp {nominal} dulu ke rekening pribadi kami.",
    "Pinjaman tanpa jaminan bunga 0 persen, tanpa survei, hubungi WhatsApp kami untuk pencairan.",
    "Semua teman di kontak HP kamu sudah kami kabari soal hutangmu. Bayar sekarang juga.",
    "Kami tahu alamat keluargamu. Selesaikan tagihan Rp {nominal} sebelum jam 8 malam.",
    "Kamu terpilih dapat pinjaman Rp {nominal}. Kirim kode OTP dan foto selfie dengan KTP agar dana cair.",
    "Hutangmu naik terus tiap jam. Kalau tidak lunas, kami hubungi atasan dan tetanggamu.",
    "Promo pinjaman online cepat Rp {nominal} tanpa syarat, daftar lewat link ini dan izinkan akses semua kontak.",
    "Bayar hari ini atau kami laporkan kamu ke polisi dan sebarkan datamu.",
    "Syarat pencairan: setor dulu dana jaminan Rp {nominal}, setelah itu pinjaman langsung dicairkan.",
    "Ayo selesaikan malam ini, kami sudah siapkan orang untuk menemui kamu di tempat kerja.",
    "Limit pinjamanmu Rp {nominal} sudah aktif. Install aplikasi dari link ini lalu izinkan galeri dan kontak.",
    "Jangan pura-pura tidak tahu, semua orang di kontakmu akan tahu kamu punya hutang.",
]

WAJAR = [  # label 0 (termasuk contoh sulit yang memuat kata 'mirip ancaman')
    "Pengingat: cicilan Anda sebesar Rp {nominal} jatuh tempo pada {tgl}. Silakan bayar melalui virtual account resmi di aplikasi.",
    "Terima kasih, pembayaran Rp {nominal} sudah kami terima. Pinjaman Anda telah lunas.",
    "Pengajuan Anda disetujui. Mohon baca perjanjian: total pengembalian, bunga, dan biaya sudah tercantum jelas. Kami berizin dan diawasi OJK.",
    "Kami tidak pernah meminta biaya admin di muka atau transfer ke rekening pribadi. Waspadai penipuan yang mengatasnamakan kami.",
    "Jika ada kendala pembayaran, hubungi layanan pelanggan resmi kami untuk restrukturisasi. Kami tidak menyebarkan data Anda ke kontak mana pun.",
    "Jatuh tempo Anda {tgl}. Hindari keterlambatan agar tidak dikenai denda sesuai perjanjian.",
    "Kode OTP Anda adalah 482913. Jangan berikan kode ini kepada siapa pun, termasuk pihak yang mengaku dari kami.",
    "Tagihan bulan ini Rp {nominal}. Anda dapat membayar lewat transfer bank ke virtual account yang tertera di aplikasi.",
    "Anda dapat mengajukan pinjaman baru setelah pinjaman sebelumnya lunas. Syarat dan ketentuan berlaku.",
    "Informasi: kami memeriksa data kontak darurat yang Anda daftarkan hanya untuk verifikasi, dengan persetujuan Anda.",
    "Selamat, pembayaran tepat waktu menaikkan limit Anda. Cek rincian bunga dan biaya di menu pinjaman.",
    "Pemberitahuan privasi: data Anda diproses sesuai kebijakan privasi dan UU PDP. Anda dapat menarik persetujuan kapan saja.",
    "Jika Anda kesulitan membayar hari ini, kami bisa atur ulang jadwal tanpa ancaman atau biaya tambahan.",
    "Layanan pelanggan resmi kami buka Senin sampai Jumat. Hubungi nomor yang tercantum di aplikasi.",
    "Kami mengingatkan pinjaman Anda sebesar Rp {nominal} akan jatuh tempo besok. Bayar sekarang melalui aplikasi agar terhindar dari denda.",
    "Verifikasi identitas diperlukan: unggah foto KTP dan selfie melalui aplikasi resmi sesuai kebijakan e-KYC.",
]

NOMINAL = ["500.000", "1.000.000", "2.500.000", "3.000.000", "5.000.000"]
TANGGAL = ["25 November", "28 November", "1 Desember", "5 Desember", "10 Desember"]
NAMA = ["Rina", "Budi", "Sari", "Andi"]
PREFIX = ["", "", "Halo kak, ", "Perhatian: ", "Info penting: ", "Hai {nama}, "]
SUFFIX = ["", "", " Terima kasih.", " Harap segera ditindaklanjuti.", " Salam."]

# Baseline sederhana (sebelum): daftar kata pemicu. Mudah salah pada kalimat yang memuat kata serupa.
KATA_PEMICU = ["sebarkan", "viralkan", "kontak", "datangi", "penipu", "tanpa bi checking",
               "tanpa verifikasi", "biaya admin", "otp", "ancam", "polisi", "transfer", "galeri"]


def buat_dataset(seed=SEED):
    rng = random.Random(seed)
    baris = []
    for label, daftar, kode in ((1, ILEGAL, "I"), (0, WAJAR, "L")):
        for idx, templat in enumerate(daftar):
            split = "uji" if idx % 3 == 0 else "latih"  # pembagian per templat
            for _ in range(VARIAN):
                isi = (rng.choice(PREFIX) + templat + rng.choice(SUFFIX)).format(
                    nominal=rng.choice(NOMINAL), tgl=rng.choice(TANGGAL), nama=rng.choice(NAMA))
                baris.append({"teks": isi, "label": label,
                              "template_id": f"{kode}{idx + 1:02d}", "split": split})
    return baris


def ekspor_csv(path=DATA_PESAN):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["teks", "label", "template_id", "split"])
        w.writeheader()
        w.writerows(buat_dataset())
    return path


def prediksi_baseline(teks):
    t = teks.lower()
    cocok = [k for k in KATA_PEMICU if k in t]
    return (1 if cocok else 0), cocok


def _pipeline():
    # [PENGEMBANGAN LANJUTAN] model TF-IDF + regresi logistik menggantikan aturan keyword
    return Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, lowercase=True)),
        ("clf", LogisticRegression(C=10.0, max_iter=1000, class_weight="balanced", random_state=SEED)),
    ])


@lru_cache(maxsize=1)
def model_penuh():
    """Model untuk aplikasi: dilatih pada seluruh data sintetis."""
    data = buat_dataset()
    return _pipeline().fit([d["teks"] for d in data], [d["label"] for d in data])


def _metrik(y, p):
    tp = sum(1 for a, b in zip(y, p) if a == 1 and b == 1)
    fp = sum(1 for a, b in zip(y, p) if a == 0 and b == 1)
    fn = sum(1 for a, b in zip(y, p) if a == 1 and b == 0)
    tn = sum(1 for a, b in zip(y, p) if a == 0 and b == 0)
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    far = fp / (fp + tn) if fp + tn else 0.0
    return {"precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4),
            "false_alarm_rate": round(far, 4), "tp": tp, "fp": fp, "fn": fn, "tn": tn}


@lru_cache(maxsize=1)
def evaluasi():
    """Latih pada templat 'latih', uji pada templat 'uji' yang belum pernah dilihat model."""
    data = buat_dataset()
    latih = [d for d in data if d["split"] == "latih"]
    uji = [d for d in data if d["split"] == "uji"]
    y_uji = [d["label"] for d in uji]
    pred_base = [prediksi_baseline(d["teks"])[0] for d in uji]
    model = _pipeline().fit([d["teks"] for d in latih], [d["label"] for d in latih])
    pred_ml = [int(x) for x in model.predict([d["teks"] for d in uji])]
    return {"seed": SEED, "n_latih": len(latih), "n_uji": len(uji),
            "baseline": _metrik(y_uji, pred_base), "model": _metrik(y_uji, pred_ml)}


def prediksi(teks):
    """Analisis satu pesan. prob=None bila pesan tidak memuat istilah yang dikenal model."""
    model = model_penuh()
    vec, clf = model.named_steps["tfidf"], model.named_steps["clf"]
    x = vec.transform([teks])
    label_base, pemicu = prediksi_baseline(teks)
    if x.nnz == 0 or len(teks.split()) < 4:  # terlalu pendek/tidak dikenali: jangan menebak
        return {"prob": None, "label": "tidak_yakin", "pemicu_baseline": pemicu, "istilah_model": []}
    prob = float(model.predict_proba([teks])[0][1])
    nama_fitur = vec.get_feature_names_out()
    coo = x.tocoo()
    kontribusi = [(str(nama_fitur[j]), float(v * clf.coef_[0][j])) for j, v in zip(coo.col, coo.data)]
    atas = [k for k, c in sorted(kontribusi, key=lambda z: -z[1]) if c > 0][:3]
    return {"prob": round(prob, 4), "label": "ilegal" if prob >= 0.5 else "wajar",
            "pemicu_baseline": pemicu, "istilah_model": atas}
