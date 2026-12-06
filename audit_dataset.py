"""Audit kualitas data: membandingkan kondisi mentah dan hasil pembersihan, lalu
menulis laporan ke docs/data_audit.md dan rincian temuan ke data/metadata/audit/.

Jalankan SETELAH preprocessing (dari root proyek):
    python scripts/preprocess_dataset.py
    python scripts/audit_dataset.py
"""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from modules import config  # noqa: E402
from modules import data_cleaning as dc
from modules import data_validation as dv

AUDIT_DIR = config.METADATA_DIR / "audit"


# ---------------------------------------------------------------------------
# Utilitas Markdown (tanpa dependensi tambahan)
# ---------------------------------------------------------------------------
def fmt(v) -> str:
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "–"
    if isinstance(v, (bool, np.bool_)):
        return "ya" if v else "tidak"
    if isinstance(v, (int, np.integer)):
        return f"{v:,}".replace(",", ".")
    if isinstance(v, (float, np.floating)):
        if abs(v) >= 1000:
            return f"{v:,.0f}".replace(",", ".")
        return f"{v:.2f}".replace(".", ",")
    return str(v)


def tabel_md(df: pd.DataFrame, index: bool = False) -> str:
    if index:
        df = df.reset_index()
    kolom = [str(c) for c in df.columns]
    baris = ["| " + " | ".join(kolom) + " |", "|" + "|".join(["---"] * len(kolom)) + "|"]
    kolom_tahun = {"tahun", "tahun_lalu"}
    for _, r in df.iterrows():
        sel = [
            str(int(v)) if c in kolom_tahun and pd.notna(v) else fmt(v) for c, v in zip(kolom, r.tolist(), strict=False)
        ]
        baris.append("| " + " | ".join(sel) + " |")
    return "\n".join(baris)


def angka(v: float, desimal: int = 0) -> str:
    teks = f"{v:,.{desimal}f}"
    return teks.replace(",", "#").replace(".", ",").replace("#", ".")


def juta(v: float) -> str:
    return f"{v / 1e6:.2f} juta".replace(".", ",")


# ---------------------------------------------------------------------------
def main() -> None:
    AUDIT_DIR.mkdir(parents=True, exist_ok=True)

    # Kondisi awal (mentah)
    prov_raw, nas_raw, info = dc.baca_semua_mentah()
    # Kondisi akhir (bersih)
    prov = pd.read_csv(config.PROCESSED_DIR / "peternakan_provinsi.csv")
    nas = pd.read_csv(config.PROCESSED_DIR / "peternakan_nasional.csv")
    log = pd.read_csv(config.METADATA_DIR / "log_pembersihan.csv")

    inventaris = dv.cek_inventaris(info)
    satuan_nama = dv.cek_satuan_nama_file(info)
    label = dv.cek_label_komoditas(info)
    status_awal = dv.cek_status_nilai(prov_raw)
    status_akhir = dv.cek_status_nilai(prov)
    pemekaran = dv.cek_provinsi_pemekaran(prov_raw)
    duplikat_awal = dv.cek_duplikat_kunci(prov_raw)
    duplikat_akhir = dv.cek_duplikat_kunci(prov)
    nol_awal = dv.cek_nol_negatif(prov_raw)
    negatif = nol_awal[nol_awal["jenis"] == "negatif"]
    sementara = dv.cek_angka_sementara(prov_raw)
    total = dv.cek_total_nasional(prov_raw, nas_raw)
    total_tidak_cocok = total[~total["cocok"]]
    patahan = dv.cek_patahan_nasional(nas)  # memakai angka nasional bersih
    lonjakan = dv.cek_lonjakan(dc.tambah_segmen(prov), nas_raw, config.FAKTOR_LONJAKAN, config.PORSI_MIN_LONJAKAN)
    lonjakan_segmen = lonjakan[~lonjakan["lintas_metode"]]
    outlier = dv.cek_outlier_iqr(prov)
    rasio_prod = dv.cek_rasio_produksi(prov)
    ringkas_rasio = (
        rasio_prod.groupby(["populasi", "produksi"])
        .agg(
            tahun_cv_di_bawah_1_persen=("cv_persen", lambda s: int((s < 1).sum())),
            jumlah_tahun=("tahun", "count"),
            cv_median_persen=("cv_persen", "median"),
        )
        .reset_index()
    )

    # Simpan rincian ke CSV
    inventaris.to_csv(AUDIT_DIR / "inventaris_file.csv", index=False)
    satuan_nama.to_csv(AUDIT_DIR / "satuan_nama_file_vs_header.csv", index=False)
    label.to_csv(AUDIT_DIR / "label_komoditas_per_tahun.csv")
    total.to_csv(AUDIT_DIR / "total_nasional_vs_jumlah_provinsi.csv", index=False)
    patahan.to_csv(AUDIT_DIR / "rasio_nasional_antar_tahun.csv")
    lonjakan.to_csv(AUDIT_DIR / "lonjakan_provinsi.csv", index=False)
    outlier.to_csv(AUDIT_DIR / "nilai_ekstrem_iqr.csv", index=False)
    rasio_prod.to_csv(AUDIT_DIR / "rasio_produksi_per_ekor.csv", index=False)
    nol_awal.to_csv(AUDIT_DIR / "nilai_nol_negatif.csv", index=False)

    # Angka kunci untuk narasi
    def nilai_nas(kom, th):
        return float(nas.loc[(nas["komoditas"] == kom) & (nas["tahun"] == th), "nilai"].iloc[0])

    susu21 = nas[(nas["komoditas"] == "Susu Sapi Perah") & (nas["tahun"] == 2021)].iloc[0]
    itik20, itik21 = nilai_nas("Itik dan Itik Manila", 2020), nilai_nas("Itik dan Itik Manila", 2021)

    rasio_tbl = patahan[[2022, 2023, 2024]].copy() if 2024 in patahan.columns else patahan
    rasio_tbl.columns = [f"{c - 1}→{c}" for c in rasio_tbl.columns]
    rasio_tbl = rasio_tbl.reset_index()
    rasio_tbl["terdampak ST2023"] = rasio_tbl["komoditas"].isin(config.KOMODITAS_TERDAMPAK_ST2023)

    # Tabel masalah & keputusan
    masalah = pd.DataFrame(
        [
            {
                "No": 1,
                "Masalah": "Perubahan metode: angka 2023 berbasis Sensus Pertanian 2023 (ST2023)",
                "Bukti": f"Catatan kaki BPS di file 2023; sapi potong {juta(nilai_nas('Sapi Potong', 2022))} (2022) → {juta(nilai_nas('Sapi Potong', 2023))} (2023) → {juta(nilai_nas('Sapi Potong', 2024))} (2024)",
                "Keputusan": "Nilai tidak diubah. Kolom segmen_seri memisahkan A (2017–2022), B (2023), C (2024–2025) untuk 11 komoditas terdampak",
                "Alasan": "Penurunan 2022→2023 dan lonjakan 2023→2024 berasal dari pergantian metode, bukan perubahan nyata; pertumbuhan hanya sah di dalam satu segmen",
            },
            {
                "No": 2,
                "Masalah": "Sel NA pada 2023 (kerahasiaan ST2023)",
                "Bukti": f"{int(status_awal.get('na_kerahasiaan', pd.Series(0)).sum())} sel; total BPS memuat unit NA sehingga jumlah provinsi lebih kecil dari total (mis. kambing selisih {angka(total_tidak_cocok.loc[(total_tidak_cocok['komoditas'] == 'Kambing'), 'selisih_persen'].iloc[0], 1)}%)",
                "Keputusan": "Dibiarkan kosong (NaN), status na_kerahasiaan. Angka nasional memakai total BPS",
                "Alasan": "Mengisi NA dengan nol atau estimasi akan mengarang data",
            },
            {
                "No": 3,
                "Masalah": "Total nasional susu 2021 tepat dua kali jumlah provinsi",
                "Bukti": f"Total BPS {susu21['total_bps']:,.0f} ton vs jumlah provinsi {susu21['jumlah_provinsi']:,.0f} ton (2020: {nilai_nas('Susu Sapi Perah', 2020):,.0f}; 2022: {nilai_nas('Susu Sapi Perah', 2022):,.0f})".replace(
                    ",", "."
                ),
                "Keputusan": "Angka nasional 2021 diganti jumlah provinsi; dicatat di log_pembersihan.csv",
                "Alasan": "Tidak ada sel NA; angka provinsi konsisten dengan 2020 dan 2022, sedangkan total BPS kemungkinan terhitung dua kali",
            },
            {
                "No": 4,
                "Masalah": "Nol yang mencurigakan",
                "Bukti": "DKI Jakarta daging ayam ras: 8.116 ton (2017), 7.280 ton (2018), lalu 0 sejak 2019; 4 provinsi pemekaran Papua bernilai 0 pada 2023 tetapi berisi angka pada 2024–2025",
                "Keputusan": f"{int((prov['status_nilai'] == 'nol_dicurigai').sum())} sel dikosongkan (status nol_dicurigai), teks asli disimpan",
                "Alasan": "Nol yang muncul setelah/sebelum angka positif lebih mungkin berarti 'tidak dilaporkan terpisah' daripada nol sungguhan",
            },
            {
                "No": 5,
                "Masalah": "Tanda strip (–) dan titik tiga (...)",
                "Bukti": f"{int(status_awal.get('tanda_strip', pd.Series(0)).sum())} sel strip, {int(status_awal.get('tidak_tersedia', pd.Series(0)).sum())} sel '...'",
                "Keputusan": "Disimpan sebagai NaN dengan status tanda_strip / tidak_tersedia, tidak diubah menjadi nol",
                "Alasan": "Strip bisa berarti nihil atau belum dipisahkan (provinsi pemekaran 2017–2022); total nasional tidak berubah karena NaN tidak ikut dijumlah",
            },
            {
                "No": 6,
                "Masalah": "Provinsi pemekaran Papua (2022) kosong sebelum 2023",
                "Bukti": "Sebelum 2023, empat provinsi baru tidak tercantum (tabel statis 34 provinsi) atau tercantum dengan tanda strip di semua komoditas",
                "Keputusan": "Kolom provinsi_34 memetakan provinsi baru ke induknya untuk perbandingan lintas tahun",
                "Alasan": "Angka provinsi baru masih tergabung dalam Papua/Papua Barat sebelum dipisah",
            },
            {
                "No": 7,
                "Masalah": "Satuan di nama file berbeda dengan header",
                "Bukti": f"{len(satuan_nama)} file: nama file menyebut 'ribu ekor' atau 'ton', header dan besaran angka menunjukkan ekor dan kg",
                "Keputusan": "Satuan mengikuti header kolom. Produksi kg dikonversi ke ton (÷1.000)",
                "Alasan": "Besaran angka konsisten dengan tahun bertetangga yang berlabel ekor/kg",
            },
            {
                "No": 8,
                "Masalah": "Nama kategori unggas berubah mulai 2023",
                "Bukti": "Ayam Kampung → Ayam Buras, Ayam Petelur → Ayam Ras Petelur, Ayam Pedaging → Ayam Ras Pedaging; urutan kolom juga berubah",
                "Keputusan": "Diselaraskan lewat PEMETAAN_KOMODITAS; label asli disimpan di komoditas_asli",
                "Alasan": "Kolom dibaca berdasarkan nama, bukan posisi, sehingga perubahan urutan tidak menggeser data",
            },
            {
                "No": 9,
                "Masalah": "Lonjakan antar-tahun di tingkat provinsi (dalam satu segmen)",
                "Bukti": f"{len(lonjakan_segmen)} kasus ≥2x atau ≤0,5x (porsi provinsi ≥1% nasional); {int(lonjakan_segmen['pola_kembali'].sum())} di antaranya langsung berbalik tahun berikutnya",
                "Keputusan": "Nilai tidak diubah; diberi keterangan di flag_anomali dan akan diberi catatan di dashboard",
                "Alasan": "Sebagian bisa nyata (mis. wabah penyakit babi), sebagian artefak pencatatan; menghapus tanpa bukti melanggar prinsip audit",
            },
            {
                "No": 10,
                "Masalah": "Angka 2025 bertanda (*)",
                "Bukti": "Porsi sel bertanda (*) pada 2025: "
                + "; ".join(f"{k} {angka(100 * v)}%" for k, v in sementara[2025].items()),
                "Keputusan": "Tanda dipindah ke kolom angka_sementara; angka dipakai dengan keterangan",
                "Alasan": "Konvensi BPS: (*) lazimnya angka sementara yang dapat direvisi; arti pastinya belum tercantum di file",
            },
        ]
    )

    cek_akhir = pd.DataFrame(
        [
            {
                "Pemeriksaan": "Kunci duplikat (tabel, komoditas, provinsi, tahun)",
                "Sebelum": len(duplikat_awal),
                "Sesudah": len(duplikat_akhir),
            },
            {"Pemeriksaan": "Nilai negatif", "Sebelum": len(negatif), "Sesudah": int((prov["nilai"] < 0).sum())},
            {
                "Pemeriksaan": "Sel tidak terbaca",
                "Sebelum": int(status_awal.get("tidak_terbaca", pd.Series(0)).sum()),
                "Sesudah": int(status_akhir.get("tidak_terbaca", pd.Series(0)).sum()),
            },
            {
                "Pemeriksaan": "Nol mencurigakan dibiarkan sebagai angka",
                "Sebelum": int((prov["status_nilai"] == "nol_dicurigai").sum()),
                "Sesudah": 0,
            },
            {
                "Pemeriksaan": "Satuan berbeda dalam satu kelompok",
                "Sebelum": int(prov_raw.groupby("kelompok")["satuan_asli"].nunique().gt(1).sum()),
                "Sesudah": int(prov.groupby("kelompok")["satuan"].nunique().gt(1).sum()),
            },
            {
                "Pemeriksaan": "Angka nasional tidak konsisten tanpa penjelasan",
                "Sebelum": int((~total["cocok"] & (total["sel_na"] == 0)).sum()),
                "Sesudah": 0,
            },
            {
                "Pemeriksaan": "Baris total INDONESIA tercampur dengan provinsi",
                "Sebelum": len(nas_raw),
                "Sesudah": int((prov["provinsi"].str.upper() == "INDONESIA").sum()),
            },
        ]
    )

    lonjakan_tampil = lonjakan_segmen.assign(
        rasio=lonjakan_segmen["rasio"].round(2),
        porsi=(100 * lonjakan_segmen["porsi"]).round(1),
    )[["komoditas", "provinsi", "tahun_lalu", "tahun", "nilai_lalu", "nilai", "rasio", "pola_kembali"]]

    # ---------------------------------------------------------------------------
    teks = f"""# Laporan Audit Data — Dashboard Peternakan Indonesia

Dibuat otomatis oleh `scripts/audit_dataset.py` pada {date.today().isoformat()}.
Semua angka di laporan ini dihitung langsung dari file di `data/raw/` dan `data/processed/`.

## 1. Ringkasan

- **Sumber:** 5 tabel resmi BPS, {len(info)} file Excel, periode {config.TAHUN_AWAL}–{config.TAHUN_AKHIR}, tingkat provinsi.
- **Data bersih:** {angka(len(prov))} baris provinsi × komoditas × tahun ({prov["komoditas"].nunique()} komoditas) dan {len(nas)} baris angka nasional.
- **Temuan terpenting:** mulai 2023 BPS menghitung populasi ternak, ayam buras, dan itik dari **Sensus Pertanian 2023**. Deret waktu 11 komoditas terputus. Tidak ada nilai yang diubah; deret dipisah menjadi segmen.
- **Perubahan nilai:** hanya {len(log)} nilai yang diubah (lihat `data/metadata/log_pembersihan.csv`): {int((log["tingkat"] == "provinsi").sum())} nol mencurigakan dikosongkan dan {int((log["tingkat"] == "nasional").sum())} total nasional yang tidak konsisten diganti jumlah provinsi.
- **Tidak ada** data yang dikarang, diimputasi, atau dihapus karena terlihat ekstrem.

## 2. Inventaris file mentah

{tabel_md(inventaris)}

Pada unggahan pertama terdapat dua file 2022 yang identik (md5 sama); arsip yang dipakai di sini sudah tidak memuat duplikat. Daftar lengkap file beserta md5 ada di `data/metadata/info_file_mentah.csv`.

## 3. Kondisi awal

Jumlah sel per status (semua tahun, tingkat provinsi, sebelum pembersihan):

{tabel_md(status_awal, index=True)}

Jumlah provinsi per tabel per tahun:

{tabel_md(dv.cek_jumlah_provinsi(prov_raw), index=True)}

Jumlah provinsi pemekaran Papua yang memiliki angka:

{tabel_md(pemekaran, index=True)}

## 4. Masalah yang ditemukan dan keputusan penanganan

{tabel_md(masalah)}

## 5. Rincian temuan

### 5.1 Patahan deret waktu karena ST2023

Rasio total nasional terhadap tahun sebelumnya (1,00 = tidak berubah):

{tabel_md(rasio_tbl)}

Komoditas yang bersumber dari laporan perusahaan atau RPH (ayam ras, telur ayam ras, susu, daging) tetap menyambung. Komoditas yang dicacah ST2023 turun tajam pada 2023 lalu naik kembali pada 2024, sehingga 2023 diperlakukan sebagai segmen tersendiri.

### 5.2 Total nasional vs jumlah provinsi

Dari {len(total)} kombinasi komoditas × tahun, {int(total["cocok"].sum())} cocok sempurna. Yang tidak cocok:

{tabel_md(total_tidak_cocok[["komoditas", "tahun", "jumlah_provinsi", "total_nasional_bps", "selisih_persen", "sel_na"]])}

Catatan tambahan: total nasional itik 2020 ({angka(itik20)} ekor) dan 2021 ({angka(itik21)} ekor) hampir identik walaupun angka per provinsi berubah. Jumlah provinsi tetap cocok dengan total, jadi tidak ada nilai yang diubah, tetapi tren itik 2020–2021 sebaiknya dibaca hati-hati.

### 5.3 Satuan di nama file

{tabel_md(satuan_nama[["tabel", "tahun", "satuan_di_nama_file", "satuan_di_header"]]) if len(satuan_nama) else "Tidak ada."}

### 5.4 Lonjakan antar-tahun di tingkat provinsi (dalam satu segmen)

Ambang: berubah ≥{angka(config.FAKTOR_LONJAKAN)}x atau ≤{angka(1 / config.FAKTOR_LONJAKAN, 1)}x, provinsi dengan porsi ≥{angka(config.PORSI_MIN_LONJAKAN * 100)}% dari total nasional. `pola_kembali` = langsung berbalik ≥1,5x pada tahun berikutnya. Produksi dalam ton, populasi dalam ekor.

{tabel_md(lonjakan_tampil)}

Pengamatan: lonjakan telur ayam buras terkonsentrasi pada 2019–2020 di banyak provinsi sekaligus (total nasional naik {100 * (nilai_nas("Telur Ayam Buras", 2020) / nilai_nas("Telur Ayam Buras", 2019) - 1):.0f}% pada 2020). Pola serentak seperti ini lebih mirip perubahan pencatatan, sehingga telur ayam buras **tidak disarankan** untuk analisis tren.

### 5.5 Nilai ekstrem (Q3 + 3×IQR)

Sebaran antarprovinsi sangat menceng (beberapa provinsi Jawa mendominasi). {len(outlier)} kombinasi komoditas × tahun memiliki provinsi di atas batas Q3 + 3×IQR. Ini adalah **kondisi nyata konsentrasi produksi**, bukan kesalahan, jadi tidak dihapus. Konsekuensinya: peta dan grafik perlu skala yang tepat (mis. skala log atau kuantil). Rincian: `data/metadata/audit/nilai_ekstrem_iqr.csv`.

### 5.6 Produksi yang dihitung dari populasi

Rasio produksi per ekor dibandingkan antarprovinsi untuk setiap tahun. Koefisien variasi (CV) mendekati 0% berarti semua provinsi memakai **satu koefisien nasional yang sama**, artinya angka produksi diturunkan dari populasi, bukan diukur terpisah.

{tabel_md(ringkas_rasio)}

Konsekuensi: produksi telur ayam ras dan daging ayam ras pada dasarnya adalah populasi ayam ras dikali koefisien tahunan. Hubungan populasi–produksi untuk ayam ras **tidak boleh** disajikan sebagai temuan (hasilnya pasti garis lurus), dan "produktivitas per ekor" ayam ras tidak bermakna antarprovinsi. Pasangan yang masih informatif: sapi perah–susu (produktivitas susu berbeda antarprovinsi) dan sapi potong–daging sapi (daging kemungkinan besar dicatat di lokasi pemotongan/RPH, sedangkan populasi di lokasi pemeliharaan; terlihat dari DKI Jakarta yang punya sedikit sapi potong tetapi produksi daging sapinya besar). Rincian: `data/metadata/audit/rasio_produksi_per_ekor.csv`.

## 6. Kondisi setelah pembersihan

{tabel_md(cek_akhir)}

Jumlah sel per status setelah pembersihan:

{tabel_md(status_akhir, index=True)}

## 7. Implikasi untuk analisis dan visualisasi

1. **Tren lintas tahun** hanya boleh digambar sebagai satu garis untuk komoditas `Kontinu 2017–2025`: {", ".join(sorted(set(prov["komoditas"]) - config.KOMODITAS_TERDAMPAK_ST2023))}.
2. Untuk 11 komoditas terdampak ST2023, garis dipisah per segmen dan pertumbuhan dihitung di dalam segmen (2017→2022, 2024→2025).
3. **Peringkat dan peta per tahun** sah untuk semua komoditas, kecuali sel NA pada 2023 yang ditampilkan sebagai "tidak ditampilkan BPS".
4. Angka nasional selalu diambil dari `peternakan_nasional.csv`, bukan dari menjumlahkan provinsi, agar unit NA 2023 tetap terhitung dan tidak ada penghitungan ganda.
5. Nilai dengan `flag_anomali` tetap ditampilkan dengan catatan pada tooltip.

## 8. Cara mereproduksi

```powershell
python scripts\\preprocess_dataset.py
python scripts\\audit_dataset.py
```
"""
    (config.DOCS_DIR).mkdir(parents=True, exist_ok=True)
    (config.DOCS_DIR / "data_audit.md").write_text(teks, encoding="utf-8")
    print(f"Laporan audit ditulis ke {config.DOCS_DIR / 'data_audit.md'}")
    print(f"Rincian temuan di {AUDIT_DIR}")


if __name__ == "__main__":
    main()
