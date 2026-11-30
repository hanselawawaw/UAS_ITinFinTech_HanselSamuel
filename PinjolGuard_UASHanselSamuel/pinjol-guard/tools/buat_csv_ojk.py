"""Menyusun data/penyelenggara_berizin.csv dari Direktori LPBBTI OJK per 31 Juli 2026 (94 penyelenggara).

Sumber resmi (lampiran PDF): ojk.go.id > Direktori LPBBTI > "Direktori ... Juli 2026".
Isi dibawah disalin apa adanya dari kolom PDF: Nama Perusahaan, Nama Sistem Elektronik (aplikasi), Surat Tanda
Berizin, Tanggal Berizin, Jenis Usaha, Alamat Website. Direktori OJK TIDAK memuat nomor telepon, jadi kolom
telepon dikosongkan. Untuk memperbarui bulan berikutnya: ganti isi DATA dengan direktori terbaru lalu jalankan
    python tools/buat_csv_ojk.py
"""
import csv
from pathlib import Path

TANGGAL_DATA = "2026-07-31"
SUMBER = "OJK - Direktori LPBBTI per 31 Juli 2026 (ojk.go.id)"
BULAN = {"Januari": 1, "Februari": 2, "Maret": 3, "April": 4, "Mei": 5, "Juni": 6, "Juli": 7, "Agustus": 8,
         "September": 9, "Oktober": 10, "November": 11, "Desember": 12}
K, S = "Konvensional", "Syariah"

# (nama perusahaan, nama aplikasi, surat izin, tanggal izin, jenis, website)
DATA = [
    ("PT Pasar Dana Pinjaman", "Danamas", "KEP-49/D.05/2017", "06 Juli 2017", K, "https://p2p.danamas.co.id/"),
    ("PT Amartha Mikro Fintek", "Amartha", "KEP-46/D.05/2019", "13 Mei 2019", K, "https://amartha.com/"),
    ("PT Indo Fin Tek", "Dompet Kilat", "KEP-47/D.05/2019", "13 Mei 2019", K, "https://dompetkilat.co.id/"),
    ("PT Creative Mobile Adventure", "Boost", "KEP-48/D.05/2019", "13 Mei 2019", K, "https://www.myboost.co.id"),
    ("PT Toko Modal Mitra Usaha", "Tokomodal", "KEP-49/D.05/2019", "24 Mei 2019", K, "https://www.tokomodal.co.id/"),
    ("PT Mitrausaha Indonesia Grup", "Modalku", "KEP-81/D.05/2019", "30 September 2019", K, "https://modalku.co.id/"),
    ("PT Pendanaan Teknologi Nusa", "KTA Kilat", "KEP-82/D.05/2019", "30 September 2019", K, "https://www.pendanaan.com/"),
    ("PT Kredit Pintar Indonesia", "Kredit Pintar", "KEP-83/D.05/2019", "30 September 2019", K, "https://www.kreditpintar.com/"),
    ("PT Oriente Mas Sejahtera", "Finmas", "KEP-85/D.05/2019", "30 September 2019", K, "www.finmas.co.id"),
    ("PT Aman Cermat Cepat", "KlikA2C", "KEP-87/D.05/2019", "30 September 2019", K, "https://klika2c.co.id"),
    ("PT Akseleran Keuangan Inklusif Indonesia", "Akseleran", "KEP-122/D.05/2019", "13 Desember 2019", K, "https://www.akseleran.co.id/"),
    ("PT Ammana Fintek Syariah", "Ammana", "KEP-123/D.05/2019", "13 Desember 2019", S, "https://ammana.id/"),
    ("PT Dana Pinjaman Inklusif", "PinjamanGo", "KEP-124/D.05/2019", "13 Desember 2019", K, "https://pinjamango.co.id"),
    ("PT Lunaria Annua Teknologi", "KoinP2P", "KEP-125/D.05/2019", "13 Desember 2019", K, "https://koinp2p.com/"),
    ("PT Pohon Dana Indonesia", "Pohondana", "KEP-126/D.05/2019", "13 Desember 2019", K, "https://pohondana.id/"),
    ("PT Mekar InvestamaTeknologi", "Mekar", "KEP-127/D.05/2019", "13 Desember 2019", K, "https://mekar.id"),
    ("PT Pembiayaan Digital Indonesia", "AdaKami", "KEP-128/D.05/2019", "13 Desember 2019", K, "https://www.adakami.id/"),
    ("PT Esta Kapital Fintek", "Esta Kapital", "KEP-129/D.05/2019", "13 Desember 2019", K, "www.estakapital.co.id"),
    ("PT Tri Digi Fin", "KreditPro", "KEP-130/D.05/2019", "13 Desember 2019", K, "www.kreditpro.id"),
    ("PT Fintegra Homido Indonesia", "FINTAG", "KEP-131/D.05/2019", "13 Desember 2019", K, "https://fintag.id"),
    ("PT Kredit Utama Fintech Indonesia", "RupiahCepat", "KEP-132/D.05/2019", "13 Desember 2019", K, "https://www.rupiahcepat.co.id/"),
    ("PT Mediator Komunitas Indonesia", "Crowdo", "KEP-133/D.05/2019", "13 Desember 2019", K, "https://crowdo.co.id/"),
    ("PT Artha Dana Teknologi", "Indodana", "KEP-15/D.05/2020", "19 Mei 2020", K, "https://www.indodanafintech.co.id/"),
    ("PT JULO Teknologi Finansial", "JULO", "KEP-16/D.05/2020", "19 Mei 2020", K, "https://www.julo.co.id/"),
    ("PT Progo Puncak Group", "Pinjamin", "KEP-17/D.05/2020", "19 Mei 2020", K, "https://pinjamwinwin.com/"),
    ("PT Pindar Berbagi Bersama", "DanaKredi", "KEP-18/D.05/2020", "19 Mei 2020", K, "https://www.danakredi.com/"),
    ("PT Indonusa Bara Sejahtera", "OVO Finansial", "KEP-19/D.05/2020", "19 Mei 2020", K, "https://ovofinansial.com"),
    ("PT Finansial Integrasi Teknologi", "PinjamModal", "KEP-20/D.05/2020", "19 Mei 2020", K, "https://pinjammodal.id/"),
    ("PT Alami Fintek Sharia", "Alami", "KEP-21/D.05/2020", "27 Mei 2020", S, "https://alamisharia.co.id/"),
    ("PT Simplefi Teknologi Indonesia", "AwanTunai", "KEP-22/D.05/2020", "27 Mei 2020", K, "https://awantunai.co.id/"),
    ("PT Dana Kini Indonesia", "BantuFazz", "KEP-46/D.05/2020", "16 Oktober 2020", K, "www.bantufazz.id"),
    ("PT Abadi Sejahtera Finansindo", "Singa", "KEP-47/D.05/2020", "16 Oktober 2020", K, "https://singa.id/"),
    ("PT Intekno Raya", "Danamerdeka", "KEP-48/D.05/2020", "16 Oktober 2020", K, "https://danamerdeka.co.id"),
    ("PT Indonesia Fintopia Technology", "Easycash", "KEP-49/D.05/2020", "16 Oktober 2020", K, "https://www.easycash.id/"),
    ("PT Kuaikuai Tech Indonesia", "Pinjamyuk", "KEP-2/D.05/2021", "06 Januari 2021", K, "https://www.pinjamyuk.co.id/"),
    ("PT Rezeki Bersama Teknologi", "Finplus", "KEP-3/D.05/2021", "06 Januari 2021", K, "https://finplus.co.id/"),
    ("PT Uangme Fintek Indonesia", "Uangme", "KEP-4/D.05/2021", "06 Januari 2021", K, "https://www.uangme.id/"),
    ("PT Stanford Teknologi Indonesia", "PinjamDuit", "KEP-5/D.05/2021", "06 Januari 2021", K, "https://pinjamduit.co.id/"),
    ("PT Dana Syariah Indonesia", "DANA SYARIAH", "KEP-10/D.05/2021", "23 Februari 2021", S, "http://danasyariah.id"),
    ("PT Berdayakan Usaha Indonesia", "BATUMBU", "KEP-11/D.05/2021", "23 Februari 2021", K, "www.batumbu.id"),
    ("PT Artha Permata Makmur", "Cashcepat", "KEP-12/D.05/2021", "23 Februari 2021", K, "http://cashcepat.id"),
    ("PT Pinjaman Kemakmuran Rakyat", "klikUMKM", "KEP-13/D.05/2021", "23 Februari 2021", K, "www.klikUMKM.co.id"),
    ("PT Kredit Plus Teknologi", "Pinjam Gampang", "KEP-16/D.05/2021", "16 Maret 2021", K, "http://www.kreditplusteknologi.id"),
    ("PT Cicil Solusi Mitra Teknologi", "cicil", "KEP-20/D.05/2021", "14 April 2021", K, "https://www.cicil.co.id"),
    ("PT Lumbung Dana Indonesia", "RpDana", "KEP-21/D.05/2021", "14 April 2021", K, "https://www.rpdana.co.id/"),
    ("PT Inovasi Terdepan Nusantara", "KrediOne", "KEP-22/D.05/2021", "14 April 2021", K, "www.360kredi.id"),
    ("PT Kreditku Teknologi Indonesia", "Kredinesia", "KEP-25/D.05/2021", "21 April 2021", K, "www.kredinesia.id"),
    ("PT Pinduit Teknologi Indonesia", "Pintek", "KEP-26/D.05/2021", "21 April 2021", K, "http://pintek.id"),
    ("PT Modal Rakyat Indonesia", "ModalRakyat", "KEP-27/D.05/2021", "21 April 2021", K, "http://modalrakyat.id"),
    ("PT Anugerah Digital Indonesia", "SOLUSIKU", "KEP-28/D.05/2021", "21 April 2021", K, "www.solusi-ku.id"),
    ("PT Idana Solusi Sejahtera", "Cairin", "KEP-29/D.05/2021", "21 April 2021", K, "www.cairin.id"),
    ("PT Trust Teknologi Finansial", "Danaku", "KEP-30/D.05/2021", "21 April 2021", K, "http://danaku.id"),
    ("PT Harapan Fintech Indonesia", "KLIK KAMI", "KEP-31/D.05/2021", "21 April 2021", K, "www.klikkami.co.id"),
    ("PT Duha Madani Syariah", "Duha SYARIAH", "KEP-32/D.05/2021", "21 April 2021", S, "www.duhasyariah.com"),
    ("PT Sol Mitra Fintec", "Invoila", "KEP-39/D.05/2021", "11 Mei 2021", K, "http://invoila.co.id"),
    ("PT Satustop Finansial Solusi", "Sanders One Stop Solution", "KEP-40/D.05/2021", "11 Mei 2021", K, "http://sanders.co.id"),
    ("PT Dana Bagus Indonesia", "DanaBagus", "KEP-41/D.05/2021", "11 Mei 2021", K, "www.danabagus.id"),
    ("PT Teknologi Merlin Sejahtera", "UKU", "KEP-46/D.05/2021", "2 Juni 2021", K, "ukuindo.com"),
    ("PT Fintek Digital Indonesia", "KREDITO", "KEP-47/D.05/2021", "2 Juni 2021", K, "https://kredito.id"),
    ("PT Info Tekno Siaga", "AdaPundi", "KEP-48/D.05/2021", "2 Juni 2021", K, "www.adapundi.com"),
    ("PT Lentera Dana Nusantara", "Lentera Dana Nusantara", "KEP-49/D.05/2021", "2 Juni 2021", K, "www.lenteradana.co.id/lender/"),
    ("PT Solusi Teknologi Finansial", "Modal Nasional", "KEP-50/D.05/2021", "2 Juni 2021", K, "www.modalnasional.co.id"),
    ("PT Komunal Finansial Indonesia", "Komunal", "KEP-51/D.05/2021", "2 Juni 2021", K, "www.komunal.co.id"),
    ("PT Cerita Teknologi Indonesia", "Restock.ID", "KEP-52/D.05/2021", "2 Juni 2021", K, "www.restock.id"),
    ("PT Grha Dana Bersama", "Avantee", "KEP-66/D.05/2021", "2 Agustus 2021", K, "www.avantee.co.id"),
    ("PT Gradana Teknoruci Indonesia", "Gradana", "KEP-67/D.05/2021", "2 Agustus 2021", K, "gradana.co.id"),
    ("PT Inclusive Finance Group", "Danacita", "KEP-68/D.05/2021", "2 Agustus 2021", K, "www.danacita.co.id"),
    ("PT IKI Karunia Indonesia", "Pijar", "KEP-69/D.05/2021", "2 Agustus 2021", K, "www.pijar.com"),
    ("PT Finansia Aira Teknologi", "Ivoji", "KEP-73/D.05/2021", "19 Agustus 2021", K, "www.ivoji.id"),
    ("PT Bursa Akselerasi Indonesia", "Indofund.id", "KEP-74/D.05/2021", "19 Agustus 2021", K, "indofund.id"),
    ("PT LinkAja Modalin Nusantara", "iGrow", "KEP-75/D.05/2021", "19 Agustus 2021", K, "igrow.asia"),
    ("PT Adiwisista Finansial Teknologi", "Danai.id", "KEP-76/D.05/2021", "19 Agustus 2021", K, "http://danai.id"),
    ("PT Fidac Inovasi Teknologi", "DUMI", "KEP-78/D.05/2021", "24 Agustus 2021", K, "minjem.com"),
    ("PT Lampung Berkah Finansial Teknologi", "LAHAN SIKAM", "KEP-79/D.05/2021", "24 Agustus 2021", K, "www.lahansikam.co.id"),
    ("PT Qazwa Mitra Hasanah", "qazwa.id", "KEP-80/D.05/2021", "24 Agustus 2021", S, "qazwa.id"),
    ("PT KrediFazz Digital Indonesia", "KrediFazz", "KEP-81/D.05/2021", "24 Agustus 2021", K, "www.kredifazz.id"),
    ("PT Doeku Peduli Indonesia", "KreditOK", "KEP-82/D.05/2021", "24 Agustus 2021", K, "kreditok.id"),
    ("PT Aktivaku Investama Teknologi", "Aktivaku", "KEP-83/D.05/2021", "24 Agustus 2021", K, "aktivaku.com"),
    ("PT Mulia Inovasi Digital", "Danain", "KEP-84/D.05/2021", "24 Agustus 2021", K, "www.danain.co.id"),
    ("PT Indosaku Digital Teknologi", "Indosaku", "KEP-86/D.05/2021", "31 Agustus 2021", K, "indosaku.id"),
    ("PT Fintech Bina Bangsa", "EDUFUND", "KEP-88/D.05/2021", "8 September 2021", K, "www.edufund.co.id"),
    ("PT Kreasi Anak Indonesia", "GandengTangan", "KEP-89/D.05/2021", "8 September 2021", K, "www.gandengtangan.co.id"),
    ("PT Piranti Alphabet Perkasa", "PAPITUPI SYARIAH", "KEP-90/D.05/2021", "8 September 2021", S, "www.papitupisyariah.com"),
    ("PT Smartec Teknologi Indonesia", "BantuSaku", "KEP-91/D.05/2021", "8 September 2021", K, "bantusaku.id"),
    ("PT Digital Micro Indonesia", "danabijak", "KEP-92/D.05/2021", "8 September 2021", K, "danabijak.com"),
    ("PT Solid Fintek Indonesia", "AdaModal", "KEP-94/D.05/2021", "8 September 2021", K, "www.adamodal.co.id"),
    ("PT Sejahtera Sama Kita", "SamaKita", "KEP-95/D.05/2021", "8 September 2021", K, "samakita.co.id"),
    ("PT Kawan Cicil Teknologi Utama", "KawanCicil", "KEP-101/D.05/2021", "17 September 2021", K, "kawancicil.co.id"),
    ("PT Klikcair Magga Jaya", "KlikCair", "KEP-103/D.05/2021", "17 September 2021", K, "klikcair.com"),
    ("PT Ethis Fintek Indonesia", "ETHIS", "KEP-104/D.05/2021", "17 September 2021", S, "ethis.co.id"),
    ("PT Sahabat Mikro Fintek", "SAMIR", "KEP-105/D.05/2021", "17 September 2021", K, "www.samir.co.id"),
    ("PT Plus Ultra Abadi", "UATAS", "KEP-106/D.05/2021", "17 September 2021", K, "www.uatas.id"),
    ("PT Pintar Inovasi Digital", "Asetku", "KEP-123/D.05/2021", "23 Desember 2021", K, "www.asetku.co.id"),
    ("PT Mapan Global Reksa", "Findaya", "KEP-124/D.05/2021", "23 Desember 2021", K, "https://www.findaya.co.id"),
]


def iso(tgl):
    h, b, t = tgl.split()
    return f"{int(t):04d}-{BULAN[b]:02d}-{int(h):02d}"


def main():
    assert len(DATA) == 94, len(DATA)
    assert len({(d[2], iso(d[3])) for d in DATA}) == 94, "nomor izin + tanggal harus unik"
    out = Path(__file__).resolve().parent.parent / "data" / "penyelenggara_berizin.csv"
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["nama", "aplikasi", "jenis", "nomor_izin", "tanggal_izin", "website", "telepon", "tanggal_data", "sumber"])
        for nama, app, izin, tgl, jenis, web in DATA:
            w.writerow([nama, app, jenis, izin, iso(tgl), web, "", TANGGAL_DATA, SUMBER])
    print(f"Menulis {len(DATA)} baris ke {out}")


if __name__ == "__main__":
    main()
