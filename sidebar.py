"""Panel samping: semua filter dashboard, dikumpulkan dalam satu objek `Filter`."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
import streamlit as st

from modules import components as ui
from modules import config
from modules import data_analysis as da

# Kunci widget yang dikembalikan ke nilai bawaan oleh tombol reset
KUNCI_FILTER = [
    "f_tahun",
    "f_komoditas",
    "f_wilayah",
    "tren_kom",
    "tren_mode",
    "tren_rentang",
    "hm_top",
    "hm_pulau",
    "sc_pair",
    "chg_kecil",
]
PREFIX_SEGMEN = "seg_"
JUMLAH_PROVINSI_HEATMAP = {"Top 10": 10, "Top 15": 15, "Semua": None}


@dataclass
class Filter:
    tahun: int
    komoditas: str
    wilayah: list[str]  # selalu berisi minimal satu wilayah
    wilayah_kosong: bool  # True bila pengguna mengosongkan pilihan wilayah
    tren_komoditas: list[str]
    tren_rentang: tuple[int, int]
    tren_mode: str  # "indeks" atau "ton"
    heatmap_top: int | None
    heatmap_per_pulau: bool
    scatter_pasangan: str
    segmen: str
    tampilkan_provinsi_kecil: bool


def _reset() -> None:
    for kunci in list(st.session_state.keys()):
        if kunci in KUNCI_FILTER or str(kunci).startswith(PREFIX_SEGMEN):
            del st.session_state[kunci]


def _rentang_minimal_dua_tahun(rentang: tuple[int, int], tahun: list[int]) -> tuple[int, int]:
    """Grafik garis butuh minimal dua titik; rentang satu tahun diperlebar satu tahun."""
    awal, akhir = rentang
    if awal != akhir:
        return awal, akhir
    return (awal, awal + 1) if awal == tahun[0] else (awal - 1, akhir)


def tampilkan(prov: pd.DataFrame) -> Filter:
    tahun_tersedia = da.daftar_tahun(prov)
    kelompok = da.kelompok_komoditas(prov)
    opsi_komoditas = [k for daftar in kelompok.values() for k in daftar]
    kelompok_dari = {k: g for g, daftar in kelompok.items() for k in daftar}

    with st.sidebar:
        ui.html(
            "<div class='sb-merek'>🐄 Peternakan Indonesia</div>"
            f"<div class='sb-sub'>Data BPS {tahun_tersedia[0]}–{da.label_tahun(tahun_tersedia[-1])} · 38 provinsi</div>"
        )

        ui.judul_sidebar("Filter utama")
        tahun = st.selectbox(
            "Tahun",
            tahun_tersedia,
            index=len(tahun_tersedia) - 1,
            format_func=da.label_tahun,
            key="f_tahun",
            help="Berlaku untuk KPI, peta, heatmap, dan scatter. 2025* = angka sementara BPS.",
        )
        komoditas = st.selectbox(
            "Komoditas",
            opsi_komoditas,
            index=opsi_komoditas.index("Sapi Potong"),
            key="f_komoditas",
            format_func=lambda k: f"{config.EMOJI_KOMODITAS.get(k, '')} {kelompok_dari[k]} · {k}",
            help="Berlaku untuk KPI, peta, peringkat, dan grafik perubahan.",
        )
        wilayah = st.pills(
            "Wilayah",
            da.SEMUA_WILAYAH,
            selection_mode="multi",
            default=da.SEMUA_WILAYAH,
            key="f_wilayah",
            help="Klik untuk menyalakan atau mematikan wilayah. Kosong = semua wilayah.",
        )

        ui.judul_sidebar("Tren produksi")
        tren_komoditas = st.pills(
            "Komoditas tren",
            da.KOMODITAS_TREN,
            selection_mode="multi",
            default=da.KOMODITAS_TREN,
            format_func=da.label_komoditas,
            key="tren_kom",
        )
        rentang = st.select_slider(
            "Rentang tahun",
            options=tahun_tersedia,
            value=(tahun_tersedia[0], tahun_tersedia[-1]),
            format_func=da.label_tahun,
            key="tren_rentang",
        )
        mode = st.segmented_control(
            "Tampilan",
            ["Ton", "Indeks"],
            default="Indeks",
            key="tren_mode",
            help="Indeks = tahun awal rentang dijadikan 100.",
        )

        ui.judul_sidebar("Heatmap andalan provinsi")
        top = st.segmented_control("Jumlah provinsi", list(JUMLAH_PROVINSI_HEATMAP), default="Top 15", key="hm_top")
        per_pulau = st.toggle("Kelompokkan per pulau", value=False, key="hm_pulau")

        ui.judul_sidebar("Populasi vs produksi")
        pasangan_bawaan = next(iter(da.PASANGAN_SCATTER))
        pasangan = st.segmented_control("Pasangan", list(da.PASANGAN_SCATTER), default=pasangan_bawaan, key="sc_pair")

        ui.judul_sidebar("Perubahan per provinsi")
        segmen_bawaan = da.segmen_bawaan(tahun)
        segmen = st.segmented_control(
            "Periode",
            da.pilihan_segmen(komoditas),
            default=segmen_bawaan,
            key=f"{PREFIX_SEGMEN}{komoditas}_{segmen_bawaan}",  # kunci berubah -> ikut filter tahun/komoditas
            help="Hanya periode dengan metode pendataan yang sama.",
        )
        provinsi_kecil = st.toggle("Tampilkan provinsi dengan porsi < 1%", value=False, key="chg_kecil")

        st.write("")
        st.button("↺ Reset semua filter", on_click=_reset, width="stretch")

    return Filter(
        tahun=tahun,
        komoditas=komoditas,
        wilayah=wilayah or da.SEMUA_WILAYAH,
        wilayah_kosong=not wilayah,
        tren_komoditas=tren_komoditas or [],
        tren_rentang=_rentang_minimal_dua_tahun(rentang, tahun_tersedia),
        tren_mode="indeks" if (mode or "Indeks") == "Indeks" else "ton",
        heatmap_top=JUMLAH_PROVINSI_HEATMAP.get(top or "Top 15", 15),
        heatmap_per_pulau=per_pulau,
        scatter_pasangan=pasangan or pasangan_bawaan,
        segmen=segmen or segmen_bawaan,
        tampilkan_provinsi_kecil=provinsi_kecil,
    )
