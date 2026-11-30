"""Penilaian risiko izin aplikasi (perlindungan data pribadi)."""

# kunci: (label, bobot risiko). Bobot adalah heuristik aplikasi ini, bukan angka regulasi.
IZIN = {
    "kontak": ("Kontak / buku telepon", 35),
    "galeri": ("Galeri foto dan file", 25),
    "sms": ("Pesan SMS", 20),
    "riwayat_telepon": ("Riwayat panggilan", 15),
    "lokasi": ("Lokasi", 10),
    "mikrofon": ("Mikrofon", 10),
    "kamera": ("Kamera (wajar untuk selfie e-KYC)", 0),
}


def nilai_izin(dipilih):
    valid = [k for k in dict.fromkeys(dipilih or []) if k in IZIN]
    rincian = [(k, IZIN[k][1]) for k in valid]  # (kunci, bobot): label diterjemahkan di tampilan
    skor = min(100, sum(b for _, b in rincian))
    return {"skor": skor, "rincian": rincian, "kunci": valid}
