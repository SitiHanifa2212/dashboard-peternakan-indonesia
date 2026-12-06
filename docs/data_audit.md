# Laporan Audit Data — Dashboard Peternakan Indonesia

Dibuat otomatis oleh `scripts/audit_dataset.py` pada 2026-12-06.
Semua angka di laporan ini dihitung langsung dari file di `data/raw/` dan `data/processed/`.

## 1. Ringkasan

- **Sumber:** 5 tabel resmi BPS, 45 file Excel, periode 2017–2025, tingkat provinsi.
- **Data bersih:** 5.558 baris provinsi × komoditas × tahun (17 komoditas) dan 153 baris angka nasional.
- **Temuan terpenting:** mulai 2023 BPS menghitung populasi ternak, ayam buras, dan itik dari **Sensus Pertanian 2023**. Deret waktu 11 komoditas terputus. Tidak ada nilai yang diubah; deret dipisah menjadi segmen.
- **Perubahan nilai:** hanya 12 nilai yang diubah (lihat `data/metadata/log_pembersihan.csv`): 11 nol mencurigakan dikosongkan dan 1 total nasional yang tidak konsisten diganti jumlah provinsi.
- **Tidak ada** data yang dikarang, diimputasi, atau dihapus karena terlihat ekstrem.

## 2. Inventaris file mentah

| tabel | jumlah_file | tahun_tersedia | tahun_hilang | tahun_dobel | file_kembar_md5 |
|---|---|---|---|---|---|
| populasi_ternak | 9 | 2017–2025 | [] | [] | [] |
| populasi_unggas | 9 | 2017–2025 | [] | [] | [] |
| produksi_daging_ayam_ras_pedaging | 9 | 2017–2025 | [] | [] | [] |
| produksi_daging_sapi | 9 | 2017–2025 | [] | [] | [] |
| produksi_telur_susu | 9 | 2017–2025 | [] | [] | [] |

Pada unggahan pertama terdapat dua file 2022 yang identik (md5 sama); arsip yang dipakai di sini sudah tidak memuat duplikat. Daftar lengkap file beserta md5 ada di `data/metadata/info_file_mentah.csv`.

## 3. Kondisi awal

Jumlah sel per status (semua tahun, tingkat provinsi, sebelum pembersihan):

| tabel | na_kerahasiaan | tanda_strip | tersedia | tidak_tersedia | total |
|---|---|---|---|---|---|
| populasi_ternak | 66 | 259 | 1.957 | 0 | 2.282 |
| populasi_unggas | 56 | 62 | 1.182 | 4 | 1.304 |
| produksi_daging_ayam_ras_pedaging | 0 | 24 | 318 | 0 | 342 |
| produksi_daging_sapi | 0 | 24 | 318 | 0 | 342 |
| produksi_telur_susu | 0 | 177 | 1.111 | 0 | 1.288 |

Jumlah provinsi per tabel per tahun:

| tabel | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|---|---|
| populasi_ternak | 34 | 34 | 34 | 34 | 38 | 38 | 38 | 38 | 38 |
| populasi_unggas | 34 | 34 | 34 | 34 | 38 | 38 | 38 | 38 | 38 |
| produksi_daging_ayam_ras_pedaging | 38 | 38 | 38 | 38 | 38 | 38 | 38 | 38 | 38 |
| produksi_daging_sapi | 38 | 38 | 38 | 38 | 38 | 38 | 38 | 38 | 38 |
| produksi_telur_susu | 34 | 34 | 34 | 34 | 34 | 38 | 38 | 38 | 38 |

Jumlah provinsi pemekaran Papua yang memiliki angka:

| tabel | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|---|---|
| populasi_ternak | 0 | 0 | 0 | 0 | 0 | 0 | 17 | 18 | 18 |
| populasi_unggas | 0 | 0 | 0 | 0 | 0 | 0 | 13 | 16 | 16 |
| produksi_daging_ayam_ras_pedaging | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 4 | 4 |
| produksi_daging_sapi | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 4 | 4 |
| produksi_telur_susu | 0 | 0 | 0 | 0 | 0 | 0 | 12 | 12 | 12 |

## 4. Masalah yang ditemukan dan keputusan penanganan

| No | Masalah | Bukti | Keputusan | Alasan |
|---|---|---|---|---|
| 1 | Perubahan metode: angka 2023 berbasis Sensus Pertanian 2023 (ST2023) | Catatan kaki BPS di file 2023; sapi potong 17,60 juta (2022) → 10,83 juta (2023) → 13,27 juta (2024) | Nilai tidak diubah. Kolom segmen_seri memisahkan A (2017–2022), B (2023), C (2024–2025) untuk 11 komoditas terdampak | Penurunan 2022→2023 dan lonjakan 2023→2024 berasal dari pergantian metode, bukan perubahan nyata; pertumbuhan hanya sah di dalam satu segmen |
| 2 | Sel NA pada 2023 (kerahasiaan ST2023) | 122 sel; total BPS memuat unit NA sehingga jumlah provinsi lebih kecil dari total (mis. kambing selisih 73,5%) | Dibiarkan kosong (NaN), status na_kerahasiaan. Angka nasional memakai total BPS | Mengisi NA dengan nol atau estimasi akan mengarang data |
| 3 | Total nasional susu 2021 tepat dua kali jumlah provinsi | Total BPS 1.892.776 ton vs jumlah provinsi 946.388 ton (2020: 946.913; 2022: 824.273) | Angka nasional 2021 diganti jumlah provinsi; dicatat di log_pembersihan.csv | Tidak ada sel NA; angka provinsi konsisten dengan 2020 dan 2022, sedangkan total BPS kemungkinan terhitung dua kali |
| 4 | Nol yang mencurigakan | DKI Jakarta daging ayam ras: 8.116 ton (2017), 7.280 ton (2018), lalu 0 sejak 2019; 4 provinsi pemekaran Papua bernilai 0 pada 2023 tetapi berisi angka pada 2024–2025 | 11 sel dikosongkan (status nol_dicurigai), teks asli disimpan | Nol yang muncul setelah/sebelum angka positif lebih mungkin berarti 'tidak dilaporkan terpisah' daripada nol sungguhan |
| 5 | Tanda strip (–) dan titik tiga (...) | 546 sel strip, 4 sel '...' | Disimpan sebagai NaN dengan status tanda_strip / tidak_tersedia, tidak diubah menjadi nol | Strip bisa berarti nihil atau belum dipisahkan (provinsi pemekaran 2017–2022); total nasional tidak berubah karena NaN tidak ikut dijumlah |
| 6 | Provinsi pemekaran Papua (2022) kosong sebelum 2023 | Sebelum 2023, empat provinsi baru tidak tercantum (tabel statis 34 provinsi) atau tercantum dengan tanda strip di semua komoditas | Kolom provinsi_34 memetakan provinsi baru ke induknya untuk perbandingan lintas tahun | Angka provinsi baru masih tergabung dalam Papua/Papua Barat sebelum dipisah |
| 7 | Satuan di nama file berbeda dengan header | 4 file: nama file menyebut 'ribu ekor' atau 'ton', header dan besaran angka menunjukkan ekor dan kg | Satuan mengikuti header kolom. Produksi kg dikonversi ke ton (÷1.000) | Besaran angka konsisten dengan tahun bertetangga yang berlabel ekor/kg |
| 8 | Nama kategori unggas berubah mulai 2023 | Ayam Kampung → Ayam Buras, Ayam Petelur → Ayam Ras Petelur, Ayam Pedaging → Ayam Ras Pedaging; urutan kolom juga berubah | Diselaraskan lewat PEMETAAN_KOMODITAS; label asli disimpan di komoditas_asli | Kolom dibaca berdasarkan nama, bukan posisi, sehingga perubahan urutan tidak menggeser data |
| 9 | Lonjakan antar-tahun di tingkat provinsi (dalam satu segmen) | 29 kasus ≥2x atau ≤0,5x (porsi provinsi ≥1% nasional); 6 di antaranya langsung berbalik tahun berikutnya | Nilai tidak diubah; diberi keterangan di flag_anomali dan akan diberi catatan di dashboard | Sebagian bisa nyata (mis. wabah penyakit babi), sebagian artefak pencatatan; menghapus tanpa bukti melanggar prinsip audit |
| 10 | Angka 2025 bertanda (*) | Porsi sel bertanda (*) pada 2025: populasi_ternak 87%; populasi_unggas 98%; produksi_daging_ayam_ras_pedaging 0%; produksi_daging_sapi 0%; produksi_telur_susu 85% | Tanda dipindah ke kolom angka_sementara; angka dipakai dengan keterangan | Konvensi BPS: (*) lazimnya angka sementara yang dapat direvisi; arti pastinya belum tercantum di file |

## 5. Rincian temuan

### 5.1 Patahan deret waktu karena ST2023

Rasio total nasional terhadap tahun sebelumnya (1,00 = tidak berubah):

| tabel | komoditas | 2021→2022 | 2022→2023 | 2023→2024 | terdampak ST2023 |
|---|---|---|---|---|---|
| populasi_ternak | Babi | 0,94 | 0,63 | 0,86 | ya |
| populasi_ternak | Domba | 0,90 | 0,31 | 2,07 | ya |
| populasi_ternak | Kambing | 0,98 | 0,77 | 1,07 | ya |
| populasi_ternak | Kerbau | 0,95 | 0,42 | 1,61 | ya |
| populasi_ternak | Kuda | 0,96 | 0,19 | 2,00 | ya |
| populasi_ternak | Sapi Perah | 0,87 | 0,92 | 1,06 | ya |
| populasi_ternak | Sapi Potong | 0,98 | 0,61 | 1,23 | ya |
| populasi_unggas | Ayam Buras | 1,01 | 0,32 | 1,71 | ya |
| populasi_unggas | Ayam Ras Pedaging | 1,08 | 1,02 | 1,00 | tidak |
| populasi_unggas | Ayam Ras Petelur | 0,98 | 1,08 | 1,01 | tidak |
| populasi_unggas | Itik dan Itik Manila | 1,00 | 0,59 | 1,31 | ya |
| produksi_daging_ayam_ras_pedaging | Daging Ayam Ras Pedaging | 1,18 | 1,06 | 0,98 | tidak |
| produksi_daging_sapi | Daging Sapi | 1,02 | 1,01 | 0,93 | tidak |
| produksi_telur_susu | Susu Sapi Perah | 0,87 | 0,95 | 1,03 | tidak |
| produksi_telur_susu | Telur Ayam Buras | 1,06 | 0,55 | 1,27 | ya |
| produksi_telur_susu | Telur Ayam Ras Petelur | 1,08 | 1,10 | 1,00 | tidak |
| produksi_telur_susu | Telur Itik | 1,01 | 0,65 | 1,23 | ya |

Komoditas yang bersumber dari laporan perusahaan atau RPH (ayam ras, telur ayam ras, susu, daging) tetap menyambung. Komoditas yang dicacah ST2023 turun tajam pada 2023 lalu naik kembali pada 2024, sehingga 2023 diperlakukan sebagai segmen tersendiri.

### 5.2 Total nasional vs jumlah provinsi

Dari 153 kombinasi komoditas × tahun, 146 cocok sempurna. Yang tidak cocok:

| komoditas | tahun | jumlah_provinsi | total_nasional_bps | selisih_persen | sel_na |
|---|---|---|---|---|---|
| Babi | 2023 | 1.408.019 | 4.245.835 | 66,84 | 14 |
| Domba | 2023 | 1.631.234 | 4.358.322 | 62,57 | 14 |
| Kambing | 2023 | 3.806.120 | 14.374.014 | 73,52 | 20 |
| Kuda | 2023 | 5.163 | 69.868 | 92,61 | 18 |
| Ayam Buras | 2023 | 1.890.389 | 99.047.639 | 98,09 | 31 |
| Itik dan Itik Manila | 2023 | 1.344.477 | 33.436.633 | 95,98 | 25 |
| Susu Sapi Perah | 2021 | 946.388 | 1.892.776 | 50,00 | 0 |

Catatan tambahan: total nasional itik 2020 (56.569.977 ekor) dan 2021 (56.569.983 ekor) hampir identik walaupun angka per provinsi berubah. Jumlah provinsi tetap cocok dengan total, jadi tidak ada nilai yang diubah, tetapi tren itik 2020–2021 sebaiknya dibaca hati-hati.

### 5.3 Satuan di nama file

| tabel | tahun | satuan_di_nama_file | satuan_di_header |
|---|---|---|---|
| populasi_ternak | 2020 | ribu ekor | ekor |
| populasi_unggas | 2020 | ribu ekor | ekor |
| produksi_telur_susu | 2020 | ton | kg |
| produksi_telur_susu | 2021 | ton | kg |

### 5.4 Lonjakan antar-tahun di tingkat provinsi (dalam satu segmen)

Ambang: berubah ≥2x atau ≤0,5x, provinsi dengan porsi ≥1% dari total nasional. `pola_kembali` = langsung berbalik ≥1,5x pada tahun berikutnya. Produksi dalam ton, populasi dalam ekor.

| komoditas | provinsi | tahun_lalu | tahun | nilai_lalu | nilai | rasio | pola_kembali |
|---|---|---|---|---|---|---|---|
| Babi | Kalimantan Barat | 2021 | 2022 | 410.654 | 76.348 | 0,19 | tidak |
| Babi | Sumatera Utara | 2019 | 2020 | 1.073.198 | 188.316 | 0,18 | tidak |
| Kerbau | Aceh | 2017 | 2018 | 171.195 | 85.431 | 0,50 | tidak |
| Kerbau | Jawa Barat | 2017 | 2018 | 102.743 | 42.850 | 0,42 | ya |
| Ayam Ras Pedaging | DI Yogyakarta | 2018 | 2019 | 24.372.273 | 51.245.533 | 2,10 | tidak |
| Ayam Ras Petelur | Aceh | 2017 | 2018 | 283.397 | 3.946.188 | 13,92 | ya |
| Ayam Ras Petelur | Aceh | 2018 | 2019 | 3.946.188 | 871.568 | 0,22 | tidak |
| Ayam Ras Petelur | DI Yogyakarta | 2017 | 2018 | 3.543.348 | 7.717.301 | 2,18 | ya |
| Ayam Ras Petelur | Riau | 2017 | 2018 | 6.556.303 | 2.420.773 | 0,37 | tidak |
| Daging Ayam Ras Pedaging | Aceh | 2018 | 2019 | 18.279 | 36.748 | 2,01 | tidak |
| Daging Ayam Ras Pedaging | DI Yogyakarta | 2018 | 2019 | 26.484 | 56.504 | 2,13 | tidak |
| Daging Sapi | DKI Jakarta | 2019 | 2020 | 19.195 | 7.241 | 0,38 | ya |
| Daging Sapi | DKI Jakarta | 2020 | 2021 | 7.241 | 16.382 | 2,26 | tidak |
| Telur Ayam Buras | Aceh | 2018 | 2019 | 2.333 | 6.196 | 2,66 | tidak |
| Telur Ayam Buras | Bali | 2019 | 2020 | 1.080 | 19.576 | 18,13 | tidak |
| Telur Ayam Buras | Banten | 2019 | 2020 | 7.941 | 18.322 | 2,31 | tidak |
| Telur Ayam Buras | Bengkulu | 2018 | 2019 | 1.178 | 2.474 | 2,10 | tidak |
| Telur Ayam Buras | Jambi | 2019 | 2020 | 6.286 | 15.940 | 2,54 | tidak |
| Telur Ayam Buras | Jawa Barat | 2018 | 2019 | 17.310 | 53.510 | 3,09 | tidak |
| Telur Ayam Buras | Kalimantan Utara | 2019 | 2020 | 752,77 | 4.563 | 6,06 | tidak |
| Telur Ayam Buras | Kepulauan Riau | 2019 | 2020 | 608,89 | 5.272 | 8,66 | tidak |
| Telur Ayam Buras | Lampung | 2019 | 2020 | 8.701 | 54.045 | 6,21 | tidak |
| Telur Ayam Buras | Nusa Tenggara Barat | 2017 | 2018 | 28.771 | 3.425 | 0,12 | tidak |
| Telur Ayam Buras | Papua Barat Daya | 2024 | 2025 | 4.816 | 836,42 | 0,17 | tidak |
| Telur Ayam Buras | Riau | 2017 | 2018 | 2.454 | 14.855 | 6,05 | tidak |
| Telur Ayam Ras Petelur | Aceh | 2017 | 2018 | 3.503 | 57.072 | 16,29 | ya |
| Telur Ayam Ras Petelur | Aceh | 2018 | 2019 | 57.072 | 12.312 | 0,22 | tidak |
| Telur Ayam Ras Petelur | DI Yogyakarta | 2017 | 2018 | 43.801 | 111.613 | 2,55 | ya |
| Telur Ayam Ras Petelur | Riau | 2017 | 2018 | 81.046 | 35.011 | 0,43 | tidak |

Pengamatan: lonjakan telur ayam buras terkonsentrasi pada 2019–2020 di banyak provinsi sekaligus (total nasional naik 45% pada 2020). Pola serentak seperti ini lebih mirip perubahan pencatatan, sehingga telur ayam buras **tidak disarankan** untuk analisis tren.

### 5.5 Nilai ekstrem (Q3 + 3×IQR)

Sebaran antarprovinsi sangat menceng (beberapa provinsi Jawa mendominasi). 143 kombinasi komoditas × tahun memiliki provinsi di atas batas Q3 + 3×IQR. Ini adalah **kondisi nyata konsentrasi produksi**, bukan kesalahan, jadi tidak dihapus. Konsekuensinya: peta dan grafik perlu skala yang tepat (mis. skala log atau kuantil). Rincian: `data/metadata/audit/nilai_ekstrem_iqr.csv`.

### 5.6 Produksi yang dihitung dari populasi

Rasio produksi per ekor dibandingkan antarprovinsi untuk setiap tahun. Koefisien variasi (CV) mendekati 0% berarti semua provinsi memakai **satu koefisien nasional yang sama**, artinya angka produksi diturunkan dari populasi, bukan diukur terpisah.

| populasi | produksi | tahun_cv_di_bawah_1_persen | jumlah_tahun | cv_median_persen |
|---|---|---|---|---|
| Ayam Buras | Telur Ayam Buras | 0 | 9 | 79,66 |
| Ayam Ras Pedaging | Daging Ayam Ras Pedaging | 7 | 9 | 0,00 |
| Ayam Ras Petelur | Telur Ayam Ras Petelur | 9 | 9 | 0,00 |
| Itik dan Itik Manila | Telur Itik | 0 | 9 | 21,63 |
| Sapi Perah | Susu Sapi Perah | 0 | 9 | 52,32 |
| Sapi Potong | Daging Sapi | 0 | 9 | 464,71 |

Konsekuensi: produksi telur ayam ras dan daging ayam ras pada dasarnya adalah populasi ayam ras dikali koefisien tahunan. Hubungan populasi–produksi untuk ayam ras **tidak boleh** disajikan sebagai temuan (hasilnya pasti garis lurus), dan "produktivitas per ekor" ayam ras tidak bermakna antarprovinsi. Pasangan yang masih informatif: sapi perah–susu (produktivitas susu berbeda antarprovinsi) dan sapi potong–daging sapi (daging kemungkinan besar dicatat di lokasi pemotongan/RPH, sedangkan populasi di lokasi pemeliharaan; terlihat dari DKI Jakarta yang punya sedikit sapi potong tetapi produksi daging sapinya besar). Rincian: `data/metadata/audit/rasio_produksi_per_ekor.csv`.

## 6. Kondisi setelah pembersihan

| Pemeriksaan | Sebelum | Sesudah |
|---|---|---|
| Kunci duplikat (tabel, komoditas, provinsi, tahun) | 0 | 0 |
| Nilai negatif | 0 | 0 |
| Sel tidak terbaca | 0 | 0 |
| Nol mencurigakan dibiarkan sebagai angka | 11 | 0 |
| Satuan berbeda dalam satu kelompok | 0 | 0 |
| Angka nasional tidak konsisten tanpa penjelasan | 1 | 0 |
| Baris total INDONESIA tercampur dengan provinsi | 153 | 0 |

Jumlah sel per status setelah pembersihan:

| tabel | na_kerahasiaan | nol_dicurigai | tanda_strip | tersedia | tidak_tersedia | total |
|---|---|---|---|---|---|---|
| populasi_ternak | 66 | 0 | 259 | 1.957 | 0 | 2.282 |
| populasi_unggas | 56 | 0 | 62 | 1.182 | 4 | 1.304 |
| produksi_daging_ayam_ras_pedaging | 0 | 11 | 24 | 307 | 0 | 342 |
| produksi_daging_sapi | 0 | 0 | 24 | 318 | 0 | 342 |
| produksi_telur_susu | 0 | 0 | 177 | 1.111 | 0 | 1.288 |

## 7. Implikasi untuk analisis dan visualisasi

1. **Tren lintas tahun** hanya boleh digambar sebagai satu garis untuk komoditas `Kontinu 2017–2025`: Ayam Ras Pedaging, Ayam Ras Petelur, Daging Ayam Ras Pedaging, Daging Sapi, Susu Sapi Perah, Telur Ayam Ras Petelur.
2. Untuk 11 komoditas terdampak ST2023, garis dipisah per segmen dan pertumbuhan dihitung di dalam segmen (2017→2022, 2024→2025).
3. **Peringkat dan peta per tahun** sah untuk semua komoditas, kecuali sel NA pada 2023 yang ditampilkan sebagai "tidak ditampilkan BPS".
4. Angka nasional selalu diambil dari `peternakan_nasional.csv`, bukan dari menjumlahkan provinsi, agar unit NA 2023 tetap terhitung dan tidak ada penghitungan ganda.
5. Nilai dengan `flag_anomali` tetap ditampilkan dengan catatan pada tooltip.

## 8. Cara mereproduksi

```powershell
python scripts\preprocess_dataset.py
python scripts\audit_dataset.py
```
