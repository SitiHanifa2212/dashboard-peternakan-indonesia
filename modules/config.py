"""Konfigurasi bersama: lokasi folder, daftar provinsi baku, dan pemetaan kategori.

Semua path dibangun relatif terhadap root proyek agar proyek mudah dipindahkan.
"""

from __future__ import annotations

from pathlib import Path

# ---------------------------------------------------------------------------
# Lokasi folder
# ---------------------------------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
METADATA_DIR = DATA_DIR / "metadata"
DOCS_DIR = ROOT_DIR / "docs"
GEOJSON_PATH = RAW_DIR / "geo" / "indonesia-38-provinces.geojson"
ASSETS_DIR = ROOT_DIR / "assets"

# Periode data yang dipakai proyek
TAHUN_AWAL = 2017
TAHUN_AKHIR = 2025

# Tahun pertama angka yang berbasis Sensus Pertanian 2023 (ST2023)
TAHUN_MULAI_ST2023 = 2023

# ---------------------------------------------------------------------------
# Tabel sumber (BPS)
# jenis_format:
#   "statis"  -> tabel statistik per tahun (header: Provinsi | <Kelompok> - <Komoditas> (<Satuan>))
#   "dinamis" -> tabel dinamis satu komoditas (baris judul + satuan + tahun, nama provinsi huruf kapital)
# ---------------------------------------------------------------------------
TABEL_SUMBER = {
    "populasi_ternak": {
        "judul": "Populasi Ternak Menurut Provinsi dan Jenis Ternak",
        "jenis_format": "statis",
        "penerbit": "Badan Pusat Statistik (BPS)",
        "url": "https://www.bps.go.id/id/statistics-table/3/UzJWaVUxZHdWVGxwU1hSd1UxTXZlbmRITjA1Q2R6MDkjMw==/populasi-ternak-menurut-provinsi-dan-jenis-ternak--ekor---2024.html",
    },
    "populasi_unggas": {
        "judul": "Populasi Unggas Menurut Provinsi dan Jenis Unggas",
        "jenis_format": "statis",
        "penerbit": "Badan Pusat Statistik (BPS)",
        "url": "https://www.bps.go.id/id/statistics-table/3/Y2tKeVZYUk1UMDVNV1ROcGFXOW1kblZzZUZrMFp6MDkjMw==/populasi-unggas-menurut-provinsi-dan-jenis-unggas--ekor---2021.html",
    },
    "produksi_telur_susu": {
        "judul": "Produksi Telur Unggas dan Susu Sapi Menurut Provinsi",
        "jenis_format": "statis",
        "penerbit": "Badan Pusat Statistik (BPS)",
        "url": "https://www.bps.go.id/id/statistics-table/3/V0VKcWNtVnhjSFEwZHpWdk1VaHdLMGhZV2pSbVp6MDkjMw==/jumlah-produksi-telur-unggas-dan-susu-sapi-segar-menurut-provinsi--kg---2024.html",
    },
    "produksi_daging_sapi": {
        "judul": "Produksi Daging Sapi menurut Provinsi",
        "jenis_format": "dinamis",
        "penerbit": "Badan Pusat Statistik (BPS)",
        "url": "https://www.bps.go.id/id/statistics-table/2/NDgwIzI=/produksi-daging-sapi-menurut-provinsi.html",
        "kelompok": "Produksi Daging",
        "komoditas": "Daging Sapi",
    },
    "produksi_daging_ayam_ras_pedaging": {
        "judul": "Produksi Daging Ayam Ras Pedaging menurut Provinsi",
        "jenis_format": "dinamis",
        "penerbit": "Badan Pusat Statistik (BPS)",
        "url": "https://www.bps.go.id/id/statistics-table/2/NDg4IzI=/produksi-daging-ayam-ras-pedaging-menurut-provinsi.html",
        "kelompok": "Produksi Daging",
        "komoditas": "Daging Ayam Ras Pedaging",
    },
}

# ---------------------------------------------------------------------------
# Provinsi baku (38 provinsi) beserta wilayah/pulau dan padanan 34 provinsi
# padanan_34: provinsi induk sebelum pemekaran Papua 2022, dipakai untuk
# membandingkan deret waktu secara konsisten.
# ---------------------------------------------------------------------------
PROVINSI = [
    # (nama_baku, wilayah, padanan_34)
    ("Aceh", "Sumatera", "Aceh"),
    ("Sumatera Utara", "Sumatera", "Sumatera Utara"),
    ("Sumatera Barat", "Sumatera", "Sumatera Barat"),
    ("Riau", "Sumatera", "Riau"),
    ("Jambi", "Sumatera", "Jambi"),
    ("Sumatera Selatan", "Sumatera", "Sumatera Selatan"),
    ("Bengkulu", "Sumatera", "Bengkulu"),
    ("Lampung", "Sumatera", "Lampung"),
    ("Kepulauan Bangka Belitung", "Sumatera", "Kepulauan Bangka Belitung"),
    ("Kepulauan Riau", "Sumatera", "Kepulauan Riau"),
    ("DKI Jakarta", "Jawa", "DKI Jakarta"),
    ("Jawa Barat", "Jawa", "Jawa Barat"),
    ("Jawa Tengah", "Jawa", "Jawa Tengah"),
    ("DI Yogyakarta", "Jawa", "DI Yogyakarta"),
    ("Jawa Timur", "Jawa", "Jawa Timur"),
    ("Banten", "Jawa", "Banten"),
    ("Bali", "Bali & Nusa Tenggara", "Bali"),
    ("Nusa Tenggara Barat", "Bali & Nusa Tenggara", "Nusa Tenggara Barat"),
    ("Nusa Tenggara Timur", "Bali & Nusa Tenggara", "Nusa Tenggara Timur"),
    ("Kalimantan Barat", "Kalimantan", "Kalimantan Barat"),
    ("Kalimantan Tengah", "Kalimantan", "Kalimantan Tengah"),
    ("Kalimantan Selatan", "Kalimantan", "Kalimantan Selatan"),
    ("Kalimantan Timur", "Kalimantan", "Kalimantan Timur"),
    ("Kalimantan Utara", "Kalimantan", "Kalimantan Utara"),
    ("Sulawesi Utara", "Sulawesi", "Sulawesi Utara"),
    ("Sulawesi Tengah", "Sulawesi", "Sulawesi Tengah"),
    ("Sulawesi Selatan", "Sulawesi", "Sulawesi Selatan"),
    ("Sulawesi Tenggara", "Sulawesi", "Sulawesi Tenggara"),
    ("Gorontalo", "Sulawesi", "Gorontalo"),
    ("Sulawesi Barat", "Sulawesi", "Sulawesi Barat"),
    ("Maluku", "Maluku", "Maluku"),
    ("Maluku Utara", "Maluku", "Maluku Utara"),
    ("Papua Barat", "Papua", "Papua Barat"),
    ("Papua Barat Daya", "Papua", "Papua Barat"),
    ("Papua", "Papua", "Papua"),
    ("Papua Selatan", "Papua", "Papua"),
    ("Papua Tengah", "Papua", "Papua"),
    ("Papua Pegunungan", "Papua", "Papua"),
]

NAMA_PROVINSI_BAKU = [p[0] for p in PROVINSI]
WILAYAH_PROVINSI = {p[0]: p[1] for p in PROVINSI}
PADANAN_34 = {p[0]: p[2] for p in PROVINSI}
PROVINSI_PEMEKARAN_2022 = ["Papua Barat Daya", "Papua Selatan", "Papua Tengah", "Papua Pegunungan"]

# Variasi penulisan nama provinsi di file BPS -> nama baku
ALIAS_PROVINSI = {
    "KEP. BANGKA BELITUNG": "Kepulauan Bangka Belitung",
    "KEP. RIAU": "Kepulauan Riau",
    "DI YOGYAKARTA": "DI Yogyakarta",
    "D.I. YOGYAKARTA": "DI Yogyakarta",
    "DKI JAKARTA": "DKI Jakarta",
    "DAERAH ISTIMEWA YOGYAKARTA": "DI Yogyakarta",
}

NAMA_TOTAL_NASIONAL = "INDONESIA"

# ---------------------------------------------------------------------------
# Penyelarasan nama komoditas antar-tahun.
# Kunci: (tabel, kelompok_asli, komoditas_asli) -> (kelompok_baku, komoditas_baku)
# BPS mengganti label unggas mulai 2023 (Ayam Kampung -> Ayam Buras, dst.).
# ---------------------------------------------------------------------------
PEMETAAN_KOMODITAS = {
    # Populasi ternak (label tidak berubah 2017-2025)
    ("populasi_ternak", "Populasi Ternak", "Sapi Perah"): ("Populasi Ternak", "Sapi Perah"),
    ("populasi_ternak", "Populasi Ternak", "Sapi Potong"): ("Populasi Ternak", "Sapi Potong"),
    ("populasi_ternak", "Populasi Ternak", "Kerbau"): ("Populasi Ternak", "Kerbau"),
    ("populasi_ternak", "Populasi Ternak", "Kuda"): ("Populasi Ternak", "Kuda"),
    ("populasi_ternak", "Populasi Ternak", "Kambing"): ("Populasi Ternak", "Kambing"),
    ("populasi_ternak", "Populasi Ternak", "Domba"): ("Populasi Ternak", "Domba"),
    ("populasi_ternak", "Populasi Ternak", "Babi"): ("Populasi Ternak", "Babi"),
    # Populasi unggas: label lama (2017-2022) dan label baru (2023-2025)
    ("populasi_unggas", "Populasi Unggas", "Ayam Kampung"): ("Populasi Unggas", "Ayam Buras"),
    ("populasi_unggas", "Populasi Unggas", "Ayam Buras"): ("Populasi Unggas", "Ayam Buras"),
    ("populasi_unggas", "Populasi Unggas", "Ayam Petelur"): ("Populasi Unggas", "Ayam Ras Petelur"),
    ("populasi_unggas", "Populasi Unggas", "Ayam Ras Petelur"): ("Populasi Unggas", "Ayam Ras Petelur"),
    ("populasi_unggas", "Populasi Unggas", "Ayam Pedaging"): ("Populasi Unggas", "Ayam Ras Pedaging"),
    ("populasi_unggas", "Populasi Unggas", "Ayam Ras Pedaging"): ("Populasi Unggas", "Ayam Ras Pedaging"),
    ("populasi_unggas", "Populasi Unggas", "Itik dan itik manila"): ("Populasi Unggas", "Itik dan Itik Manila"),
    # Produksi telur dan susu
    ("produksi_telur_susu", "Produksi Telur Unggas", "Ayam Kampung"): ("Produksi Telur", "Telur Ayam Buras"),
    ("produksi_telur_susu", "Produksi Telur Unggas", "Ayam Buras"): ("Produksi Telur", "Telur Ayam Buras"),
    ("produksi_telur_susu", "Produksi Telur Unggas", "Ayam Petelur"): ("Produksi Telur", "Telur Ayam Ras Petelur"),
    ("produksi_telur_susu", "Produksi Telur Unggas", "Itik"): ("Produksi Telur", "Telur Itik"),
    ("produksi_telur_susu", "Produksi Susu", "Sapi Perah"): ("Produksi Susu", "Susu Sapi Perah"),
}

# ---------------------------------------------------------------------------
# Komoditas yang deret waktunya terputus karena Sensus Pertanian 2023.
# Dasar: catatan kaki BPS di file 2023 (populasi ternak; ayam buras, itik)
# dan rasio total nasional 2023/2022 serta 2024/2023 yang jauh dari 1
# (lihat docs/data_audit.md). Komoditas lain bersumber dari laporan
# perusahaan/RPH dan deretnya tetap menyambung.
# ---------------------------------------------------------------------------
KOMODITAS_TERDAMPAK_ST2023 = {
    "Sapi Perah",
    "Sapi Potong",
    "Kerbau",
    "Kuda",
    "Kambing",
    "Domba",
    "Babi",
    "Ayam Buras",
    "Itik dan Itik Manila",
    "Telur Ayam Buras",
    "Telur Itik",
}

# Segmen deret waktu untuk komoditas terdampak
SEGMEN_PRA = "A: 2017–2022 (sebelum ST2023)"
SEGMEN_ST2023 = "B: 2023 (hasil ST2023)"
SEGMEN_PASCA = "C: 2024–2025 (setelah ST2023)"
SEGMEN_KONTINU = "Kontinu 2017–2025"

# Ambang deteksi lonjakan antar-tahun di tingkat provinsi
FAKTOR_LONJAKAN = 2.0  # naik >= 2x atau turun <= 0,5x
PORSI_MIN_LONJAKAN = 0.01  # hanya provinsi dengan porsi >= 1% dari total nasional

# Satuan baku setelah pembersihan
SATUAN_BAKU = {
    "ekor": ("ekor", 1.0),
    "kg": ("ton", 0.001),
    "ton": ("ton", 1.0),
}

# Simbol BPS
SIMBOL_STRIP = {"–", "-", "—"}  # nihil / tidak ada data
SIMBOL_NA = {"NA"}  # tidak ditampilkan (kerahasiaan ST2023)
SIMBOL_TIDAK_TERSEDIA = {"...", "…"}  # data tidak/belum tersedia
PENANDA_SEMENTARA = "(*)"  # angka sementara (dikonfirmasi saat audit)

# ---------------------------------------------------------------------------
# Catatan kaki baku untuk dashboard (versi formal dan lengkap)
# ---------------------------------------------------------------------------
CATATAN_KAKI = (
    "Sumber: Badan Pusat Statistik (BPS), diolah. Data peternakan dihimpun oleh "
    "Direktorat Jenderal Peternakan dan Kesehatan Hewan, Kementerian Pertanian. "
    "(*) Angka tahun 2025 merupakan angka sementara sebagaimana ditandai dalam tabel "
    "sumber BPS dan dapat berubah pada rilis berikutnya. Mulai tahun 2023, data "
    "populasi ternak (sapi perah, sapi potong, kerbau, kuda, kambing, domba, babi), "
    "ayam buras, dan itik bersumber dari hasil Sensus Pertanian 2023 (ST2023), sehingga "
    "tidak dapat dibandingkan secara langsung dengan angka tahun 2017–2022. Data "
    "populasi ayam ras bersumber dari laporan perusahaan melalui Sistem Perunggasan "
    "Nasional. Sel bertanda NA tidak ditampilkan oleh BPS karena jumlah unit usaha "
    "pemelihara ternak di wilayah tersebut kurang dari tiga. Sejak pemekaran 2022, "
    "data empat provinsi baru di Papua tersedia mulai tahun 2023."
)

# Ikon emoji per komoditas (dipakai di panel samping, KPI, dan judul)
EMOJI_KOMODITAS = {
    "Sapi Potong": "🐂",
    "Sapi Perah": "🐄",
    "Kerbau": "🐃",
    "Kambing": "🐐",
    "Domba": "🐑",
    "Babi": "🐖",
    "Kuda": "🐎",
    "Ayam Buras": "🐓",
    "Ayam Ras Petelur": "🐔",
    "Ayam Ras Pedaging": "🐤",
    "Itik dan Itik Manila": "🦆",
    "Daging Sapi": "🥩",
    "Daging Ayam Ras Pedaging": "🍗",
    "Telur Ayam Ras Petelur": "🥚",
    "Telur Ayam Buras": "🥚",
    "Telur Itik": "🥚",
    "Susu Sapi Perah": "🥛",
}
