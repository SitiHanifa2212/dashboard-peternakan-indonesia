"""Tema visual: palet warna, template Plotly, dan pemuatan CSS.

Semua warna data sudah diuji dengan validator palet (lightness, chroma, pemisahan
untuk buta warna protan/deutan, dan kontras terhadap latar). Hasilnya dicatat di
docs/theme.md. Jangan mengganti warna tanpa menguji ulang.
"""

from __future__ import annotations

from functools import lru_cache

import plotly.graph_objects as go
import plotly.io as pio

from modules import config

# ---------------------------------------------------------------------------
# Warna antarmuka
# ---------------------------------------------------------------------------
LATAR = "#FBFAF6"  # latar halaman & grafik (putih gading)
PANEL = "#FFFFFF"  # kartu
GARIS_PANEL = "#E4E2DA"  # batas kartu
TEKS_UTAMA = "#1F2A24"
TEKS_SEKUNDER = "#5F6B63"
TEKS_LEMAH = "#687169"
AKSEN = "#176938"  # hijau merek
AKSEN_LEMBUT = "#E8F3EA"
INFO_LEMBUT = "#EEF3F8"  # catatan netral (biru keabuan), bukan warna error
INFO_TEKS = "#3D5A73"
HIJAU_TUA = "#0E4926"  # gradasi banner
HIJAU_MUDA = "#2C894E"
SIDEBAR = "#EAF2EB"
GRID = "#ECEAE3"
SUMBU = "#C9C6BC"
ABU_TIDAK_ADA = "#D6D4CC"  # provinsi tanpa data / NA

# ---------------------------------------------------------------------------
# Warna data
# ---------------------------------------------------------------------------
# Kategorikal, urutan tetap (lulus uji CVD untuk pasangan berdekatan; garis selalu diberi label langsung)
KATEGORIKAL = ["#118A4E", "#2F6DB5", "#C4660F", "#9C3D8F"]

# Warna mengikuti komoditas, bukan urutan, agar tidak berubah saat filter mengubah jumlah garis
WARNA_KOMODITAS_TREN = {
    "Telur Ayam Ras Petelur": KATEGORIKAL[0],
    "Daging Ayam Ras Pedaging": KATEGORIKAL[1],
    "Daging Sapi": KATEGORIKAL[2],
    "Susu Sapi Perah": KATEGORIKAL[3],
}

# Sekuensial satu warna (hijau), terang -> gelap, untuk peta dan heatmap
SEKUENSIAL = ["#D3F1D9", "#AADCB6", "#7CC490", "#4EA86B", "#2C894E", "#176938", "#0E4926"]

# Scatter: di atas / di bawah garis acuan (lulus uji semua pasangan)
SCATTER_ATAS = "#C4660F"
SCATTER_BAWAH = "#2F6DB5"
SCATTER_NETRAL = "#A3ABA5"

# Bar divergen: naik / turun (lulus uji semua pasangan)
NAIK = "#2F6DB5"
TURUN = "#C2502F"

FONT = "Inter, 'Source Sans Pro', 'Segoe UI', sans-serif"


def skala_sekuensial() -> list[list]:
    """Colorscale Plotly kontinu dari palet sekuensial."""
    n = len(SEKUENSIAL) - 1
    return [[i / n, c] for i, c in enumerate(SEKUENSIAL)]


def skala_diskret(jumlah_kelas: int) -> list[list]:
    """Colorscale bertingkat untuk nilai kelas 0..k-1 (dipakai legenda peta)."""
    warna = SEKUENSIAL[-jumlah_kelas:]
    k = len(warna)
    skala = []
    for i, c in enumerate(warna):
        skala += [[i / k, c], [(i + 1) / k, c]]
    return skala


# ---------------------------------------------------------------------------
# Template Plotly
# ---------------------------------------------------------------------------
def daftarkan_template() -> None:
    sumbu = dict(
        automargin=True,
        gridcolor=GRID,
        linecolor=SUMBU,
        tickcolor=SUMBU,
        zeroline=False,
        title=dict(font=dict(size=12, color=TEKS_SEKUNDER)),
        tickfont=dict(color=TEKS_SEKUNDER),
    )
    template = go.layout.Template()
    template.layout = go.Layout(
        font=dict(family=FONT, size=13, color=TEKS_UTAMA),
        paper_bgcolor=LATAR,
        plot_bgcolor=LATAR,
        colorway=KATEGORIKAL,
        margin=dict(l=8, r=8, t=56, b=8),
        hoverlabel=dict(bgcolor=PANEL, bordercolor=GARIS_PANEL, font=dict(family=FONT, size=12, color=TEKS_UTAMA)),
        xaxis=sumbu,
        yaxis=sumbu,
        legend=dict(
            font=dict(size=12, color=TEKS_SEKUNDER),
            bgcolor="rgba(0,0,0,0)",
            orientation="h",
            yanchor="bottom",
            y=1.0,
            xanchor="left",
            x=0,
        ),
        separators=",.",  # desimal koma, ribuan titik (format Indonesia)
    )
    pio.templates["peternakan"] = template
    pio.templates.default = "peternakan"


# ---------------------------------------------------------------------------
# CSS: variabel warna dari Python + aturan dari assets/style.css
# ---------------------------------------------------------------------------
VARIABEL_CSS = {
    "--warna-latar": LATAR,
    "--warna-panel": PANEL,
    "--warna-garis": GARIS_PANEL,
    "--warna-teks": TEKS_UTAMA,
    "--warna-teks-sekunder": TEKS_SEKUNDER,
    "--warna-teks-lemah": TEKS_LEMAH,
    "--warna-aksen": AKSEN,
    "--warna-aksen-lembut": AKSEN_LEMBUT,
    "--warna-info-lembut": INFO_LEMBUT,
    "--warna-info-teks": INFO_TEKS,
    "--warna-hijau-tua": HIJAU_TUA,
    "--warna-hijau-muda": HIJAU_MUDA,
    "--warna-sidebar": SIDEBAR,
}


@lru_cache(maxsize=1)
def css() -> str:
    """Blok <style> lengkap untuk disuntikkan sekali di app.py."""
    variabel = "".join(f"{k}: {v}; " for k, v in VARIABEL_CSS.items())
    aturan = (config.ASSETS_DIR / "style.css").read_text(encoding="utf-8")
    return f"<style>:root {{ {variabel}}}\n{aturan}</style>"
