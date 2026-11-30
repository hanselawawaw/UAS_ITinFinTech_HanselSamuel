"""Kalkulator biaya riil pinjaman: bunga flat/harian vs bunga efektif tahunan (EAR)."""

from i18n import PesanError

EAR_CAP_PCT = 1_000_000.0  # batas tampilan agar angka ekstrem tetap terbaca

# Angka yang lazim dipakai sebagai jumlah HARI pada tenor pinjol. Dipakai hanya untuk memberi peringatan
# bila angka itu diketik dengan satuan Bulan (heuristik aplikasi ini, bukan ketentuan regulasi).
HARI_LAZIM = {7, 10, 14, 15, 21, 30, 45, 60, 90}


def _cek(nilai, kunci, minimum, maksimum):
    if not (minimum <= nilai <= maksimum):
        raise PesanError("err.range", field=kunci, n_min=minimum, n_max=maksimum)


def peringatan_tenor(tenor, satuan):
    """Daftar (kunci_pesan, parameter) bila kombinasi angka dan satuan tenor terlihat tidak wajar.
    Bukan galat: hanya peringatan agar pengguna memastikan satuannya benar (hari atau bulan)."""
    w = []
    if satuan == "hari":
        if tenor > 180:
            w.append(("w.hari_panjang", {"n": tenor, "bulan": round(tenor / 30, 1)}))
        elif tenor >= 60 and tenor % 30 == 0:
            w.append(("w.hari_ke_bulan", {"n": tenor, "bulan": tenor // 30}))
    elif satuan == "bulan":
        if tenor >= 10 and tenor in HARI_LAZIM:
            w.append(("w.bulan_ke_hari", {"n": tenor}))
        if tenor > 36:
            w.append(("w.bulan_panjang", {"n": tenor, "tahun": round(tenor / 12, 1)}))
    return w


def hitung_sekali_bayar(pokok, tenor_hari, bunga_harian_pct, admin_pct=0.0,
                        denda_harian_pct=0.0, hari_telat=0):
    """Pinjaman jangka pendek yang dilunasi sekali di akhir tenor (pola umum pinjol)."""
    _cek(pokok, "pokok", 100_000, 1_000_000_000)
    _cek(tenor_hari, "tenor_hari", 1, 365)
    _cek(bunga_harian_pct, "bunga_hari", 0, 100)
    _cek(admin_pct, "admin_pct", 0, 90)
    _cek(denda_harian_pct, "denda_pct", 0, 100)
    _cek(hari_telat, "hari_telat", 0, 3650)

    admin = pokok * admin_pct / 100
    dana_diterima = pokok - admin
    bunga = pokok * bunga_harian_pct / 100 * tenor_hari
    denda = pokok * denda_harian_pct / 100 * hari_telat
    total_bayar = pokok + bunga + denda
    biaya_riil = total_bayar - dana_diterima  # bunga + admin + denda
    rasio = total_bayar / dana_diterima
    try:
        ear_pct = (rasio ** (365 / tenor_hari) - 1) * 100
    except OverflowError:
        ear_pct = EAR_CAP_PCT
    return {
        "mode": "sekali",
        "pokok": round(pokok),
        "dana_diterima": round(dana_diterima),
        "bunga": round(bunga),
        "admin": round(admin),
        "denda": round(denda),
        "total_bayar": round(total_bayar),
        "biaya_riil": round(biaya_riil),
        "biaya_iklan": round(bunga),  # yang biasanya diiklankan: hanya bunga
        "selisih": round(biaya_riil - bunga),
        "biaya_riil_pct": round(biaya_riil / dana_diterima * 100, 2),
        "ear_pct": round(min(ear_pct, EAR_CAP_PCT), 2),
        "flat_tahunan_pct": round(bunga_harian_pct * 365, 2),
    }


def _irr_bulanan(dana, cicilan, n):
    """Cari r sehingga nilai kini cicilan = dana yang diterima (bisection)."""
    def f(r):
        return sum(cicilan / (1 + r) ** t for t in range(1, n + 1)) - dana

    if f(0.0) <= 0:
        return 0.0
    lo, hi = 0.0, 1.0
    while f(hi) > 0 and hi < 1e6:
        hi *= 2
    for _ in range(200):
        mid = (lo + hi) / 2
        if f(mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def hitung_cicilan(pokok, tenor_bulan, bunga_flat_bulanan_pct, admin_pct=0.0):
    """Cicilan bulanan dengan bunga flat: bunga efektif jauh lebih besar dari bunga flat."""
    _cek(pokok, "pokok", 100_000, 1_000_000_000)
    _cek(tenor_bulan, "tenor_bulan", 1, 60)
    _cek(bunga_flat_bulanan_pct, "bunga_bulan", 0, 100)
    _cek(admin_pct, "admin_pct", 0, 90)

    admin = pokok * admin_pct / 100
    dana_diterima = pokok - admin
    bunga = pokok * bunga_flat_bulanan_pct / 100 * tenor_bulan
    total_bayar = pokok + bunga
    cicilan = total_bayar / tenor_bulan
    irr = _irr_bulanan(dana_diterima, cicilan, tenor_bulan)
    try:
        ear_pct = ((1 + irr) ** 12 - 1) * 100
    except OverflowError:
        ear_pct = EAR_CAP_PCT
    biaya_riil = total_bayar - dana_diterima
    return {
        "mode": "cicilan",
        "pokok": round(pokok),
        "dana_diterima": round(dana_diterima),
        "bunga": round(bunga),
        "admin": round(admin),
        "denda": 0,
        "cicilan_per_bulan": round(cicilan),
        "total_bayar": round(total_bayar),
        "biaya_riil": round(biaya_riil),
        "biaya_iklan": round(bunga),
        "selisih": round(biaya_riil - bunga),
        "biaya_riil_pct": round(biaya_riil / dana_diterima * 100, 2),
        "ear_pct": round(min(ear_pct, EAR_CAP_PCT), 2),
        "flat_tahunan_pct": round(bunga_flat_bulanan_pct * 12, 2),
    }
