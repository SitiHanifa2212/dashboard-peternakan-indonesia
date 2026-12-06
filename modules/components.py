"""Komponen antarmuka (potongan HTML) yang dipakai berulang di dashboard.

Semua gaya ada di assets/style.css; modul ini hanya menyusun struktur HTML-nya.
"""

from __future__ import annotations

import streamlit as st

# Hewan di banner berjalan berbaris dengan kecepatan sama dan jarak tetap, sehingga tidak
# pernah saling menumpuk. Bila animasi dimatikan di sistem, mereka berdiri berjajar rapi.
HEWAN_BANNER = ["🐄", "🐓", "🐐", "🦆", "🐃", "🐑", "🐔"]


def html(isi: str) -> None:
    st.markdown(isi, unsafe_allow_html=True)


def banner(judul: str, subjudul: str, chip_filter: dict[str, str]) -> None:
    """Banner utama bergradasi dengan ringkasan filter aktif dan hewan berjalan."""
    chip = "".join(f"<span>{label} <b>{nilai}</b></span>" for label, nilai in chip_filter.items())
    hewan = "".join(
        f"<div class='hewan hw{i}'><span>{emoji}</span></div>" for i, emoji in enumerate(HEWAN_BANNER, start=1)
    )
    html(
        "<div class='hero'><div class='matahari'></div><div class='awan awan-1'></div><div class='awan awan-2'></div>"
        "<div class='label-atas'>Dashboard Visualisasi Data · Sektor Peternakan</div>"
        f"<div class='judul-utama'>{judul}</div><div class='subjudul'>{subjudul}</div>"
        f"<div class='filter-aktif'>{chip}<span class='filter-petunjuk'>← Ubah filter di panel kiri</span></div>"
        f"<div class='padang' aria-hidden='true'>{hewan}</div></div>"
    )


def kartu_kpi(
    aksen: str,
    ikon: str,
    label: str,
    nilai: str,
    catatan: str = "",
    satuan: str = "",
    netral: bool = False,
    kecil: bool = False,
) -> None:
    """Kartu KPI. `netral=True` menampilkan nilai '–' dan catatan dalam kotak biru keabuan (bukan error)."""
    kelas_nilai = "kpi-nilai" + (" kecil" if kecil else "") + (" kosong" if netral else "")
    teks_satuan = f"<span class='kpi-satuan'>{satuan}</span>" if satuan else ""
    teks_catatan = f"<div class='{'kpi-netral' if netral else 'kpi-catatan'}'>{catatan}</div>" if catatan else ""
    html(
        f"<div class='kartu-kpi aksen-{aksen}'><div class='kpi-ikon'>{ikon}</div>"
        f"<div class='kpi-label'>{label}</div><div class='{kelas_nilai}'>{nilai}{teks_satuan}</div>{teks_catatan}</div>"
    )


def kepala_bagian(label: str, judul: str, nomor: int | None = None) -> None:
    lencana = f"<span class='lencana'>{nomor}</span>" if nomor is not None else ""
    html(
        f"<div class='bagian'><div class='nomor-bagian'>{label}</div>"
        f"<div class='pertanyaan'>{lencana}{judul}</div></div>"
    )


def judul_grafik(teks: str) -> None:
    html(f"<div class='judul-grafik'>{teks}</div>")


def subjudul_grafik(teks: str) -> None:
    html(f"<div class='subjudul-grafik'>{teks}</div>")


def sumber(teks: str = "Sumber: BPS, diolah.") -> None:
    html(f"<div class='sumber'>{teks}</div>")


def insight(isi: str) -> None:
    html(f"<div class='kotak-insight'>{isi}</div>")


def catatan(isi: str) -> None:
    html(f"<div class='kotak-catatan'>{isi}</div>")


def kartu_temuan(aksen: str, ikon: str, angka: str, judul: str, teks: str) -> None:
    html(
        f"<div class='temuan aksen-{aksen}'><span class='temuan-ikon'>{ikon}</span>"
        f"<div class='temuan-angka'>{angka}</div><div class='temuan-judul'>{judul}</div>"
        f"<div class='temuan-teks'>{teks}</div></div>"
    )


def judul_sidebar(teks: str) -> None:
    html(f"<div class='sb-judul'>{teks}</div>")
