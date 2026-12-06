"""Fungsi pemeriksaan kualitas data. Setiap fungsi mengembalikan DataFrame temuan."""

from __future__ import annotations

import numpy as np
import pandas as pd

from modules import config

KUNCI = ["tabel", "komoditas", "provinsi", "tahun"]


# ---------------------------------------------------------------------------
# 1. Inventaris file
# ---------------------------------------------------------------------------
def cek_inventaris(info: pd.DataFrame) -> pd.DataFrame:
    """Kelengkapan tahun, file kembar (md5 sama), dan kecocokan satuan nama file vs header."""
    baris = []
    tahun_wajib = set(range(config.TAHUN_AWAL, config.TAHUN_AKHIR + 1))
    for tabel, grup in info.groupby("tabel"):
        tahun_ada = set(grup["tahun"].dropna().astype(int))
        kembar = grup[grup.duplicated("md5", keep=False)]["file"].tolist()
        tahun_dobel = grup[grup.duplicated("tahun", keep=False)]["tahun"].tolist()
        baris.append(
            {
                "tabel": tabel,
                "jumlah_file": len(grup),
                "tahun_tersedia": f"{min(tahun_ada)}–{max(tahun_ada)}",
                "tahun_hilang": sorted(tahun_wajib - tahun_ada),
                "tahun_dobel": sorted(set(tahun_dobel)),
                "file_kembar_md5": kembar,
            }
        )
    return pd.DataFrame(baris)


def cek_satuan_nama_file(info: pd.DataFrame) -> pd.DataFrame:
    """Daftar file yang satuan di nama filenya berbeda dengan satuan di header kolom."""
    temuan = []
    for _, r in info.iterrows():
        satuan_nama = r["satuan_di_nama_file"]
        satuan_header = r["satuan_di_header"]
        if isinstance(satuan_nama, str) and satuan_nama not in satuan_header:
            temuan.append(
                {
                    "tabel": r["tabel"],
                    "tahun": r["tahun"],
                    "file": r["file"],
                    "satuan_di_nama_file": satuan_nama,
                    "satuan_di_header": ", ".join(satuan_header),
                }
            )
    return pd.DataFrame(temuan)


def cek_label_komoditas(info: pd.DataFrame) -> pd.DataFrame:
    """Label komoditas asli per tabel per tahun untuk melihat perubahan kategori."""
    return info.assign(label=info["label_komoditas_asli"].apply(lambda x: " | ".join(x))).pivot_table(
        index="tabel", columns="tahun", values="label", aggfunc="first"
    )


# ---------------------------------------------------------------------------
# 2. Struktur, duplikat, status nilai
# ---------------------------------------------------------------------------
def cek_jumlah_provinsi(df: pd.DataFrame) -> pd.DataFrame:
    return df.groupby(["tabel", "tahun"])["provinsi"].nunique().unstack()


def cek_duplikat_kunci(df: pd.DataFrame) -> pd.DataFrame:
    return df[df.duplicated(KUNCI, keep=False)].sort_values(KUNCI)


def cek_status_nilai(df: pd.DataFrame) -> pd.DataFrame:
    return df.groupby(["tabel", "status_nilai"]).size().unstack(fill_value=0).assign(total=lambda x: x.sum(axis=1))


def cek_provinsi_pemekaran(df: pd.DataFrame) -> pd.DataFrame:
    """Status sel empat provinsi hasil pemekaran Papua per tahun."""
    sub = df[df["provinsi"].isin(config.PROVINSI_PEMEKARAN_2022)]
    return (
        sub.assign(ada_angka=sub["status_nilai"].eq("tersedia"))
        .groupby(["tabel", "tahun"])["ada_angka"]
        .sum()
        .unstack(fill_value=0)
    )


def cek_nol_negatif(df: pd.DataFrame) -> pd.DataFrame:
    sub = df[(df["status_nilai"] == "tersedia") & (df["nilai"] <= 0)]
    return sub[KUNCI + ["nilai", "satuan", "teks_asli"]].assign(jenis=np.where(sub["nilai"] < 0, "negatif", "nol"))


def cek_angka_sementara(df: pd.DataFrame) -> pd.DataFrame:
    return df.groupby(["tabel", "tahun"])["angka_sementara"].mean().unstack().round(3)


# ---------------------------------------------------------------------------
# 3. Kesesuaian jumlah provinsi dengan total nasional
# ---------------------------------------------------------------------------
def cek_total_nasional(df_prov: pd.DataFrame, df_nas: pd.DataFrame) -> pd.DataFrame:
    jumlah = (
        df_prov.groupby(["tabel", "komoditas", "tahun"])
        .agg(
            jumlah_provinsi=("nilai", "sum"),
            sel_na=("status_nilai", lambda s: int((s == "na_kerahasiaan").sum())),
            sel_tidak_tersedia=("status_nilai", lambda s: int((s == "tidak_tersedia").sum())),
        )
        .reset_index()
    )
    nas = df_nas[["tabel", "komoditas", "tahun", "nilai"]].rename(columns={"nilai": "total_nasional_bps"})
    gabung = jumlah.merge(nas, on=["tabel", "komoditas", "tahun"], how="outer")
    gabung["selisih"] = gabung["total_nasional_bps"] - gabung["jumlah_provinsi"]
    gabung["selisih_persen"] = 100 * gabung["selisih"] / gabung["total_nasional_bps"]
    gabung["cocok"] = gabung["selisih_persen"].abs() < 0.01
    return gabung.sort_values(["tabel", "komoditas", "tahun"])


# ---------------------------------------------------------------------------
# 4. Patahan deret waktu (perubahan metode)
# ---------------------------------------------------------------------------
def cek_patahan_nasional(df_nas: pd.DataFrame) -> pd.DataFrame:
    """Rasio total nasional tahun t terhadap t-1. Rasio jauh dari 1 menandai patahan."""
    nas = df_nas.sort_values("tahun").copy()
    nas["rasio_thd_tahun_lalu"] = nas["nilai"] / nas.groupby(["tabel", "komoditas"])["nilai"].shift(1)
    return nas.pivot_table(index=["tabel", "komoditas"], columns="tahun", values="rasio_thd_tahun_lalu").round(3)


# ---------------------------------------------------------------------------
# 5. Lonjakan / nilai ekstrem di tingkat provinsi
# ---------------------------------------------------------------------------
def cek_lonjakan(
    df_prov: pd.DataFrame,
    df_nas: pd.DataFrame,
    faktor: float = 2.0,
    porsi_min: float = 0.01,
) -> pd.DataFrame:
    """Menandai perubahan antar-tahun >= `faktor` kali (naik) atau <= 1/`faktor` (turun).

    Hanya provinsi yang porsinya >= `porsi_min` dari total nasional (di salah satu
    dari dua tahun) yang diperiksa, agar provinsi dengan angka sangat kecil tidak
    membanjiri daftar. Perpindahan antar-segmen ST2023 ditandai `lintas_metode`.
    Pola "naik-turun kembali" (atau sebaliknya) dalam tiga tahun berturut-turut
    ditandai sebagai `pola_kembali` karena lebih mungkin artefak pencatatan.
    """
    nas = df_nas.set_index(["tabel", "komoditas", "tahun"])["nilai"]
    d = df_prov[df_prov["status_nilai"] == "tersedia"].sort_values("tahun").copy()
    d["nilai_lalu"] = d.groupby(["tabel", "komoditas", "provinsi"])["nilai"].shift(1)
    d["tahun_lalu"] = d.groupby(["tabel", "komoditas", "provinsi"])["tahun"].shift(1)
    d["nilai_depan"] = d.groupby(["tabel", "komoditas", "provinsi"])["nilai"].shift(-1)
    d = d[(d["tahun"] - d["tahun_lalu"]) == 1]
    d = d[(d["nilai_lalu"] > 0) & (d["nilai"] > 0)]
    d["rasio"] = d["nilai"] / d["nilai_lalu"]
    d["porsi"] = d.apply(
        lambda r: max(
            r["nilai"] / nas.get((r["tabel"], r["komoditas"], r["tahun"]), np.nan),
            r["nilai_lalu"] / nas.get((r["tabel"], r["komoditas"], r["tahun"] - 1), np.nan),
        ),
        axis=1,
    )
    d = d[(d["porsi"] >= porsi_min) & ((d["rasio"] >= faktor) | (d["rasio"] <= 1 / faktor))]
    d["rasio_berikut"] = d["nilai_depan"] / d["nilai"]
    d["pola_kembali"] = ((d["rasio"] >= faktor) & (d["rasio_berikut"] <= 1 / 1.5)) | (
        (d["rasio"] <= 1 / faktor) & (d["rasio_berikut"] >= 1.5)
    )
    # Perpindahan antar-segmen (2022->2023 dan 2023->2024) pada komoditas terdampak ST2023
    d["lintas_metode"] = d["komoditas"].isin(config.KOMODITAS_TERDAMPAK_ST2023) & d["tahun"].isin(
        [config.TAHUN_MULAI_ST2023, config.TAHUN_MULAI_ST2023 + 1]
    )
    kolom = [
        "tabel",
        "komoditas",
        "provinsi",
        "tahun_lalu",
        "tahun",
        "nilai_lalu",
        "nilai",
        "rasio",
        "rasio_berikut",
        "pola_kembali",
        "lintas_metode",
        "porsi",
    ]
    d["tahun_lalu"] = d["tahun_lalu"].astype(int)
    return d[kolom].sort_values(["tabel", "komoditas", "provinsi", "tahun"])


def cek_outlier_iqr(df_prov: pd.DataFrame) -> pd.DataFrame:
    """Jumlah nilai di atas Q3 + 3*IQR per komoditas-tahun (informasi sebaran, bukan dasar menghapus)."""
    d = df_prov[df_prov["status_nilai"] == "tersedia"]
    hasil = []
    for (tabel, kom, th), g in d.groupby(["tabel", "komoditas", "tahun"]):
        q1, q3 = g["nilai"].quantile([0.25, 0.75])
        batas = q3 + 3 * (q3 - q1)
        atas = g[g["nilai"] > batas].sort_values("nilai", ascending=False)
        if len(atas):
            hasil.append(
                {
                    "tabel": tabel,
                    "komoditas": kom,
                    "tahun": th,
                    "jumlah_ekstrem": len(atas),
                    "provinsi_ekstrem": ", ".join(atas["provinsi"].head(5)),
                }
            )
    return pd.DataFrame(hasil)


# ---------------------------------------------------------------------------
# 6. Apakah produksi diturunkan dari populasi dengan koefisien tetap?
# ---------------------------------------------------------------------------
PASANGAN_POPULASI_PRODUKSI = [
    ("Ayam Ras Petelur", "Telur Ayam Ras Petelur"),
    ("Ayam Ras Pedaging", "Daging Ayam Ras Pedaging"),
    ("Ayam Buras", "Telur Ayam Buras"),
    ("Itik dan Itik Manila", "Telur Itik"),
    ("Sapi Perah", "Susu Sapi Perah"),
    ("Sapi Potong", "Daging Sapi"),
]


def cek_rasio_produksi(df_prov: pd.DataFrame) -> pd.DataFrame:
    """Rasio produksi (kg) per ekor antarprovinsi per tahun.

    Koefisien variasi (CV) mendekati 0 berarti produksi tiap provinsi dihitung
    dari populasi dikali satu koefisien nasional, sehingga produksi tidak membawa
    informasi baru dibanding populasi.
    """
    ok = df_prov[(df_prov["status_nilai"] == "tersedia") & (df_prov["nilai"] > 0)]
    hasil = []
    for pop, prod in PASANGAN_POPULASI_PRODUKSI:
        x = ok[ok["komoditas"] == pop].set_index(["provinsi", "tahun"])["nilai"]
        y = ok[ok["komoditas"] == prod].set_index(["provinsi", "tahun"])["nilai"]
        j = pd.concat([x, y], axis=1, keys=["populasi", "produksi"], join="inner")
        rasio = (j["produksi"] * 1000 / j["populasi"]).groupby(level="tahun")
        for th, r in rasio:
            hasil.append(
                {
                    "populasi": pop,
                    "produksi": prod,
                    "tahun": th,
                    "n_provinsi": len(r),
                    "median_kg_per_ekor": r.median(),
                    "cv_persen": 100 * r.std() / r.mean(),
                }
            )
    return pd.DataFrame(hasil)
