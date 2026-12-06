"""Mengubah file Excel mentah BPS (data/raw) menjadi data bersih (data/processed).

Cara menjalankan (dari root proyek):
    python scripts/preprocess_dataset.py

Keluaran:
    data/processed/peternakan_provinsi.csv  -> satu baris = provinsi x komoditas x tahun
    data/processed/peternakan_nasional.csv  -> satu baris = komoditas x tahun (Indonesia)
    data/metadata/info_file_mentah.csv      -> daftar file mentah + md5 + catatan BPS
    data/metadata/kamus_data.csv            -> definisi setiap kolom
    data/metadata/log_pembersihan.csv       -> setiap perubahan nilai beserta alasannya
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from modules import config  # noqa: E402
from modules import data_cleaning as dc
from modules import data_validation as dv

KOLOM_PROVINSI = [
    "tabel",
    "kelompok",
    "komoditas",
    "komoditas_asli",
    "provinsi",
    "provinsi_34",
    "wilayah",
    "tahun",
    "nilai",
    "satuan",
    "status_nilai",
    "angka_sementara",
    "periode_metode",
    "segmen_seri",
    "terdampak_st2023",
    "flag_anomali",
    "teks_asli",
    "satuan_asli",
    "file_sumber",
]
KOLOM_NASIONAL = [
    "tabel",
    "kelompok",
    "komoditas",
    "tahun",
    "nilai",
    "satuan",
    "sumber_nilai",
    "total_bps",
    "jumlah_provinsi",
    "selisih_persen",
    "sel_terisi",
    "sel_na",
    "angka_sementara",
    "periode_metode",
    "segmen_seri",
    "terdampak_st2023",
]

KAMUS_DATA = [
    ("tabel", "Nama tabel sumber BPS (lihat data/metadata/sumber_data.csv)"),
    (
        "kelompok",
        "Kelompok indikator: Populasi Ternak, Populasi Unggas, Produksi Telur, Produksi Susu, Produksi Daging",
    ),
    ("komoditas", "Nama komoditas yang sudah diselaraskan antar-tahun"),
    ("komoditas_asli", "Nama komoditas persis seperti di file BPS (berubah pada unggas mulai 2023)"),
    ("provinsi", "Nama provinsi baku (38 provinsi)"),
    ("provinsi_34", "Provinsi induk sebelum pemekaran Papua 2022, untuk perbandingan deret waktu"),
    ("wilayah", "Kelompok pulau/wilayah"),
    ("tahun", "Tahun data"),
    ("nilai", "Nilai numerik dalam satuan baku. Kosong (NaN) bila BPS tidak menyediakan angka"),
    ("satuan", "Satuan baku: ekor (populasi) atau ton (produksi; kg sudah dibagi 1.000)"),
    ("status_nilai", "tersedia | tanda_strip (–) | na_kerahasiaan (NA, ST2023) | tidak_tersedia (...) | nol_dicurigai"),
    ("angka_sementara", "True bila angka di file BPS diberi tanda (*)"),
    ("periode_metode", "pra_ST2023 (<=2022) atau pasca_ST2023 (>=2023)"),
    ("segmen_seri", "Segmen deret waktu. Pertumbuhan hanya boleh dihitung di dalam satu segmen"),
    ("terdampak_st2023", "True bila deret komoditas terputus oleh Sensus Pertanian 2023"),
    ("flag_anomali", "Keterangan lonjakan antar-tahun yang mencurigakan (nilai TIDAK diubah)"),
    ("teks_asli", "Isi sel persis seperti di file BPS"),
    ("satuan_asli", "Satuan di header file BPS"),
    ("file_sumber", "Nama file mentah asal nilai"),
    ("sumber_nilai", "(nasional) asal angka nasional yang dipakai: total BPS atau jumlah provinsi"),
    ("total_bps", "(nasional) angka baris INDONESIA di file BPS"),
    ("jumlah_provinsi", "(nasional) jumlah nilai seluruh provinsi"),
    ("selisih_persen", "(nasional) (total_bps - jumlah_provinsi) / total_bps x 100"),
    ("sel_terisi", "(nasional) jumlah provinsi yang memiliki angka"),
    ("sel_na", "(nasional) jumlah provinsi bertanda NA"),
]


def main() -> None:
    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    config.METADATA_DIR.mkdir(parents=True, exist_ok=True)

    print("1/6 Membaca file mentah ...")
    prov, nas, info = dc.baca_semua_mentah()
    prov = dc.tambah_atribut(prov)
    nas = dc.tambah_atribut(nas)

    print("2/6 Menandai nol yang mencurigakan ...")
    prov, nol = dc.tandai_nol_dicurigai(prov)

    print("3/6 Menambahkan segmen deret waktu (ST2023) ...")
    prov = dc.tambah_segmen(prov)

    print("4/6 Mendeteksi lonjakan antar-tahun ...")
    lonjakan = dv.cek_lonjakan(prov, nas, config.FAKTOR_LONJAKAN, config.PORSI_MIN_LONJAKAN)
    lonjakan_dalam_segmen = lonjakan[~lonjakan["lintas_metode"]]
    prov = dc.tambah_flag_lonjakan(prov, lonjakan_dalam_segmen)

    print("5/6 Menyusun angka nasional ...")
    nasional = dc.susun_nasional(prov, nas)

    print("6/6 Menyimpan hasil ...")
    prov = prov.sort_values(["tabel", "komoditas", "provinsi", "tahun"])[KOLOM_PROVINSI]
    nasional = nasional.sort_values(["tabel", "komoditas", "tahun"])[KOLOM_NASIONAL]
    prov.to_csv(config.PROCESSED_DIR / "peternakan_provinsi.csv", index=False)
    nasional.to_csv(config.PROCESSED_DIR / "peternakan_nasional.csv", index=False)

    info_simpan = info.copy()
    for kolom in ("satuan_di_header", "label_komoditas_asli", "provinsi_tak_dikenal"):
        info_simpan[kolom] = info_simpan[kolom].apply(lambda x: " | ".join(map(str, x)))
    info_simpan.to_csv(config.METADATA_DIR / "info_file_mentah.csv", index=False)

    pd.DataFrame(KAMUS_DATA, columns=["kolom", "definisi"]).to_csv(config.METADATA_DIR / "kamus_data.csv", index=False)
    pd.DataFrame(
        [
            {"tabel": k, **{kk: vv for kk, vv in v.items() if kk in ("judul", "penerbit", "url", "jenis_format")}}
            for k, v in config.TABEL_SUMBER.items()
        ]
    ).to_csv(config.METADATA_DIR / "sumber_data.csv", index=False)

    log = []
    for _, r in nol.iterrows():
        log.append(
            {
                "tingkat": "provinsi",
                "tabel": r["tabel"],
                "komoditas": r["komoditas"],
                "provinsi": r["provinsi"],
                "tahun": r["tahun"],
                "nilai_asli": r["teks_asli"],
                "tindakan": "nilai 0 dikosongkan (status nol_dicurigai)",
                "alasan": "provinsi yang sama memiliki angka > 0 di tahun lain",
            }
        )
    for _, r in nasional[nasional["sumber_nilai"].str.startswith("jumlah_provinsi")].iterrows():
        log.append(
            {
                "tingkat": "nasional",
                "tabel": r["tabel"],
                "komoditas": r["komoditas"],
                "provinsi": "INDONESIA",
                "tahun": r["tahun"],
                "nilai_asli": r["total_bps"],
                "tindakan": f"diganti jumlah provinsi = {r['jumlah_provinsi']:.2f}",
                "alasan": f"total BPS selisih {r['selisih_persen']:.2f}% dari jumlah provinsi tanpa sel NA",
            }
        )
    pd.DataFrame(log).to_csv(config.METADATA_DIR / "log_pembersihan.csv", index=False)

    print(f"   provinsi : {len(prov):,} baris -> data/processed/peternakan_provinsi.csv")
    print(f"   nasional : {len(nasional):,} baris -> data/processed/peternakan_nasional.csv")
    print(f"   log      : {len(log)} perubahan nilai -> data/metadata/log_pembersihan.csv")
    print("Selesai.")


if __name__ == "__main__":
    main()
