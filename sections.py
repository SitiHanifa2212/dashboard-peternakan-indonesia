"""Isi halaman dashboard, satu fungsi per bagian.

Setiap fungsi menerima data dan `Filter`, lalu menampilkan judul, grafik,
interpretasi, sumber, dan tabel data untuk bagian tersebut.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from modules import components as ui
from modules import config
from modules import data_analysis as da
from modules import visualizations as viz
from modules.sidebar import Filter

RASIO_KOLOM = [2.6, 1]  # grafik : kotak interpretasi


def _grafik(fig, kunci: str) -> None:
    st.plotly_chart(fig, theme=None, config=viz.KONFIG_PLOTLY, key=kunci)


def _tabel(judul: str, df: pd.DataFrame, **kwargs) -> None:
    with st.expander(f"Lihat tabel data {judul}"):
        st.dataframe(df, **kwargs)


# ---------------------------------------------------------------------------
# Banner, catatan metodologi, dan KPI
# ---------------------------------------------------------------------------
def banner(prov: pd.DataFrame, f: Filter) -> None:
    tahun = da.daftar_tahun(prov)
    ui.banner(
        judul=f"Peta Peternakan Indonesia {tahun[0]}–{da.label_tahun(tahun[-1])}",
        subjudul=(
            "Di mana ternak dipelihara, di mana pangan hewani diproduksi, dan bagaimana perkembangannya di "
            "38 provinsi. Data resmi Badan Pusat Statistik yang telah diaudit: perubahan metode Sensus Pertanian "
            "2023 dan angka sementara 2025* ditandai, tidak disembunyikan."
        ),
        chip_filter={
            "Tahun": da.label_tahun(f.tahun),
            "Komoditas": f.komoditas,
            "Wilayah": "Semua wilayah" if da.semua_wilayah_dipilih(f.wilayah) else ", ".join(f.wilayah),
        },
    )


def catatan_filter(f: Filter) -> None:
    pesan = []
    if f.tahun in da.TAHUN_SEMENTARA:
        pesan.append(f"<b>{da.label_tahun(f.tahun)}</b> adalah angka sementara BPS dan dapat direvisi.")
    if da.terdampak(f.komoditas) and f.tahun >= config.TAHUN_MULAI_ST2023:
        pesan.append(
            f"Mulai 2023, angka <b>{f.komoditas.lower()}</b> berbasis Sensus Pertanian 2023, sehingga tidak dapat "
            "dibandingkan langsung dengan 2017–2022."
        )
    if f.wilayah_kosong:
        pesan.append("Tidak ada wilayah dipilih, jadi semua wilayah ditampilkan.")
    if pesan:
        ui.catatan(" ".join(pesan))


def kpi(prov: pd.DataFrame, nas: pd.DataFrame, f: Filter) -> None:
    k = da.hitung_kpi(prov, nas, f.komoditas, f.tahun, f.wilayah)
    st.write("")
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        ui.kartu_kpi(
            "hijau",
            config.EMOJI_KOMODITAS.get(f.komoditas, "📊"),
            f"Total {f.komoditas.lower()} · {da.label_tahun(f.tahun)}",
            da.fmt_ringkas(k.total),
            k.catatan_total,
            satuan=k.satuan,
        )
    with k2:
        if k.perubahan_bisa:
            ui.kartu_kpi(
                "biru",
                "📈",
                "Perubahan tahunan",
                da.fmt_persen(k.perubahan, 1, tanda=True),
                f"dibanding {da.label_tahun(f.tahun - 1)}",
            )
        else:
            ui.kartu_kpi("biru", "📈", "Perubahan tahunan", "–", k.teks_perubahan, netral=True)
    with k3:
        porsi = f"{da.fmt_persen(k.porsi_teratas)} dari nasional" if pd.notna(k.porsi_teratas) else ""
        ui.kartu_kpi("oranye", "🏆", "Provinsi teratas", k.provinsi_teratas, porsi, kecil=len(k.provinsi_teratas) > 18)
    with k4:
        if pd.notna(k.porsi_wilayah):
            ui.kartu_kpi("ungu", "🗺️", k.label_porsi, da.fmt_persen(k.porsi_wilayah), "dari total nasional")
        else:
            ui.kartu_kpi("ungu", "🗺️", k.label_porsi, "–", "Tidak dapat dihitung: ada provinsi NA", netral=True)


# ---------------------------------------------------------------------------
# Pertanyaan 1 - tren produksi
# ---------------------------------------------------------------------------
def tren(prov: pd.DataFrame, nas: pd.DataFrame, f: Filter) -> None:
    ui.kepala_bagian("PERTANYAAN 1", "Bagaimana perkembangan produksi pangan hewani nasional?", nomor=1)
    d = da.data_tren(prov, nas, f.tren_komoditas, f.wilayah, f.tren_rentang)
    judul, rinci = da.judul_tren(d)
    kiri, kanan = st.columns(RASIO_KOLOM)
    with kiri:
        ui.judul_grafik(judul)
        _grafik(viz.fig_tren(d, f.tren_mode, f.tahun), "fig_tren")
        ui.sumber("Sumber: BPS, diolah. Garis titik-titik = ruas menuju angka sementara 2025*.")
    with kanan:
        if not d.empty:
            awal, akhir = f.tren_rentang
            cakupan = "nasional" if da.semua_wilayah_dipilih(f.wilayah) else "wilayah terpilih (jumlah provinsi)"
            teks = f"<b>Pertumbuhan {awal}–{da.label_tahun(akhir)}</b> ({cakupan}): {rinci}."
            terendah = d.dropna(subset=["perubahan_tahunan"]).nsmallest(1, "perubahan_tahunan")
            if len(terendah):
                r = terendah.iloc[0]
                teks += (
                    f"<br><br>Perubahan tahunan terendah: <b>{da.label_komoditas(r['komoditas']).lower()} "
                    f"{da.label_tahun(int(r['tahun']))}</b> ({da.fmt_persen(r['perubahan_tahunan'], 1, tanda=True)})."
                )
            ui.insight(teks)
        ui.catatan(
            "Hanya empat komoditas yang datanya menyambung 2017–2025 tanpa perubahan metode yang ditampilkan di sini. "
            "Grafik ini memakai rentang tahunnya sendiri (panel kiri) dan tidak terpotong oleh filter tahun; "
            "garis putus-putus vertikal menandai tahun yang dipilih."
        )
    _tabel(
        "tren",
        d.assign(tahun=d["tahun"].map(da.label_tahun))[
            ["komoditas", "tahun", "nilai", "indeks", "perubahan_tahunan"]
        ].rename(columns={"nilai": "produksi (ton)", "perubahan_tahunan": "perubahan tahunan (%)"}),
        hide_index=True,
    )


# ---------------------------------------------------------------------------
# Pertanyaan 2 - peta sentra + 10 besar
# ---------------------------------------------------------------------------
def peta(prov: pd.DataFrame, nas: pd.DataFrame, jalur: dict, f: Filter) -> None:
    ui.kepala_bagian("PERTANYAAN 2", f"Provinsi mana yang menjadi sentra {f.komoditas.lower()}?", nomor=2)
    satuan = da.satuan_komoditas(prov, f.komoditas)
    d = da.data_peta(prov, nas, f.komoditas, f.tahun, f.wilayah)
    ui.judul_grafik(da.judul_peta(d, f.komoditas, f.tahun, f.wilayah))
    kiri, kanan = st.columns([1.75, 1])
    with kiri:
        _grafik(viz.fig_peta(d, jalur, f.komoditas, satuan), "fig_peta")
    with kanan:
        ui.subjudul_grafik("10 provinsi teratas")
        _grafik(viz.fig_peringkat(da.data_peringkat(d), f.komoditas, satuan), "fig_peringkat")
    ui.sumber("Sumber: BPS, diolah. Peta: GeoJSON 38 provinsi (CC BY 4.0), batas wilayah ilustratif.")

    ada = d[d["dipilih"]].dropna(subset=["nilai"]).sort_values("nilai", ascending=False)
    if len(ada):
        top3 = ada.head(3)
        ui.insight(
            f"Tiga provinsi teratas di filter ini, yaitu <b>{', '.join(top3['provinsi'])}</b>, menyumbang "
            f"<b>{da.fmt_persen(top3['porsi'].sum())}</b> dari total nasional. Warna peta memakai kelas kuantil, "
            "jadi setiap warna berisi jumlah provinsi yang kurang lebih sama. Dari 38 provinsi, "
            f"{int(d['nilai'].notna().sum())} memiliki angka untuk {da.label_tahun(f.tahun)}."
        )
    _tabel(
        "peta",
        d[["provinsi", "wilayah", "nilai", "porsi", "peringkat", "keterangan"]]
        .rename(columns={"nilai": f"nilai ({satuan})", "porsi": "porsi nasional (%)"})
        .sort_values("peringkat"),
        hide_index=True,
    )


# ---------------------------------------------------------------------------
# Pertanyaan 3 - heatmap andalan provinsi
# ---------------------------------------------------------------------------
def heatmap(prov: pd.DataFrame, nas: pd.DataFrame, f: Filter) -> None:
    ui.kepala_bagian("PERTANYAAN 3", "Komoditas apa yang menjadi andalan tiap provinsi?", nomor=3)
    m = da.data_heatmap(prov, nas, f.tahun, f.wilayah, f.heatmap_top, f.heatmap_per_pulau)
    ui.judul_grafik(da.judul_heatmap(m, f.tahun))
    _grafik(viz.fig_heatmap(m), "fig_heatmap")
    ui.sumber(
        "Sumber: BPS, diolah. Angka di sel = porsi provinsi terhadap total nasional (%). "
        "Sel abu-abu = tidak ada angka (– atau NA)."
    )
    ui.insight(
        "Setiap sel menunjukkan berapa persen total nasional suatu komoditas yang berasal dari provinsi tersebut. "
        "Provinsi diurutkan menurut jumlah porsinya di semua komoditas. Produksi telur dan daging ayam ras tidak "
        "ditampilkan karena BPS menghitungnya dari populasi ayam ras, sehingga porsinya pasti sama dengan kolom "
        "ayam petelur dan ayam pedaging."
    )
    _tabel("heatmap", m.round(2).rename(columns=da.label_komoditas))


# ---------------------------------------------------------------------------
# Pertanyaan 4 - populasi vs produksi
# ---------------------------------------------------------------------------
def scatter(prov: pd.DataFrame, nas: pd.DataFrame, f: Filter) -> None:
    ui.kepala_bagian("PERTANYAAN 4", "Apakah provinsi dengan ternak terbanyak juga produsen terbesar?", nomor=4)
    populasi, produksi = da.PASANGAN_SCATTER[f.scatter_pasangan]
    j, rasio = da.data_scatter(prov, nas, f.scatter_pasangan, f.tahun, f.wilayah)
    kiri, kanan = st.columns(RASIO_KOLOM)
    with kiri:
        ui.judul_grafik(da.judul_scatter(j, f.scatter_pasangan, f.tahun))
        _grafik(viz.fig_scatter(j, rasio, populasi, produksi), "fig_scatter")
        ui.sumber("Sumber: BPS, diolah. Kedua sumbu memakai skala logaritma.")
    with kanan:
        dipilih = j[j["dipilih"]]
        atas = ", ".join(dipilih[dipilih["posisi"] == "atas"].nlargest(4, "produksi")["provinsi"]) or "–"
        bawah = ", ".join(dipilih[dipilih["posisi"] == "bawah"].nlargest(4, "populasi")["provinsi"]) or "–"
        if populasi == "Sapi Potong":
            ui.insight(
                f"Garis putus-putus adalah rasio nasional: <b>{da.fmt_angka(rasio, 1)} kg daging per ekor sapi</b>."
                f"<br><br><b>Jauh di atas garis</b> (produksi daging besar dibanding jumlah sapinya): {atas}."
                f"<br><b>Jauh di bawah garis</b> (banyak sapi, sedikit daging tercatat): {bawah}.<br><br>"
                "Pola ini konsisten dengan sapi yang dipelihara di provinsi pemasok lalu dipotong di provinsi "
                "konsumen. Kemungkinan besar penyebabnya adalah produksi daging dicatat di lokasi pemotongan (RPH)."
            )
        else:
            ui.insight(
                f"Garis putus-putus adalah rata-rata nasional: <b>{da.fmt_angka(rasio)} kg susu per ekor sapi perah "
                f"per tahun</b>.<br><br><b>Di atas rata-rata</b>: {atas}.<br><b>Di bawah rata-rata</b>: {bawah}."
                "<br><br>Hanya provinsi yang memiliki angka sapi perah dan susu yang ditampilkan."
            )
        if da.terdampak(populasi) and f.tahun >= config.TAHUN_MULAI_ST2023:
            ui.catatan(
                "Populasi tahun ini berbasis Sensus Pertanian 2023. "
                "Perbandingan antarprovinsi dalam satu tahun tetap sah."
            )
    _tabel(
        "scatter",
        j[["provinsi", "wilayah", "populasi", "produksi", "kg_per_ekor", "porsi_pop", "porsi_prod", "posisi"]]
        .rename(
            columns={
                "populasi": "populasi (ekor)",
                "produksi": "produksi (ton)",
                "porsi_pop": "porsi populasi (%)",
                "porsi_prod": "porsi produksi (%)",
            }
        )
        .sort_values("produksi (ton)", ascending=False),
        hide_index=True,
    )


# ---------------------------------------------------------------------------
# Pertanyaan 5 - perubahan per provinsi dalam satu periode
# ---------------------------------------------------------------------------
def perubahan(prov: pd.DataFrame, nas: pd.DataFrame, f: Filter) -> None:
    ui.kepala_bagian(
        "PERTANYAAN 5", f"Provinsi mana yang {f.komoditas.lower()}-nya paling tumbuh atau menyusut?", nomor=5
    )
    d = da.data_perubahan(
        prov, nas, f.komoditas, f.segmen, f.wilayah, porsi_min=0 if f.tampilkan_provinsi_kecil else 1.0
    )
    kiri, kanan = st.columns(RASIO_KOLOM)
    with kiri:
        ui.judul_grafik(da.judul_perubahan(d, f.komoditas, f.segmen))
        _grafik(viz.fig_perubahan(d, f.segmen), "fig_ubah")
        ui.sumber("Sumber: BPS, diolah. Biru = naik, merah = turun.")
    with kanan:
        if not d.empty:
            naik, turun = int((d["perubahan"] > 0).sum()), int((d["perubahan"] < 0).sum())
            teks = (
                f"Dari {len(d)} provinsi yang ditampilkan, <b>{naik} naik</b> dan <b>{turun} turun</b> sepanjang "
                f"{f.segmen.replace(' → ', '–')}. Median perubahan: "
                f"<b>{da.fmt_persen(d['perubahan'].median(), 1, tanda=True)}</b>."
            )
            if (d["catatan"] != "").any():
                teks += (
                    "<br><br>Arahkan kursor ke batang untuk melihat catatan data. "
                    "Sebagian lonjakan bisa berupa artefak pencatatan."
                )
            ui.insight(teks)
        ui.catatan(
            "Perubahan hanya dihitung di dalam satu periode metode. Untuk 2017→2022, provinsi pemekaran Papua "
            "digabung ke provinsi induknya. Periode bawaan mengikuti filter tahun dan bisa diganti di panel kiri."
        )
    kolom = ["provinsi", "awal", "akhir", "perubahan", "porsi_awal", "catatan"]
    _tabel("perubahan", d[kolom] if not d.empty else d, hide_index=True)


# ---------------------------------------------------------------------------
# Ringkasan dan metodologi
# ---------------------------------------------------------------------------
GAYA_TEMUAN = [("hijau", "🥛"), ("oranye", "🐂"), ("biru", "🥚")]


def temuan(daftar_temuan: list[dict]) -> None:
    ui.kepala_bagian("RINGKASAN", "Tiga temuan utama")
    for kolom, t, (aksen, ikon) in zip(st.columns(3), daftar_temuan, GAYA_TEMUAN, strict=True):
        with kolom:
            ui.kartu_temuan(aksen, ikon, t["angka"], t["judul"], t["teks"])


def metodologi() -> None:
    ui.kepala_bagian("METODOLOGI", "Sumber data dan catatan")
    ui.html(f"<div class='catatan-kaki'>{config.CATATAN_KAKI}</div>")
    with st.expander("Rincian sumber dan pengolahan data"):
        st.markdown(
            "**Tabel sumber (BPS):**\n\n"
            + "\n".join(f"- [{v['judul']}]({v['url']})" for v in config.TABEL_SUMBER.values())
            + "\n\n**Pengolahan:**\n"
            "- 45 file Excel BPS (2017–2025) digabung menjadi satu tabel rapi per provinsi × komoditas × tahun.\n"
            "- Tanda `–`, `NA`, dan `...` disimpan sebagai data kosong, **tidak** diubah menjadi nol.\n"
            "- Satuan kg dikonversi ke ton. Angka nasional memakai baris INDONESIA BPS, kecuali total susu 2021 "
            "yang tidak konsisten (tepat dua kali jumlah provinsi) sehingga diganti jumlah provinsi.\n"
            "- 11 nilai nol yang mencurigakan dikosongkan, dan lonjakan antar-tahun ditandai tanpa diubah.\n"
            "- Laporan audit lengkap: `docs/data_audit.md`."
        )
