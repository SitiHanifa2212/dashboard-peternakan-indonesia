"""Memuat data bersih dan file peta untuk dashboard.

Fungsi di sini sengaja tidak bergantung pada Streamlit supaya bisa diuji tanpa
menjalankan aplikasi. Caching dilakukan di app.py dengan @st.cache_data.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pandas as pd

from modules import config
from modules.data_cleaning import baku_provinsi

FILE_PROVINSI = config.PROCESSED_DIR / "peternakan_provinsi.csv"
FILE_NASIONAL = config.PROCESSED_DIR / "peternakan_nasional.csv"


class DataTidakDitemukan(FileNotFoundError):
    """Data bersih belum dibuat (preprocessing belum dijalankan)."""


def _cek_ada(path: Path) -> None:
    if not path.exists():
        raise DataTidakDitemukan(
            f"File {path.relative_to(config.ROOT_DIR)} tidak ditemukan. "
            "Jalankan dulu: python scripts/preprocess_dataset.py"
        )


def muat_provinsi() -> pd.DataFrame:
    _cek_ada(FILE_PROVINSI)
    df = pd.read_csv(FILE_PROVINSI)
    df["flag_anomali"] = df["flag_anomali"].fillna("")
    df["angka_sementara"] = df["angka_sementara"].astype(bool)
    df["terdampak_st2023"] = df["terdampak_st2023"].astype(bool)
    return df


def muat_nasional() -> pd.DataFrame:
    _cek_ada(FILE_NASIONAL)
    df = pd.read_csv(FILE_NASIONAL)
    df["angka_sementara"] = df["angka_sementara"].fillna(False).astype(bool)
    df["terdampak_st2023"] = df["terdampak_st2023"].astype(bool)
    return df


def muat_geojson(path: Path = config.GEOJSON_PATH) -> dict:
    """Memuat GeoJSON dan menambahkan properti `provinsi` berisi nama baku.

    Melempar ValueError bila ada nama provinsi di peta yang tidak dikenali, atau bila
    ada provinsi baku yang tidak punya geometri, supaya tidak ada provinsi yang
    diam-diam berwarna abu-abu karena beda ejaan.
    """
    _cek_ada(path)
    geo = json.loads(path.read_text(encoding="utf-8"))
    geo = copy.deepcopy(geo)
    tak_dikenal = []
    for fitur in geo["features"]:
        nama_asli = fitur["properties"].get("PROVINSI")
        nama = baku_provinsi(nama_asli)
        if nama is None:
            tak_dikenal.append(nama_asli)
        fitur["properties"]["provinsi"] = nama
        fitur["id"] = nama
    nama_peta = {f["properties"]["provinsi"] for f in geo["features"]}
    hilang = sorted(set(config.NAMA_PROVINSI_BAKU) - nama_peta)
    if tak_dikenal or hilang:
        raise ValueError(f"Nama provinsi peta tidak cocok. Tak dikenal: {tak_dikenal}; tanpa geometri: {hilang}")
    return geo


def jalur_provinsi(geo: dict) -> dict[str, tuple[list, list]]:
    """Mengubah GeoJSON menjadi koordinat garis tepi per provinsi (bujur, lintang),
    poligon dipisah None. Dipakai untuk menggambar peta sebagai bidang Plotly biasa,
    sehingga peta tidak perlu mengunduh peta dasar dari internet (cdn.plot.ly)."""
    hasil: dict[str, tuple[list, list]] = {}
    for fitur in geo["features"]:
        gm = fitur["geometry"]
        poligon = gm["coordinates"] if gm["type"] == "MultiPolygon" else [gm["coordinates"]]
        xs: list = []
        ys: list = []
        for poli in poligon:
            cincin_luar = poli[0]
            xs.extend([p[0] for p in cincin_luar] + [None])
            ys.extend([p[1] for p in cincin_luar] + [None])
        hasil[fitur["id"]] = (xs, ys)
    return hasil
