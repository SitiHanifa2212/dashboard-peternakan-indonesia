# Sumber Data

Semua data berasal dari **Badan Pusat Statistik (BPS)**, diunduh manual dari situs bps.go.id pada 6 Desember 2026 dalam format Excel (.xlsx). Angka peternakan di tabel BPS dihimpun berjenjang oleh Direktorat Jenderal Peternakan dan Kesehatan Hewan, Kementerian Pertanian. Mulai 2023, populasi ternak, ayam buras, dan itik memakai hasil Sensus Pertanian 2023 (ST2023).

| Folder di `data/raw/` | Tabel BPS | Jenis tabel | Satuan asli | Periode | Tautan |
|---|---|---|---|---|---|
| `populasi_ternak` | Populasi Ternak Menurut Provinsi dan Jenis Ternak | Statis (per tahun) | ekor | 2017–2025 | [bps.go.id](https://www.bps.go.id/id/statistics-table/3/UzJWaVUxZHdWVGxwU1hSd1UxTXZlbmRITjA1Q2R6MDkjMw==/populasi-ternak-menurut-provinsi-dan-jenis-ternak--ekor---2024.html) |
| `populasi_unggas` | Populasi Unggas Menurut Provinsi dan Jenis Unggas | Statis (per tahun) | ekor | 2017–2025 | [bps.go.id](https://www.bps.go.id/id/statistics-table/3/Y2tKeVZYUk1UMDVNV1ROcGFXOW1kblZzZUZrMFp6MDkjMw==/populasi-unggas-menurut-provinsi-dan-jenis-unggas--ekor---2021.html) |
| `produksi_telur_susu` | Produksi Telur Unggas dan Susu Sapi Menurut Provinsi | Statis (per tahun) | kg | 2017–2025 | [bps.go.id](https://www.bps.go.id/id/statistics-table/3/V0VKcWNtVnhjSFEwZHpWdk1VaHdLMGhZV2pSbVp6MDkjMw==/jumlah-produksi-telur-unggas-dan-susu-sapi-segar-menurut-provinsi--kg---2024.html) |
| `produksi_daging_sapi` | Produksi Daging Sapi menurut Provinsi | Dinamis | ton | 2017–2025 | [bps.go.id](https://www.bps.go.id/id/statistics-table/2/NDgwIzI=/produksi-daging-sapi-menurut-provinsi.html) |
| `produksi_daging_ayam_ras_pedaging` | Produksi Daging Ayam Ras Pedaging menurut Provinsi | Dinamis | ton | 2017–2025 | [bps.go.id](https://www.bps.go.id/id/statistics-table/2/NDg4IzI=/produksi-daging-ayam-ras-pedaging-menurut-provinsi.html) |

Catatan:
- Kalau tautan menampilkan "Gagal Memuat Tabel", tambahkan `?year=2024` di ujung alamat atau cari judul tabel lewat menu **Produk → Tabel Statistik**.
- Angka 2025 pada tabel statis bertanda `(*)`. Menurut konvensi BPS, ini lazimnya berarti angka sementara yang masih bisa direvisi.
- Kandidat yang dipertimbangkan lalu ditolak (data pariwisata Jawa Barat, Hotel Booking Demand, Properti BI, dan lain-lain) beserta alasannya dibahas di percakapan Tahap 1. Ringkasnya: dataset pariwisata Disparbud Jabar punya celah data dan perubahan definisi, sedangkan dataset non-Indonesia tidak sesuai arahan dosen.
- Daftar setiap file mentah beserta checksum md5 ada di `data/metadata/info_file_mentah.csv`.

Sitasi yang disarankan:
> Badan Pusat Statistik. (2026). *Populasi Ternak Menurut Provinsi dan Jenis Ternak; Populasi Unggas Menurut Provinsi dan Jenis Unggas; Produksi Telur Unggas dan Susu Sapi Menurut Provinsi; Produksi Daging Sapi menurut Provinsi; Produksi Daging Ayam Ras Pedaging menurut Provinsi*, 2017–2025. Diakses 6 Desember 2026, dari https://www.bps.go.id
