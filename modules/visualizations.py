"""Pembuat grafik Plotly. Setiap fungsi menerima data yang sudah disiapkan oleh
modules/data_analysis.py dan mengembalikan go.Figure.

Aturan tampilan (lihat docs/theme.md): garis 2px, penanda >= 8px, ujung bar membulat
4px, celah 2px antar-sel, grid samar, satu sumbu y, label langsung untuk <= 4 garis,
tooltip di setiap grafik.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from modules import theme
from modules.data_analysis import (
    fmt_angka,
    fmt_persen,
    fmt_ringkas,
    label_komoditas,
    label_tahun,
)

theme.daftarkan_template()

KONFIG_PLOTLY = {"displayModeBar": False, "responsive": True}


def _sumbu_tahun(fig: go.Figure, tahun: list[int]) -> None:
    fig.update_xaxes(
        tickmode="array", tickvals=tahun, ticktext=[label_tahun(t) for t in tahun], showgrid=False, title_text="Tahun"
    )


def _tick_log(vmin: float, vmax: float) -> tuple[list[float], list[str]]:
    """Tick pangkat 10 dengan label Indonesia (100, 1.000, 10 rb, 1 jt, ...)."""
    nama = {
        0: "1",
        1: "10",
        2: "100",
        3: "1.000",
        4: "10 rb",
        5: "100 rb",
        6: "1 jt",
        7: "10 jt",
        8: "100 jt",
        9: "1 M",
    }
    a, b = int(np.floor(np.log10(max(vmin, 1e-9)))), int(np.ceil(np.log10(vmax)))
    pangkat = list(range(a, b + 1))
    return [10.0**p for p in pangkat], [nama.get(p, f"1e{p}") for p in pangkat]


def _kosong(pesan: str, tinggi: int = 320) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(
        text=pesan,
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        showarrow=False,
        font=dict(color=theme.TEKS_SEKUNDER, size=14),
    )
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    fig.update_layout(height=tinggi, margin=dict(t=20, b=20))
    return fig


# ---------------------------------------------------------------------------
# 1. Grafik garis tren
# ---------------------------------------------------------------------------
def fig_tren(d: pd.DataFrame, mode: str, tahun_terpilih: int) -> go.Figure:
    if d.empty:
        return _kosong("Pilih minimal satu komoditas")
    kolom = "indeks" if mode == "indeks" else "nilai"
    fig = go.Figure()
    tahun = sorted(d["tahun"].unique())
    tahun_akhir_pasti = (
        max(t for t in tahun if not label_tahun(t).endswith("*"))
        if any(not label_tahun(t).endswith("*") for t in tahun)
        else tahun[-1]
    )

    urutan = [k for k in theme.WARNA_KOMODITAS_TREN if k in set(d["komoditas"])]
    urutan += [k for k in d["komoditas"].unique() if k not in urutan]
    for kom in urutan:
        g = d[d["komoditas"] == kom]
        warna = theme.WARNA_KOMODITAS_TREN.get(kom, theme.KATEGORIKAL[0])
        nama = label_komoditas(kom)
        teks_hover = [
            f"<b>{nama}</b> · {label_tahun(t)}<br>Produksi: {fmt_angka(v)} ton"
            + (f"<br>Indeks: {fmt_angka(i, 1)}" if mode == "indeks" else "")
            + (f"<br>Perubahan tahunan: {fmt_persen(c, 1, tanda=True)}" if pd.notna(c) else "")
            + ("<br><i>Angka sementara</i>" if label_tahun(t).endswith("*") else "")
            for t, v, i, c in zip(g["tahun"], g["nilai"], g["indeks"], g["perubahan_tahunan"], strict=False)
        ]
        pasti = g["tahun"] <= tahun_akhir_pasti
        fig.add_trace(
            go.Scatter(
                x=g.loc[pasti, "tahun"],
                y=g.loc[pasti, kolom],
                mode="lines+markers",
                name=nama,
                legendgroup=kom,
                line=dict(color=warna, width=2),
                marker=dict(size=8, color=warna, line=dict(color=theme.LATAR, width=2)),
                hovertext=[h for h, m in zip(teks_hover, pasti, strict=False) if m],
                hoverinfo="text",
            )
        )
        sementara = g["tahun"] >= tahun_akhir_pasti
        if sementara.sum() >= 2:
            fig.add_trace(
                go.Scatter(
                    x=g.loc[sementara, "tahun"],
                    y=g.loc[sementara, kolom],
                    mode="lines+markers",
                    name=f"{nama} (sementara)",
                    legendgroup=kom,
                    showlegend=False,
                    line=dict(color=warna, width=2, dash="dot"),
                    marker=dict(size=8, color=theme.LATAR, line=dict(color=warna, width=2)),
                    hovertext=[h for h, m in zip(teks_hover, sementara, strict=False) if m],
                    hoverinfo="text",
                )
            )
        akhir = g.iloc[-1]
        fig.add_annotation(
            x=akhir["tahun"],
            y=akhir[kolom],
            text=f"  {nama}",
            showarrow=False,
            xanchor="left",
            font=dict(size=12, color=theme.TEKS_UTAMA),
        )

    if tahun[0] <= tahun_terpilih <= tahun[-1]:
        fig.add_vline(x=tahun_terpilih, line=dict(color=theme.TEKS_LEMAH, width=1, dash="dash"))
        fig.add_annotation(
            x=tahun_terpilih,
            y=1.02,
            yref="paper",
            text=f"Tahun dipilih: {label_tahun(tahun_terpilih)}",
            showarrow=False,
            font=dict(size=11, color=theme.TEKS_SEKUNDER),
            yanchor="bottom",
        )
    if mode == "indeks":
        fig.add_hline(y=100, line=dict(color=theme.SUMBU, width=1))
        fig.update_yaxes(title_text=f"Indeks ({tahun[0]} = 100)")
    else:
        fig.update_yaxes(title_text="Produksi (ton)", rangemode="tozero", tickformat=",.0f")
    _sumbu_tahun(fig, tahun)
    fig.update_xaxes(range=[tahun[0] - 0.3, tahun[-1] + 1.6])
    fig.update_layout(height=430, hovermode="closest", margin=dict(t=40, r=10), showlegend=True)
    return fig


# ---------------------------------------------------------------------------
# 2a. Peta choropleth
# Digambar sebagai bidang (Scatter fill="toself") di sumbu bujur-lintang, bukan go.Choropleth,
# agar peta tidak bergantung pada unduhan peta dasar dari cdn.plot.ly.
# ---------------------------------------------------------------------------
def fig_peta(d: pd.DataFrame, jalur: dict, komoditas: str, satuan: str) -> go.Figure:
    berwarna = d[d["dipilih"] & d["kelas"].notna()]
    k = int(berwarna["kelas"].max()) + 1 if len(berwarna) else 0
    warna_kelas = theme.SEKUENSIAL[-k:] if k else []

    def hover(r) -> str:
        if pd.notna(r["nilai"]) and r["dipilih"]:
            return (
                f"<b>{r['provinsi']}</b><br>{komoditas}: {fmt_angka(r['nilai'])} {satuan}"
                f"<br>Porsi nasional: {fmt_persen(r['porsi'], 2)}<br>Peringkat: {int(r['peringkat'])}"
                + (f"<br><i>{r['keterangan']}</i>" if r["keterangan"] else "")
            )
        if pd.notna(r["nilai"]):
            return f"<b>{r['provinsi']}</b><br>Di luar filter wilayah ({fmt_angka(r['nilai'])} {satuan})"
        return f"<b>{r['provinsi']}</b><br>{r['keterangan'] or 'Tidak ada data'}"

    fig = go.Figure()
    for _, r in d.iterrows():
        if r["provinsi"] not in jalur:
            continue
        xs, ys = jalur[r["provinsi"]]
        warna = warna_kelas[int(r["kelas"])] if (r["dipilih"] and pd.notna(r["kelas"])) else theme.ABU_TIDAK_ADA
        fig.add_trace(
            go.Scatter(
                x=xs,
                y=ys,
                mode="lines",
                fill="toself",
                fillcolor=warna,
                line=dict(color=theme.LATAR, width=0.7),
                name=hover(r),
                hoveron="fills",
                hoverinfo="name",
                showlegend=False,
            )
        )
    if k:
        batas = berwarna.drop_duplicates("kelas").set_index("kelas")["batas_kelas"].sort_index()
        # Jejak tak terlihat untuk menampilkan legenda warna bertingkat (colorbar)
        fig.add_trace(
            go.Scatter(
                x=[None] * k,
                y=[None] * k,
                mode="markers",
                showlegend=False,
                hoverinfo="skip",
                marker=dict(
                    color=list(range(k)),
                    cmin=-0.5,
                    cmax=k - 0.5,
                    colorscale=theme.skala_diskret(k),
                    colorbar=dict(
                        title=dict(
                            text=f"{satuan} (kelas kuantil)", side="top", font=dict(size=11, color=theme.TEKS_SEKUNDER)
                        ),
                        tickvals=list(range(k)),
                        ticktext=list(batas.values),
                        tickfont=dict(size=11),
                        thickness=10,
                        len=0.9,
                        outlinewidth=0,
                        orientation="h",
                        x=0.5,
                        xanchor="center",
                        y=-0.02,
                        yanchor="top",
                    ),
                ),
            )
        )
    fig.update_xaxes(visible=False, range=[94.0, 142.6], constrain="domain")
    fig.update_yaxes(visible=False, range=[-11.5, 6.5], scaleanchor="x", scaleratio=1, constrain="domain")
    fig.update_layout(height=470, margin=dict(l=0, r=0, t=28, b=70), hovermode="closest", dragmode=False)
    fig.add_annotation(
        text="Abu-abu: tidak ada data, tidak ditampilkan BPS (NA), atau di luar filter wilayah",
        x=0,
        y=1.0,
        xref="paper",
        yref="paper",
        showarrow=False,
        xanchor="left",
        yanchor="bottom",
        font=dict(size=11, color=theme.TEKS_SEKUNDER),
    )
    return fig


# ---------------------------------------------------------------------------
# 2b. Bar peringkat 10 besar
# ---------------------------------------------------------------------------
def fig_peringkat(d_top: pd.DataFrame, komoditas: str, satuan: str) -> go.Figure:
    if d_top.empty:
        return _kosong("Tidak ada provinsi dengan data pada filter ini", 420)
    fig = go.Figure(
        go.Bar(
            x=d_top["nilai"],
            y=d_top["provinsi"],
            orientation="h",
            marker=dict(color=theme.AKSEN, cornerradius=4),
            text=[f"{fmt_ringkas(v)} · {fmt_persen(p)}" for v, p in zip(d_top["nilai"], d_top["porsi"], strict=False)],
            textposition="outside",
            cliponaxis=False,
            textfont=dict(size=11, color=theme.TEKS_SEKUNDER),
            hovertext=[
                f"<b>{p}</b><br>{fmt_angka(v)} {satuan}<br>Porsi nasional: {fmt_persen(s, 2)}"
                for p, v, s in zip(d_top["provinsi"], d_top["nilai"], d_top["porsi"], strict=False)
            ],
            hoverinfo="text",
        )
    )
    fig.update_xaxes(
        title_text=f"{komoditas} ({satuan})",
        showgrid=False,
        showticklabels=False,
        range=[0, d_top["nilai"].max() * 1.75],
    )
    fig.update_yaxes(title_text=None, showgrid=False)
    fig.update_layout(height=420, margin=dict(l=4, r=4, t=10, b=4), bargap=0.25)
    return fig


# ---------------------------------------------------------------------------
# 3. Heatmap porsi provinsi x komoditas
# ---------------------------------------------------------------------------
def fig_heatmap(m: pd.DataFrame) -> go.Figure:
    if m.empty:
        return _kosong("Tidak ada provinsi pada filter ini")
    z = m.values.astype(float)
    kolom = [label_komoditas(k) for k in m.columns]
    hover = [
        [
            f"<b>{p}</b><br>{k}: {fmt_persen(v, 2)} dari total nasional"
            if not np.isnan(v)
            else f"<b>{p}</b><br>{k}: tidak ada angka (– / NA)"
            for k, v in zip(m.columns, baris, strict=False)
        ]
        for p, baris in zip(m.index, z, strict=False)
    ]
    teks = [["" if np.isnan(v) else (fmt_angka(v, 1) if v >= 0.05 else "<0,1") for v in baris] for baris in z]
    batas_atas = float(np.nanmax(z)) if np.isfinite(np.nanmax(z)) else 1
    warna_teks = [
        [("#FFFFFF" if (not np.isnan(v) and v > batas_atas * 0.55) else theme.TEKS_UTAMA) for v in baris] for baris in z
    ]

    fig = go.Figure()
    kosong = np.where(np.isnan(z), 1.0, np.nan)
    fig.add_trace(
        go.Heatmap(
            z=kosong,
            x=kolom,
            y=list(m.index),
            colorscale=[[0, theme.ABU_TIDAK_ADA], [1, theme.ABU_TIDAK_ADA]],
            showscale=False,
            hoverinfo="text",
            hovertext=hover,
            xgap=2,
            ygap=2,
        )
    )
    fig.add_trace(
        go.Heatmap(
            z=z,
            x=kolom,
            y=list(m.index),
            colorscale=theme.skala_sekuensial(),
            zmin=0,
            zmax=batas_atas,
            xgap=2,
            ygap=2,
            hoverinfo="text",
            hovertext=hover,
            colorbar=dict(
                title=dict(text="% dari<br>nasional", font=dict(size=11, color=theme.TEKS_SEKUNDER)),
                thickness=12,
                len=0.6,
                outlinewidth=0,
                ticksuffix="%",
            ),
        )
    )
    # Teks di dalam sel (warna teks mengikuti gelap/terangnya sel)
    for i, p in enumerate(m.index):
        for jx, k in enumerate(kolom):
            if teks[i][jx]:
                fig.add_annotation(
                    x=k, y=p, text=teks[i][jx], showarrow=False, font=dict(size=10, color=warna_teks[i][jx])
                )
    fig.update_yaxes(autorange="reversed", showgrid=False, title_text=None, tickfont=dict(size=12))
    fig.update_xaxes(side="top", showgrid=False, title_text=None, tickangle=-35, tickfont=dict(size=11))
    fig.update_layout(height=max(320, 30 * len(m) + 130), margin=dict(l=4, r=4, t=90, b=4))
    return fig


# ---------------------------------------------------------------------------
# 4. Scatter populasi vs produksi
# ---------------------------------------------------------------------------
def fig_scatter(j: pd.DataFrame, rasio_nas: float, pop: str, prod: str) -> go.Figure:
    if j.empty:
        return _kosong("Tidak ada provinsi dengan data lengkap pada tahun ini", 460)
    fig = go.Figure()
    xs = np.geomspace(j["populasi"].min() * 0.6, j["populasi"].max() * 1.6, 50)
    fig.add_trace(
        go.Scatter(
            x=xs,
            y=xs * rasio_nas / 1000,
            mode="lines",
            name=f"Rasio nasional ({fmt_angka(rasio_nas, 1)} kg/ekor)",
            line=dict(color=theme.TEKS_LEMAH, width=1.5, dash="dash"),
            hoverinfo="skip",
        )
    )
    keterangan = {
        "atas": ("Jauh di atas rasio nasional", theme.SCATTER_ATAS),
        "sekitar": ("Mendekati rasio nasional", theme.SCATTER_NETRAL),
        "bawah": ("Jauh di bawah rasio nasional", theme.SCATTER_BAWAH),
    }
    for kunci, (nama, warna) in keterangan.items():
        g = j[(j["posisi"] == kunci)]
        if g.empty:
            continue
        opas = np.where(g["dipilih"], 1.0, 0.25)
        fig.add_trace(
            go.Scatter(
                x=g["populasi"],
                y=g["produksi"],
                mode="markers+text",
                name=nama,
                marker=dict(size=11, color=warna, opacity=opas, line=dict(color=theme.LATAR, width=2)),
                text=np.where(g["label"], g["provinsi"], ""),
                textposition="top center",
                textfont=dict(size=11, color=theme.TEKS_UTAMA),
                hovertext=[
                    f"<b>{r.provinsi}</b><br>{pop}: {fmt_angka(r.populasi)} ekor ({fmt_persen(r.porsi_pop)})"
                    f"<br>{prod}: {fmt_angka(r.produksi)} ton ({fmt_persen(r.porsi_prod)})"
                    f"<br>{fmt_angka(r.kg_per_ekor, 1)} kg per ekor"
                    for r in g.itertuples()
                ],
                hoverinfo="text",
            )
        )
    fx, lx = _tick_log(j["populasi"].min() * 0.6, j["populasi"].max() * 1.6)
    fy, ly = _tick_log(j["produksi"].min() * 0.6, j["produksi"].max() * 1.6)
    fig.update_xaxes(type="log", title_text=f"Populasi {pop.lower()} (ekor, skala log)", tickvals=fx, ticktext=lx)
    fig.update_yaxes(type="log", title_text=f"Produksi {prod.lower()} (ton, skala log)", tickvals=fy, ticktext=ly)
    fig.update_layout(height=480, margin=dict(t=40))
    return fig


# ---------------------------------------------------------------------------
# 5. Bar divergen perubahan
# ---------------------------------------------------------------------------
def fig_perubahan(p: pd.DataFrame, label_segmen: str) -> go.Figure:
    if p.empty:
        return _kosong("Tidak ada provinsi yang memenuhi syarat pada filter ini")
    warna = np.where(p["perubahan"] >= 0, theme.NAIK, theme.TURUN)
    fig = go.Figure(
        go.Bar(
            x=p["perubahan"],
            y=p["provinsi"],
            orientation="h",
            marker=dict(color=warna, cornerradius=4),
            text=[fmt_persen(v, 1, tanda=True) for v in p["perubahan"]],
            textposition="outside",
            cliponaxis=False,
            textfont=dict(size=11, color=theme.TEKS_SEKUNDER),
            hovertext=[
                f"<b>{r.provinsi}</b><br>{label_segmen}: {fmt_persen(r.perubahan, 1, tanda=True)}"
                f"<br>Awal: {fmt_angka(r.awal)}<br>Akhir: {fmt_angka(r.akhir)}"
                + (f"<br><i>Catatan data: {r.catatan}</i>" if r.catatan else "")
                for r in p.itertuples()
            ],
            hoverinfo="text",
        )
    )
    lebar = max(abs(p["perubahan"].min()), abs(p["perubahan"].max())) * 1.3
    fig.add_vline(x=0, line=dict(color=theme.TEKS_SEKUNDER, width=1))
    fig.update_xaxes(title_text=f"Perubahan {label_segmen} (%)", ticksuffix="%", range=[-lebar, lebar], zeroline=False)
    fig.update_yaxes(title_text=None, showgrid=False, tickfont=dict(size=12))
    fig.update_layout(height=max(320, 26 * len(p) + 90), margin=dict(t=10, l=4, r=4), bargap=0.3)
    return fig
