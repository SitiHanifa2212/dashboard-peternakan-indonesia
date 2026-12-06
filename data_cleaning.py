"""Membaca file Excel mentah BPS dan mengubahnya ke format tidy (satu baris = satu nilai).

Prinsip pembersihan:
- Tanda strip (–) dan NA TIDAK diubah menjadi nol. Nilainya dibiarkan kosong (NaN)
  dan alasannya dicatat di kolom ``status_nilai``.
- Penanda angka sementara "(*)" dibuang dari angka, lalu dicatat di kolom
  ``angka_sementara``.
- Satuan kg diubah menjadi ton agar semua produksi memakai satuan yang sama.
- Baris total INDONESIA dipisahkan dari baris provinsi supaya tidak terhitung dua kali.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

from modules import config

POLA_TAHUN = re.compile(r"(20\d{2})")


@dataclass
class HasilBaca:
    """Hasil membaca satu file mentah."""

    provinsi: list[dict] = field(default_factory=list)
    nasional: list[dict] = field(default_factory=list)
    info_file: dict = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Utilitas
# ---------------------------------------------------------------------------
def md5_file(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def tahun_dari_nama_file(path: Path) -> int | None:
    temuan = POLA_TAHUN.findall(path.stem)
    return int(temuan[-1]) if temuan else None


def satuan_dari_nama_file(path: Path) -> str | None:
    nama = path.stem.lower()
    for kandidat in ("ribu ekor", "ekor", "kg", "ton"):
        if f"({kandidat})" in nama:
            return kandidat
    return None


def baku_provinsi(nama: str) -> str | None:
    """Mengubah variasi nama provinsi menjadi nama baku. None jika tidak dikenali."""
    if nama is None:
        return None
    teks = str(nama).strip()
    kunci = teks.upper()
    if kunci == config.NAMA_TOTAL_NASIONAL:
        return config.NAMA_TOTAL_NASIONAL
    if kunci in config.ALIAS_PROVINSI:
        return config.ALIAS_PROVINSI[kunci]
    for baku in config.NAMA_PROVINSI_BAKU:
        if baku.upper() == kunci:
            return baku
    return None


def urai_nilai(sel) -> tuple[float, str, bool, str]:
    """Mengurai isi sel menjadi (nilai, status_nilai, angka_sementara, teks_asli).

    status_nilai:
      - "tersedia"         : angka valid (termasuk nol)
      - "tanda_strip"      : sel berisi – (nihil/tidak ada data), disimpan sebagai NaN
      - "na_kerahasiaan"   : sel berisi NA (tidak ditampilkan BPS), disimpan sebagai NaN
      - "tidak_tersedia"   : sel berisi ... (data tidak/belum tersedia), disimpan sebagai NaN
      - "kosong"           : sel kosong
      - "tidak_terbaca"    : teks lain yang tidak bisa diubah ke angka
    """
    if sel is None:
        return np.nan, "kosong", False, ""
    teks_asli = str(sel).strip()
    teks = teks_asli
    sementara = config.PENANDA_SEMENTARA in teks
    teks = teks.replace(config.PENANDA_SEMENTARA, "").strip()
    if teks == "":
        return np.nan, "kosong", sementara, teks_asli
    if teks in config.SIMBOL_STRIP:
        return np.nan, "tanda_strip", sementara, teks_asli
    if teks.upper() in config.SIMBOL_NA:
        return np.nan, "na_kerahasiaan", sementara, teks_asli
    if teks in config.SIMBOL_TIDAK_TERSEDIA:
        return np.nan, "tidak_tersedia", sementara, teks_asli
    try:
        return float(teks), "tersedia", sementara, teks_asli
    except ValueError:
        return np.nan, "tidak_terbaca", sementara, teks_asli


def _baris_tidak_kosong(path: Path) -> list[tuple]:
    ws = openpyxl.load_workbook(path, data_only=True, read_only=True).active
    return [r for r in ws.iter_rows(values_only=True) if any(v is not None for v in r)]


def _adalah_baris_catatan(nilai_pertama) -> bool:
    if nilai_pertama is None:
        return False
    teks = str(nilai_pertama).strip()
    return teks in {"Keterangan", "-", "–"} or teks.startswith("<")


def _ambil_catatan(baris: list[tuple]) -> str:
    catatan = []
    for r in baris:
        teks = str(r[0]).strip() if r[0] is not None else ""
        if teks.startswith("<"):
            bersih = re.sub(r"<[^>]+>", " ", teks)
            bersih = re.sub(r"&quot;", '"', bersih)
            catatan.append(re.sub(r"\s+", " ", bersih).strip())
    return " | ".join(catatan)


# ---------------------------------------------------------------------------
# Pembaca format "statis"
# Header contoh: "Populasi Ternak - Sapi Perah (Ekor)"
#                "Produksi Telur Unggas - Ayam Buras(kg) (Kg)"
# ---------------------------------------------------------------------------
POLA_HEADER_STATIS = re.compile(r"^(?P<kelompok>.+?)\s+-\s+(?P<komoditas>[^(]+?)\s*(\(.*)?$")
POLA_SATUAN = re.compile(r"\(([^()]*)\)\s*$")


def _urai_header_statis(label: str) -> tuple[str, str, str]:
    cocok = POLA_HEADER_STATIS.match(str(label).strip())
    if not cocok:
        raise ValueError(f"Header tidak dikenali: {label!r}")
    satuan = POLA_SATUAN.search(str(label).strip())
    return (
        cocok.group("kelompok").strip(),
        cocok.group("komoditas").strip(),
        satuan.group(1).strip().lower() if satuan else "",
    )


def baca_tabel_statis(path: Path, tabel: str) -> HasilBaca:
    baris = _baris_tidak_kosong(path)
    header = baris[0]
    if str(header[0]).strip() != "Provinsi":
        raise ValueError(f"{path.name}: kolom pertama bukan 'Provinsi'")
    tahun = tahun_dari_nama_file(path)
    kolom = [_urai_header_statis(h) for h in header[1:]]

    hasil = HasilBaca()
    provinsi_tak_dikenal = []
    for r in baris[1:]:
        if _adalah_baris_catatan(r[0]):
            break
        nama = baku_provinsi(r[0])
        if nama is None:
            provinsi_tak_dikenal.append(str(r[0]))
            continue
        for (kelompok_asli, komoditas_asli, satuan_asli), sel in zip(kolom, r[1:], strict=False):
            kunci = (tabel, kelompok_asli, komoditas_asli)
            if kunci not in config.PEMETAAN_KOMODITAS:
                raise KeyError(f"{path.name}: komoditas belum dipetakan {kunci}")
            kelompok, komoditas = config.PEMETAAN_KOMODITAS[kunci]
            satuan_baku, faktor = config.SATUAN_BAKU[satuan_asli]
            nilai, status, sementara, teks_asli = urai_nilai(sel)
            rekaman = {
                "tabel": tabel,
                "kelompok": kelompok,
                "komoditas": komoditas,
                "komoditas_asli": komoditas_asli,
                "tahun": tahun,
                "nilai": nilai * faktor if not np.isnan(nilai) else np.nan,
                "satuan": satuan_baku,
                "satuan_asli": satuan_asli,
                "status_nilai": status,
                "angka_sementara": sementara,
                "teks_asli": teks_asli,
                "file_sumber": path.name,
            }
            if nama == config.NAMA_TOTAL_NASIONAL:
                hasil.nasional.append(rekaman)
            else:
                rekaman["provinsi"] = nama
                hasil.provinsi.append(rekaman)

    hasil.info_file = {
        "tabel": tabel,
        "file": path.name,
        "md5": md5_file(path),
        "tahun": tahun,
        "jumlah_baris_provinsi": len({r["provinsi"] for r in hasil.provinsi}),
        "ada_baris_nasional": bool(hasil.nasional),
        "satuan_di_nama_file": satuan_dari_nama_file(path),
        "satuan_di_header": sorted({k[2] for k in kolom}),
        "label_komoditas_asli": [k[1] for k in kolom],
        "provinsi_tak_dikenal": provinsi_tak_dikenal,
        "catatan_bps": _ambil_catatan(baris),
    }
    return hasil


# ---------------------------------------------------------------------------
# Pembaca format "dinamis" (satu komoditas per file)
# Baris 1: "38 Provinsi" | Baris 2: judul + satuan | Baris 3: tahun | lalu provinsi
# ---------------------------------------------------------------------------
def baca_tabel_dinamis(path: Path, tabel: str) -> HasilBaca:
    baris = _baris_tidak_kosong(path)
    judul = str(baris[1][1])
    satuan = POLA_SATUAN.search(judul)
    satuan_asli = satuan.group(1).strip().lower() if satuan else ""
    tahun_di_tabel = int(str(baris[2][1]).strip())
    tahun_file = tahun_dari_nama_file(path)
    satuan_baku, faktor = config.SATUAN_BAKU[satuan_asli]
    info = config.TABEL_SUMBER[tabel]

    hasil = HasilBaca()
    provinsi_tak_dikenal = []
    for r in baris[3:]:
        if _adalah_baris_catatan(r[0]):
            break
        nama = baku_provinsi(r[0])
        if nama is None:
            provinsi_tak_dikenal.append(str(r[0]))
            continue
        nilai, status, sementara, teks_asli = urai_nilai(r[1])
        rekaman = {
            "tabel": tabel,
            "kelompok": info["kelompok"],
            "komoditas": info["komoditas"],
            "komoditas_asli": info["komoditas"],
            "tahun": tahun_di_tabel,
            "nilai": nilai * faktor if not np.isnan(nilai) else np.nan,
            "satuan": satuan_baku,
            "satuan_asli": satuan_asli,
            "status_nilai": status,
            "angka_sementara": sementara,
            "teks_asli": teks_asli,
            "file_sumber": path.name,
        }
        if nama == config.NAMA_TOTAL_NASIONAL:
            hasil.nasional.append(rekaman)
        else:
            rekaman["provinsi"] = nama
            hasil.provinsi.append(rekaman)

    hasil.info_file = {
        "tabel": tabel,
        "file": path.name,
        "md5": md5_file(path),
        "tahun": tahun_di_tabel,
        "tahun_di_nama_file": tahun_file,
        "jumlah_baris_provinsi": len({r["provinsi"] for r in hasil.provinsi}),
        "ada_baris_nasional": bool(hasil.nasional),
        "satuan_di_nama_file": satuan_dari_nama_file(path),
        "satuan_di_header": [satuan_asli],
        "label_komoditas_asli": [info["komoditas"]],
        "provinsi_tak_dikenal": provinsi_tak_dikenal,
        "catatan_bps": _ambil_catatan(baris),
    }
    return hasil


# ---------------------------------------------------------------------------
# Membaca seluruh folder data/raw
# ---------------------------------------------------------------------------
def baca_semua_mentah(raw_dir: Path = config.RAW_DIR) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Mengembalikan (df_provinsi, df_nasional, df_info_file)."""
    semua_prov, semua_nas, semua_info = [], [], []
    for tabel, info in config.TABEL_SUMBER.items():
        folder = raw_dir / tabel
        for path in sorted(folder.glob("*.xlsx")):
            if info["jenis_format"] == "statis":
                hasil = baca_tabel_statis(path, tabel)
            else:
                hasil = baca_tabel_dinamis(path, tabel)
            semua_prov.extend(hasil.provinsi)
            semua_nas.extend(hasil.nasional)
            semua_info.append(hasil.info_file)
    return pd.DataFrame(semua_prov), pd.DataFrame(semua_nas), pd.DataFrame(semua_info)


def tambah_atribut(df: pd.DataFrame) -> pd.DataFrame:
    """Menambahkan kolom wilayah, padanan 34 provinsi, dan periode metode."""
    df = df.copy()
    if "provinsi" in df.columns:
        df["wilayah"] = df["provinsi"].map(config.WILAYAH_PROVINSI)
        df["provinsi_34"] = df["provinsi"].map(config.PADANAN_34)
    df["periode_metode"] = np.where(df["tahun"] >= config.TAHUN_MULAI_ST2023, "pasca_ST2023", "pra_ST2023")
    return df


# ---------------------------------------------------------------------------
# Aturan pembersihan (dipanggil oleh scripts/preprocess_dataset.py)
# ---------------------------------------------------------------------------
def tandai_nol_dicurigai(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Nol dianggap mencurigakan bila provinsi yang sama punya angka > 0 untuk
    komoditas yang sama di tahun lain. Nilainya dikosongkan (NaN), teks asli tetap disimpan.

    Contoh: DKI Jakarta daging ayam ras 2017–2018 berisi ribuan ton lalu 0 sejak 2019;
    provinsi pemekaran Papua bernilai 0 pada 2023 tetapi berisi angka pada 2024–2025.
    """
    df = df.copy()
    pernah_positif = (
        df[(df["status_nilai"] == "tersedia") & (df["nilai"] > 0)]
        .groupby(["tabel", "komoditas", "provinsi"])
        .size()
        .rename("n_positif")
    )
    df = df.join(pernah_positif, on=["tabel", "komoditas", "provinsi"])
    maska = (df["status_nilai"] == "tersedia") & (df["nilai"] == 0) & (df["n_positif"].fillna(0) > 0)
    temuan = df.loc[maska, ["tabel", "komoditas", "provinsi", "tahun", "teks_asli"]].copy()
    df.loc[maska, "nilai"] = np.nan
    df.loc[maska, "status_nilai"] = "nol_dicurigai"
    return df.drop(columns="n_positif"), temuan


def tambah_segmen(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    terdampak = df["komoditas"].isin(config.KOMODITAS_TERDAMPAK_ST2023)
    df["terdampak_st2023"] = terdampak
    df["segmen_seri"] = config.SEGMEN_KONTINU
    df.loc[terdampak & (df["tahun"] < config.TAHUN_MULAI_ST2023), "segmen_seri"] = config.SEGMEN_PRA
    df.loc[terdampak & (df["tahun"] == config.TAHUN_MULAI_ST2023), "segmen_seri"] = config.SEGMEN_ST2023
    df.loc[terdampak & (df["tahun"] > config.TAHUN_MULAI_ST2023), "segmen_seri"] = config.SEGMEN_PASCA
    return df


def tambah_flag_lonjakan(df: pd.DataFrame, lonjakan: pd.DataFrame) -> pd.DataFrame:
    """Menambahkan kolom flag_anomali dari hasil cek_lonjakan (hanya dalam satu segmen)."""
    df = df.copy()
    df["flag_anomali"] = ""
    for _, r in lonjakan.iterrows():
        teks = f"berubah {r['rasio']:.2f}x dari {int(r['tahun_lalu'])}"
        if r["pola_kembali"]:
            teks += ", lalu berbalik pada tahun berikutnya"
        maska = (
            (df["tabel"] == r["tabel"])
            & (df["komoditas"] == r["komoditas"])
            & (df["provinsi"] == r["provinsi"])
            & (df["tahun"] == r["tahun"])
        )
        df.loc[maska, "flag_anomali"] = teks
    return df


def susun_nasional(df_prov: pd.DataFrame, df_nas: pd.DataFrame) -> pd.DataFrame:
    """Menentukan angka nasional yang dipakai.

    - Total BPS cocok dengan jumlah provinsi -> pakai total BPS.
    - Tidak cocok karena ada sel NA (kerahasiaan ST2023) -> pakai total BPS, karena
      total BPS sudah memasukkan unit NA yang tidak ditampilkan per provinsi.
    - Tidak cocok tanpa sel NA -> pakai jumlah provinsi dan catat alasannya.
    """
    jumlah = (
        df_prov.groupby(["tabel", "kelompok", "komoditas", "tahun"])
        .agg(
            jumlah_provinsi=("nilai", "sum"),
            sel_na=("status_nilai", lambda s: int((s == "na_kerahasiaan").sum())),
            sel_terisi=("status_nilai", lambda s: int((s == "tersedia").sum())),
        )
        .reset_index()
    )
    nas = df_nas[["tabel", "komoditas", "tahun", "nilai", "satuan", "angka_sementara"]].rename(
        columns={"nilai": "total_bps"}
    )
    g = jumlah.merge(nas, on=["tabel", "komoditas", "tahun"], how="left")
    g["selisih_persen"] = 100 * (g["total_bps"] - g["jumlah_provinsi"]) / g["total_bps"]
    cocok = g["selisih_persen"].abs() < 0.01
    ada_na = g["sel_na"] > 0
    g["nilai"] = np.where(cocok | ada_na, g["total_bps"], g["jumlah_provinsi"])
    g["sumber_nilai"] = np.select(
        [cocok, ada_na],
        ["total_bps (cocok dengan jumlah provinsi)", "total_bps (memuat unit NA)"],
        default="jumlah_provinsi (total BPS tidak konsisten)",
    )
    return tambah_segmen(tambah_atribut(g))
