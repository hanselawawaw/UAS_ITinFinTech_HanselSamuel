"""Reproduksi angka utama: python evaluate.py  (hasil sama setiap kali, seed tetap)."""
import json
from pathlib import Path

import calculator
import messages

HASIL = Path(__file__).resolve().parent / "results" / "metrik.json"


def main():
    messages.ekspor_csv()
    m = messages.evaluasi()
    contoh_biaya = calculator.hitung_sekali_bayar(3_000_000, 14, 0.8, admin_pct=20, denda_harian_pct=2)
    keluaran = {"klasifikasi_pesan": m, "contoh_biaya_sekali_bayar": contoh_biaya}
    HASIL.parent.mkdir(exist_ok=True)
    HASIL.write_text(json.dumps(keluaran, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Seed {m['seed']} | latih {m['n_latih']} | uji {m['n_uji']} (templat uji tidak dilihat saat latih)")
    print(f"{'Metrik':<18}{'Keyword (sebelum)':>20}{'TF-IDF+LR (sesudah)':>22}")
    for k in ("precision", "recall", "f1", "false_alarm_rate"):
        print(f"{k:<18}{m['baseline'][k]:>20.4f}{m['model'][k]:>22.4f}")
    b = contoh_biaya
    print(f"\nContoh biaya (pokok 3.000.000, 14 hari, 0,8%/hari, admin 20%): dana diterima {b['dana_diterima']}, "
          f"biaya riil {b['biaya_riil']}, selisih dari iklan {b['selisih']}, bunga efektif {b['ear_pct']}%/tahun")
    print(f"Disimpan ke {HASIL}")


if __name__ == "__main__":
    main()
