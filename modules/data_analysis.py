"""Perhitungan untuk dashboard: KPI, data tiap grafik, judul dan interpretasi otomatis.

Aturan yang dijaga di seluruh modul:
- Angka nasional diambil dari tabel nasional (bukan menjumlahkan provinsi) bila semua
  wilayah dipilih, supaya unit NA 2023 tetap terhitung.
- Perubahan antar-tahun hanya dihitung bila kedua tahun berada di segmen yang sama.
- Tahun 2025 selalu diberi label "2025*" (angka sementara).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from modules import config

TAHUN_SEMENTARA = {2025}
SEMUA_WILAYAH = sorted(
    set(config.WILAYAH_PROVINSI.values()), key=list(dict.fromkeys(config.WILAYAH_PROVINSI.values())).index
)

KOMODITAS_TREN = ["Telur Ayam Ras Petelur", "Daging Ayam Ras Pedaging", "Daging Sapi", "Susu Sapi Perah"]

# Kolom heatmap: populasi + produksi yang diukur terpisah (produksi ayam ras dikeluarkan
# karena dihitung dari populasi; telur ayam buras/itik dikeluarkan agar tidak padat)
KOMODITAS_HEATMAP = [
    "Sapi Potong",
    "Sapi Perah",
    "Kerbau",
    "Kambing",
    "Domba",
    "Babi",
    "Kuda",
    "Ayam Buras",
    "Ayam Ras Petelur",
    "Ayam Ras Pedaging",
    "Itik dan Itik Manila",
    "Daging Sapi",
    "Susu Sapi Perah",
]
LABEL_PENDEK = {
    "Itik dan Itik Manila": "Itik",
    "Ayam Ras Petelur": "Ayam Petelur",
    "Ayam Ras Pedaging": "Ayam Pedaging",
    "Susu Sapi Perah": "Susu",
    "Telur Ayam Ras Petelur": "Telur Ayam Ras",
    "Daging Ayam Ras Pedaging": "Daging Ayam Ras",
}

PASANGAN_SCATTER = {
    "Sapi potong vs daging sapi": ("Sapi Potong", "Daging Sapi"),
    "Sapi perah vs susu": ("Sapi Perah", "Susu Sapi Perah"),
}

SEGMEN_PERUBAHAN = {
    "2017 → 2022": (2017, 2022),
    "2024 → 2025*": (2024, 2025),
    "2017 → 2025*": (2017, 2025),  # hanya untuk komoditas kontinu
}


# ---------------------------------------------------------------------------
# Format angka gaya Indonesia
# ---------------------------------------------------------------------------
def label_tahun(tahun: int) -> str:
    return f"{tahun}*" if tahun in TAHUN_SEMENTARA else str(tahun)


def fmt_angka(v: float, desimal: int = 0) -> str:
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "–"
    teks = f"{v:,.{desimal}f}"
    return teks.replace(",", "#").replace(".", ",").replace("#", ".").replace("-", "−")


def fmt_ringkas(v: float) -> str:
    """17.602.538 -> '17,6 juta'; 820.875 -> '820,9 ribu'; 3.205.416.538 -> '3,21 miliar'."""
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "–"
    a = abs(v)
    if a >= 1e9:
        return f"{fmt_angka(v / 1e9, 2)} miliar"
    if a >= 1e6:
        return f"{fmt_angka(v / 1e6, 2 if a < 1e7 else 1)} juta"
    if a >= 1e4:
        return f"{fmt_angka(v / 1e3, 1)} ribu"
    return fmt_angka(v, 0 if (a >= 100 or float(v).is_integer()) else 1)


def fmt_persen(v: float, desimal: int = 1, tanda: bool = False) -> str:
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "–"
    teks = fmt_angka(v, desimal)
    if tanda and v > 0:
        teks = "+" + teks
    return teks + "%"


def satuan_komoditas(df_prov: pd.DataFrame, komoditas: str) -> str:
    return str(df_prov.loc[df_prov["komoditas"] == komoditas, "satuan"].iloc[0])


def label_komoditas(k: str) -> str:
    return LABEL_PENDEK.get(k, k)


# ---------------------------------------------------------------------------
# Daftar pilihan filter
# ---------------------------------------------------------------------------
def daftar_tahun(df_prov: pd.DataFrame) -> list[int]:
    return sorted(df_prov["tahun"].unique().tolist())


def kelompok_komoditas(df_prov: pd.DataFrame) -> dict[str, list[str]]:
    urutan = {
        "Ternak": ["Sapi Potong", "Sapi Perah", "Kerbau", "Kambing", "Domba", "Babi", "Kuda"],
        "Unggas": ["Ayam Ras Pedaging", "Ayam Ras Petelur", "Ayam Buras", "Itik dan Itik Manila"],
        "Produksi": [
            "Daging Sapi",
            "Daging Ayam Ras Pedaging",
            "Telur Ayam Ras Petelur",
            "Susu Sapi Perah",
            "Telur Ayam Buras",
            "Telur Itik",
        ],
    }
    ada = set(df_prov["komoditas"])
    return {k: [x for x in v if x in ada] for k, v in urutan.items()}


def segmen(df_prov: pd.DataFrame, komoditas: str, tahun: int) -> str:
    s = df_prov.loc[(df_prov["komoditas"] == komoditas) & (df_prov["tahun"] == tahun), "segmen_seri"]
    return str(s.iloc[0]) if len(s) else ""


def terdampak(komoditas: str) -> bool:
    return komoditas in config.KOMODITAS_TERDAMPAK_ST2023


def filter_wilayah(df: pd.DataFrame, wilayah: list[str]) -> pd.DataFrame:
    if not wilayah or set(wilayah) == set(SEMUA_WILAYAH):
        return df
    return df[df["wilayah"].isin(wilayah)]


def semua_wilayah_dipilih(wilayah: list[str]) -> bool:
    return not wilayah or set(wilayah) == set(SEMUA_WILAYAH)


# ---------------------------------------------------------------------------
# KPI
# ---------------------------------------------------------------------------
@dataclass
class KPI:
    total: float
    satuan: str
    catatan_total: str
    perubahan: float | None
    teks_perubahan: str  # "+3,1% dari 2024" atau pesan netral
    perubahan_bisa: bool
    provinsi_teratas: str
    porsi_teratas: float
    label_porsi: str
    porsi_wilayah: float


def _nilai_wilayah(df_prov, df_nas, komoditas, tahun, wilayah) -> tuple[float, int]:
    """Total untuk wilayah terpilih dan jumlah sel NA di dalamnya."""
    if semua_wilayah_dipilih(wilayah):
        n = df_nas[(df_nas["komoditas"] == komoditas) & (df_nas["tahun"] == tahun)]
        return (float(n["nilai"].iloc[0]) if len(n) else np.nan), 0
    d = filter_wilayah(df_prov[(df_prov["komoditas"] == komoditas) & (df_prov["tahun"] == tahun)], wilayah)
    return float(d["nilai"].sum(min_count=1)), int((d["status_nilai"] == "na_kerahasiaan").sum())


def nilai_nasional(df_nas, komoditas, tahun) -> float:
    n = df_nas[(df_nas["komoditas"] == komoditas) & (df_nas["tahun"] == tahun)]
    return float(n["nilai"].iloc[0]) if len(n) else np.nan


def hitung_kpi(df_prov, df_nas, komoditas, tahun, wilayah) -> KPI:
    satuan = satuan_komoditas(df_prov, komoditas)
    total, na = _nilai_wilayah(df_prov, df_nas, komoditas, tahun, wilayah)
    catatan = "Indonesia" if semua_wilayah_dipilih(wilayah) else "Wilayah terpilih"
    if na:
        catatan += f" · {na} provinsi NA tidak terhitung"

    # Perubahan dari tahun sebelumnya, hanya dalam segmen yang sama
    tahun_lalu = tahun - 1
    if tahun_lalu not in daftar_tahun(df_prov):
        perubahan, teks, bisa = None, "Tahun pertama data, tidak ada pembanding", False
    elif segmen(df_prov, komoditas, tahun) != segmen(df_prov, komoditas, tahun_lalu):
        perubahan, teks, bisa = (
            None,
            f"Tidak dapat dibandingkan dengan {tahun_lalu}: metode pendataan berubah (ST2023)",
            False,
        )
    else:
        lalu, na_lalu = _nilai_wilayah(df_prov, df_nas, komoditas, tahun_lalu, wilayah)
        if na or na_lalu or not lalu:
            perubahan, teks, bisa = None, "Tidak dapat dibandingkan: ada provinsi NA", False
        else:
            perubahan = 100 * (total / lalu - 1)
            teks, bisa = f"{fmt_persen(perubahan, 1, tanda=True)} dari {label_tahun(tahun_lalu)}", True

    nasional = nilai_nasional(df_nas, komoditas, tahun)
    d = filter_wilayah(df_prov[(df_prov["komoditas"] == komoditas) & (df_prov["tahun"] == tahun)], wilayah)
    ada_na = bool((d["status_nilai"] == "na_kerahasiaan").any())
    d = d.dropna(subset=["nilai"])
    if ada_na:
        prov_top, porsi_top = "Tidak dapat ditentukan (ada provinsi NA)", np.nan
    elif len(d):
        top = d.loc[d["nilai"].idxmax()]
        prov_top, porsi_top = top["provinsi"], 100 * top["nilai"] / nasional
    else:
        prov_top, porsi_top = "–", np.nan

    if semua_wilayah_dipilih(wilayah):
        jawa = df_prov[
            (df_prov["komoditas"] == komoditas) & (df_prov["tahun"] == tahun) & (df_prov["wilayah"] == "Jawa")
        ]
        porsi_w, label_w = 100 * jawa["nilai"].sum() / nasional, "Porsi Pulau Jawa"
        if (jawa["status_nilai"] == "na_kerahasiaan").any():
            porsi_w = np.nan
    else:
        porsi_w, label_w = 100 * d["nilai"].sum() / nasional, "Porsi wilayah terpilih"
        if ada_na:
            porsi_w = np.nan

    return KPI(total, satuan, catatan, perubahan, teks, bisa, prov_top, porsi_top, label_w, porsi_w)


# ---------------------------------------------------------------------------
# Grafik 1 - tren
# ---------------------------------------------------------------------------
def data_tren(df_prov, df_nas, komoditas: list[str], wilayah, rentang: tuple[int, int] | None = None) -> pd.DataFrame:
    """Deret produksi per tahun. `rentang` (awal, akhir) membatasi tahun; indeks memakai tahun awal = 100."""
    if rentang:
        df_prov = df_prov[df_prov["tahun"].between(*rentang)]
        df_nas = df_nas[df_nas["tahun"].between(*rentang)]
    if semua_wilayah_dipilih(wilayah):
        d = df_nas[df_nas["komoditas"].isin(komoditas)][["komoditas", "tahun", "nilai", "satuan"]].copy()
    else:
        d = (
            filter_wilayah(df_prov[df_prov["komoditas"].isin(komoditas)], wilayah)
            .groupby(["komoditas", "tahun", "satuan"], as_index=False)["nilai"]
            .sum(min_count=1)
        )
    d = d.sort_values(["komoditas", "tahun"])
    awal = d.groupby("komoditas")["nilai"].transform("first")
    d["indeks"] = 100 * d["nilai"] / awal
    lalu = d.groupby("komoditas")["nilai"].shift(1)
    d["perubahan_tahunan"] = 100 * (d["nilai"] / lalu - 1)
    d["label_tahun"] = d["tahun"].map(label_tahun)
    return d


def judul_tren(d: pd.DataFrame) -> tuple[str, str]:
    if d.empty:
        return "Pilih minimal satu komoditas", ""
    th0, th1 = int(d["tahun"].min()), int(d["tahun"].max())
    tumbuh = (
        d.groupby("komoditas")
        .apply(lambda g: 100 * (g["nilai"].iloc[-1] / g["nilai"].iloc[0] - 1), include_groups=False)
        .sort_values(ascending=False)
    )
    naik = [(k, v) for k, v in tumbuh.items() if v >= 0]
    turun = [(k, v) for k, v in tumbuh.items() if v < 0]
    bagian = []
    if naik:
        bagian.append(" dan ".join(f"{label_komoditas(k).lower()} naik {fmt_persen(v, 0)}" for k, v in naik[:2]))
    if turun:
        bagian.append(
            ", sementara "
            + " dan ".join(f"{label_komoditas(k).lower()} turun {fmt_persen(abs(v), 0)}" for k, v in turun[:2])
        )
    judul = ("Produksi " + "".join(bagian) + f" ({th0}–{label_tahun(th1)})").replace(
        "Produksi , sementara ", "Produksi "
    )
    rinci = "; ".join(f"{label_komoditas(k)} {fmt_persen(v, 1, tanda=True)}" for k, v in tumbuh.items())
    return judul[0].upper() + judul[1:], rinci


# ---------------------------------------------------------------------------
# Grafik 2 - peta & peringkat
# ---------------------------------------------------------------------------
def data_peta(df_prov, df_nas, komoditas, tahun, wilayah, jumlah_kelas: int = 5) -> pd.DataFrame:
    d = df_prov[(df_prov["komoditas"] == komoditas) & (df_prov["tahun"] == tahun)].copy()
    nasional = nilai_nasional(df_nas, komoditas, tahun)
    d["porsi"] = 100 * d["nilai"] / nasional
    d["peringkat"] = d["nilai"].rank(ascending=False, method="min")
    d["dipilih"] = True if semua_wilayah_dipilih(wilayah) else d["wilayah"].isin(wilayah)
    ada = d["nilai"].notna() & (d["nilai"] > 0)
    d["kelas"] = np.nan
    if ada.sum() >= 2:
        k = int(min(jumlah_kelas, d.loc[ada, "nilai"].nunique()))
        d.loc[ada, "kelas"] = pd.qcut(d.loc[ada, "nilai"].rank(method="first"), q=k, labels=False)
    d["batas_kelas"] = ""
    if d["kelas"].notna().any():
        batas = d[ada].groupby("kelas")["nilai"].agg(["min", "max"])
        d.loc[ada, "batas_kelas"] = d.loc[ada, "kelas"].map(
            lambda c: f"{fmt_ringkas(batas.loc[c, 'min'])} – {fmt_ringkas(batas.loc[c, 'max'])}"
        )
    keterangan_status = {
        "tersedia": "",
        "tanda_strip": "Tidak ada data (–)",
        "na_kerahasiaan": "Tidak ditampilkan BPS (NA)",
        "tidak_tersedia": "Data tidak tersedia (...)",
        "nol_dicurigai": "Nol dicurigai, tidak dipakai",
    }
    d["keterangan"] = d["status_nilai"].map(keterangan_status).fillna("")
    d.loc[(d["status_nilai"] == "tersedia") & (d["nilai"] == 0), "keterangan"] = "Nol"
    return d


def judul_peta(d: pd.DataFrame, komoditas: str, tahun: int, wilayah) -> str:
    ok = d.dropna(subset=["nilai"]).sort_values("nilai", ascending=False)
    if ok.empty:
        return f"{komoditas}: tidak ada data per provinsi untuk {label_tahun(tahun)}"
    n_na = int((d["status_nilai"] == "na_kerahasiaan").sum())
    if n_na:
        return (
            f"{komoditas} {label_tahun(tahun)}: {n_na} provinsi tidak ditampilkan BPS (NA), "
            "sehingga porsi antarprovinsi tidak lengkap"
        )
    top = ok.iloc[0]
    jawa = ok.loc[ok["wilayah"] == "Jawa", "porsi"].sum()
    if semua_wilayah_dipilih(wilayah) and jawa >= 50:
        return (
            f"Jawa menampung {fmt_persen(jawa)} {komoditas.lower()} nasional; "
            f"{top['provinsi']} sendiri {fmt_persen(top['porsi'])} ({label_tahun(tahun)})"
        )
    top3 = ok.head(3)
    return (
        f"Tiga provinsi teratas ({', '.join(top3['provinsi'])}) menyumbang "
        f"{fmt_persen(top3['porsi'].sum())} {komoditas.lower()} nasional ({label_tahun(tahun)})"
    )


def data_peringkat(d_peta: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    return d_peta[d_peta["dipilih"]].dropna(subset=["nilai"]).nlargest(n, "nilai").iloc[::-1]


# ---------------------------------------------------------------------------
# Grafik 3 - heatmap porsi
# ---------------------------------------------------------------------------
def data_heatmap(df_prov, df_nas, tahun, wilayah, top_n: int | None = 15, urut_pulau: bool = False) -> pd.DataFrame:
    d = df_prov[(df_prov["tahun"] == tahun) & (df_prov["komoditas"].isin(KOMODITAS_HEATMAP))].copy()
    nas = df_nas[df_nas["tahun"] == tahun].set_index("komoditas")["nilai"]
    d["porsi"] = 100 * d["nilai"] / d["komoditas"].map(nas)
    d = filter_wilayah(d, wilayah)
    m = d.pivot_table(index="provinsi", columns="komoditas", values="porsi", aggfunc="first", dropna=False)
    m = m.reindex(columns=[k for k in KOMODITAS_HEATMAP if k in m.columns])
    bobot = m.sum(axis=1, skipna=True)
    m = m.loc[bobot.sort_values(ascending=False).index]
    if top_n:
        m = m.head(top_n)
    if urut_pulau:
        urutan_w = {w: i for i, w in enumerate(SEMUA_WILAYAH)}
        m = m.loc[sorted(m.index, key=lambda p: (urutan_w[config.WILAYAH_PROVINSI[p]], -bobot[p]))]
    return m


def judul_heatmap(m: pd.DataFrame, tahun: int) -> str:
    if m.empty:
        return "Tidak ada provinsi pada filter ini"
    s = m.stack().sort_values(ascending=False)
    contoh, dipakai = [], set()
    for (prov, kom), v in s.items():
        if prov in dipakai or kom in {c[1] for c in contoh}:
            continue
        contoh.append((prov, kom, v))
        dipakai.add(prov)
        if len(contoh) == 3:
            break
    isi = ", ".join(f"{p} {fmt_persen(v)} {label_komoditas(k).lower()}" for p, k, v in contoh)
    return f"Setiap provinsi punya andalan: {isi} ({label_tahun(tahun)})"


# ---------------------------------------------------------------------------
# Grafik 4 - scatter populasi vs produksi
# ---------------------------------------------------------------------------
def data_scatter(df_prov, df_nas, pasangan: str, tahun, wilayah, ambang: float = 1.5) -> tuple[pd.DataFrame, float]:
    pop, prod = PASANGAN_SCATTER[pasangan]
    d = df_prov[df_prov["tahun"] == tahun]
    x = d[d["komoditas"] == pop].set_index("provinsi")["nilai"]
    y = d[d["komoditas"] == prod].set_index("provinsi")["nilai"]
    j = pd.concat([x, y], axis=1, keys=["populasi", "produksi"]).dropna()
    j = j[(j["populasi"] > 0) & (j["produksi"] > 0)].reset_index()
    j["wilayah"] = j["provinsi"].map(config.WILAYAH_PROVINSI)
    tot_pop, tot_prod = nilai_nasional(df_nas, pop, tahun), nilai_nasional(df_nas, prod, tahun)
    rasio_nas = tot_prod * 1000 / tot_pop  # kg per ekor
    j["kg_per_ekor"] = j["produksi"] * 1000 / j["populasi"]
    j["porsi_pop"] = 100 * j["populasi"] / tot_pop
    j["porsi_prod"] = 100 * j["produksi"] / tot_prod
    rel = j["kg_per_ekor"] / rasio_nas
    j["posisi"] = np.select([rel >= ambang, rel <= 1 / ambang], ["atas", "bawah"], default="sekitar")
    j["dipilih"] = True if semua_wilayah_dipilih(wilayah) else j["wilayah"].isin(wilayah)
    # Label langsung hanya untuk 3 provinsi paling menyimpang di tiap sisi (agar tidak bertumpuk)
    j["simpangan"] = np.abs(np.log(rel))
    besar = (j["porsi_pop"] >= 1) | (j["porsi_prod"] >= 1)
    j["label"] = False
    for sisi in ("atas", "bawah"):
        kandidat = j[besar & j["dipilih"] & (j["posisi"] == sisi)]
        j.loc[kandidat.nlargest(3, "simpangan").index, "label"] = True
    return j, rasio_nas


def judul_scatter(j: pd.DataFrame, pasangan: str, tahun: int) -> str:
    pop, prod = PASANGAN_SCATTER[pasangan]
    ok = j[j["dipilih"]]
    if ok.empty:
        return "Tidak ada provinsi dengan data lengkap pada filter ini"
    if pasangan.startswith("Sapi potong"):
        a = ok.assign(selisih=ok["porsi_prod"] - ok["porsi_pop"])
        hi, lo = a.loc[a["selisih"].idxmax()], a.loc[a["selisih"].idxmin()]
        return (
            f"{hi['provinsi']} hanya punya {fmt_persen(hi['porsi_pop'])} sapi potong nasional tetapi mencatat "
            f"{fmt_persen(hi['porsi_prod'])} produksi daging sapi; {lo['provinsi']} kebalikannya "
            f"({fmt_persen(lo['porsi_pop'])} vs {fmt_persen(lo['porsi_prod'])}) ({label_tahun(tahun)})"
        )
    hi, lo = ok.loc[ok["kg_per_ekor"].idxmax()], ok.loc[ok["kg_per_ekor"].idxmin()]
    return (
        f"Produktivitas susu berbeda jauh: {hi['provinsi']} {fmt_angka(hi['kg_per_ekor'])} kg/ekor/tahun, "
        f"{lo['provinsi']} {fmt_angka(lo['kg_per_ekor'])} kg/ekor/tahun ({label_tahun(tahun)})"
    )


# ---------------------------------------------------------------------------
# Grafik 5 - perubahan dalam satu segmen
# ---------------------------------------------------------------------------
def pilihan_segmen(komoditas: str) -> list[str]:
    if terdampak(komoditas):
        return ["2017 → 2022", "2024 → 2025*"]
    return ["2017 → 2022", "2024 → 2025*", "2017 → 2025*"]


def segmen_bawaan(tahun: int) -> str:
    """Segmen yang memuat tahun pada filter global."""
    return "2024 → 2025*" if tahun >= 2024 else "2017 → 2022"


def data_perubahan(df_prov, df_nas, komoditas, label_segmen, wilayah, porsi_min: float = 1.0) -> pd.DataFrame:
    th0, th1 = SEGMEN_PERUBAHAN[label_segmen]
    d = df_prov[(df_prov["komoditas"] == komoditas) & (df_prov["tahun"].isin([th0, th1]))]
    # Provinsi pemekaran belum ada sebelum 2023 -> pakai padanan 34 provinsi bila tahun awal < 2023
    kolom = "provinsi_34" if th0 < config.TAHUN_MULAI_ST2023 else "provinsi"
    p = d.groupby([kolom, "tahun"])["nilai"].sum(min_count=1).unstack()
    if th0 not in p or th1 not in p:
        return pd.DataFrame()
    p = p.rename(columns={th0: "awal", th1: "akhir"}).dropna()
    p = p[p["awal"] > 0]
    p["perubahan"] = 100 * (p["akhir"] / p["awal"] - 1)
    p["porsi_awal"] = 100 * p["awal"] / nilai_nasional(df_nas, komoditas, th0)
    p = p.reset_index().rename(columns={kolom: "provinsi"})
    p["wilayah"] = p["provinsi"].map(config.WILAYAH_PROVINSI)
    p = filter_wilayah(p, wilayah)
    if porsi_min:
        p = p[p["porsi_awal"] >= porsi_min]
    flag = df_prov[
        (df_prov["komoditas"] == komoditas) & (df_prov["tahun"].between(th0 + 1, th1)) & (df_prov["flag_anomali"] != "")
    ]
    catatan: dict[str, str] = {}
    for _, r in flag.sort_values("tahun").iterrows():
        kunci = r[kolom]
        catatan[kunci] = (
            catatan.get(kunci, "") + "; " if kunci in catatan else ""
        ) + f"{r['tahun']}: {r['flag_anomali']}"
    p["catatan"] = p["provinsi"].map(catatan).fillna("")
    return p.sort_values("perubahan")


def judul_perubahan(p: pd.DataFrame, komoditas: str, label_segmen: str) -> str:
    if p.empty:
        return "Tidak ada provinsi yang memenuhi syarat pada filter ini"
    turun = p[p["perubahan"] < 0].nsmallest(2, "perubahan")
    naik = p[p["perubahan"] > 0].nlargest(1, "perubahan")
    th = label_segmen.replace(" → ", "–")
    if len(turun) and turun["perubahan"].iloc[0] <= -30:
        nama = " dan ".join(turun["provinsi"])
        batas = abs(turun["perubahan"].max())
        batas_teks = fmt_persen(np.floor(batas), 0)
        return f"Populasi {komoditas.lower()} di {nama} menyusut lebih dari {batas_teks} sepanjang {th}"
    if len(naik):
        r = naik.iloc[0]
        laju = fmt_persen(r["perubahan"], 1, tanda=True)
        return f"{komoditas}: {r['provinsi']} tumbuh paling cepat ({laju}) sepanjang {th}"
    return f"{komoditas}: perubahan per provinsi sepanjang {th}"


# ---------------------------------------------------------------------------
# Tiga temuan utama (tetap, dihitung dari data)
# ---------------------------------------------------------------------------
def temuan_utama(df_prov, df_nas) -> list[dict]:
    th = max(daftar_tahun(df_prov))
    tl = label_tahun(th)
    hasil = []

    peta = data_peta(df_prov, df_nas, "Sapi Perah", th, SEMUA_WILAYAH)
    jawa_sapi = peta.loc[peta["wilayah"] == "Jawa", "porsi"].sum()
    susu = data_peta(df_prov, df_nas, "Susu Sapi Perah", th, SEMUA_WILAYAH)
    jawa_susu = susu.loc[susu["wilayah"] == "Jawa", "porsi"].sum()
    hasil.append(
        {
            "angka": fmt_persen(jawa_susu),
            "judul": "Susu nasional bertumpu pada Pulau Jawa",
            "teks": f"Jawa menampung {fmt_persen(jawa_sapi)} sapi perah dan menghasilkan {fmt_persen(jawa_susu)} "
            f"susu sapi nasional pada {tl}. Artinya, pasokan susu nasional sangat bergantung pada segelintir "
            "provinsi di Jawa.",
        }
    )

    j, _ = data_scatter(df_prov, df_nas, "Sapi potong vs daging sapi", th, SEMUA_WILAYAH)
    a = j.assign(selisih=j["porsi_prod"] - j["porsi_pop"])
    hi, lo = a.loc[a["selisih"].idxmax()], a.loc[a["selisih"].idxmin()]
    hasil.append(
        {
            "angka": f"{fmt_persen(hi['porsi_pop'])} → {fmt_persen(hi['porsi_prod'])}",
            "judul": "Sapi dipelihara di satu tempat, dipotong di tempat lain",
            "teks": f"{hi['provinsi']} hanya memiliki {fmt_persen(hi['porsi_pop'])} sapi potong nasional tetapi "
            f"mencatat {fmt_persen(hi['porsi_prod'])} produksi daging sapi, sedangkan {lo['provinsi']} memiliki "
            f"{fmt_persen(lo['porsi_pop'])} sapi tetapi hanya {fmt_persen(lo['porsi_prod'])} daging ({tl}).",
        }
    )

    d = data_tren(df_prov, df_nas, KOMODITAS_TREN, SEMUA_WILAYAH)
    g = d.groupby("komoditas").apply(
        lambda x: 100 * (x["nilai"].iloc[-1] / x["nilai"].iloc[0] - 1), include_groups=False
    )
    th0 = int(d["tahun"].min())
    telur, susu_g = g["Telur Ayam Ras Petelur"], g["Susu Sapi Perah"]
    hasil.append(
        {
            "angka": f"{fmt_persen(telur, 0, tanda=True)} vs {fmt_persen(susu_g, 0, tanda=True)}",
            "judul": "Protein unggas melesat, susu justru menyusut",
            "teks": f"Sepanjang {th0}–{tl}, produksi telur ayam ras tumbuh {fmt_persen(telur, 1)} dan daging ayam ras "
            f"{fmt_persen(g['Daging Ayam Ras Pedaging'], 1)}, sementara susu sapi turun {fmt_persen(abs(susu_g), 1)} "
            f"dan daging sapi hampir stagnan ({fmt_persen(g['Daging Sapi'], 1, tanda=True)}).",
        }
    )
    return hasil
