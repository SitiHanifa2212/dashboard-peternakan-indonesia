# Dashboard Peternakan Indonesia 2017–2025* (UAS Visualisasi Data)

Dashboard interaktif berbasis Streamlit tentang populasi ternak dan produksi pangan hewani di 38 provinsi Indonesia,
memakai data resmi Badan Pusat Statistik (BPS) yang telah diaudit.

## Menjalankan di Windows (PowerShell, Python 3.13)

```powershell
cd peternakan_dashboard
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Browser terbuka di http://localhost:8501. Hentikan dengan Ctrl + C.
Kalau PowerShell menolak `Activate.ps1`, jalankan sekali: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

Data bersih (`data/processed/`) sudah disertakan. Untuk membuat ulang dari file Excel BPS dan menguji:

```powershell
python scripts\preprocess_dataset.py   # Excel BPS -> CSV bersih
python scripts\audit_dataset.py        # menulis docs/data_audit.md
python tests\test_dashboard.py         # pengujian menyeluruh
```

## Struktur proyek

```text
peternakan_dashboard/
├── app.py                     # menyusun halaman (muat data -> filter -> bagian-bagian)
├── requirements.txt           # library yang dibutuhkan
├── pyproject.toml             # info proyek + aturan kerapian kode (ruff)
├── .streamlit/config.toml     # tema komponen Streamlit
├── assets/style.css           # gaya tampilan (banner, kartu, panel samping, animasi)
├── modules/
│   ├── config.py              # lokasi folder, daftar provinsi, pemetaan kategori, catatan kaki
│   ├── data_cleaning.py       # membaca Excel BPS + aturan pembersihan
│   ├── data_validation.py     # pemeriksaan kualitas data
│   ├── data_loader.py         # memuat CSV bersih dan peta
│   ├── data_analysis.py       # KPI, data tiap grafik, judul & interpretasi otomatis
│   ├── visualizations.py      # grafik Plotly
│   ├── theme.py               # palet warna, template Plotly, pemuatan CSS
│   ├── components.py          # potongan antarmuka (banner, kartu KPI, kotak insight, ...)
│   ├── sidebar.py             # panel samping -> objek Filter
│   └── sections.py            # isi halaman, satu fungsi per bagian
├── scripts/
│   ├── preprocess_dataset.py  # data/raw -> data/processed
│   └── audit_dataset.py       # laporan audit kualitas data
├── tests/test_dashboard.py    # pengujian data, fungsi, dan aplikasi
├── data/
│   ├── raw/                   # Excel asli BPS + GeoJSON 38 provinsi (jangan diubah)
│   ├── processed/             # CSV bersih yang dibaca dashboard
│   └── metadata/              # kamus data, sumber, log pembersihan, rincian audit
└── docs/                      # data_sources.md, data_audit.md, theme.md
```

## Sumber

- Data: Badan Pusat Statistik (BPS), diolah. Lihat `docs/data_sources.md`.
- Peta: Deny Herianto, *Indonesia GeoJSON & TopoJSON Maps (38 Provinces)*, CC BY 4.0. Lihat `data/raw/geo/ATRIBUSI.md`.
