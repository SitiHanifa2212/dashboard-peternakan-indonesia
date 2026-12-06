"""Pengujian menyeluruh dashboard (Tahap 7).

Jalankan dari root proyek:
    python tests/test_dashboard.py          # uji cepat (fungsi + contoh aplikasi)
    python tests/test_dashboard.py --penuh  # juga menjalankan aplikasi untuk semua tahun x komoditas

Yang diuji:
 1. Data terbaca, kunci unik, tidak ada nilai negatif, satuan konsisten.
 2. 38 provinsi di peta cocok 100% dengan nama di data.
 3. Semua fungsi analisis + grafik berjalan untuk setiap kombinasi tahun x komoditas x wilayah.
 4. KPI sama dengan perhitungan manual dari CSV.
 5. Perubahan lintas metode (2022->2023, 2023->2024) tidak pernah dihitung.
 6. Angka nasional tidak dihitung dua kali (tidak ada baris INDONESIA di data provinsi).
 7. Aplikasi Streamlit berjalan tanpa error untuk berbagai kombinasi filter.
"""

from __future__ import annotations

import itertools
import sys
import time
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from modules import config  # noqa: E402
from modules import data_analysis as da
from modules import data_loader as dl
from modules import visualizations as viz  # noqa: E402

warnings.simplefilter("error", FutureWarning)
HASIL = []


def cek(nama: str, kondisi: bool, rincian: str = "") -> None:
    HASIL.append((nama, bool(kondisi), rincian))
    print(("  LULUS " if kondisi else "  GAGAL ") + nama + (f"  [{rincian}]" if rincian and not kondisi else ""))


def uji_data(prov, nas, geo):
    print("1-2. Data dan peta")
    cek("data provinsi terbaca", len(prov) > 0, f"{len(prov)} baris")
    cek(
        "kunci provinsi x komoditas x tahun unik",
        not prov.duplicated(["tabel", "komoditas", "provinsi", "tahun"]).any(),
    )
    cek("tidak ada nilai negatif", not (prov["nilai"] < 0).any())
    cek("tidak ada baris INDONESIA di data provinsi", not prov["provinsi"].str.upper().eq("INDONESIA").any())
    cek("satu satuan per komoditas", prov.groupby("komoditas")["satuan"].nunique().max() == 1)
    cek(
        "nilai kosong selalu punya status bukan 'tersedia'",
        not ((prov["nilai"].isna()) & (prov["status_nilai"] == "tersedia")).any(),
    )
    cek(
        "tidak ada nol yang dicurigai tersisa sebagai angka",
        not ((prov["status_nilai"] == "nol_dicurigai") & prov["nilai"].notna()).any(),
    )
    nama_peta = {f["id"] for f in geo["features"]}
    cek(
        "38 provinsi peta = 38 provinsi data",
        nama_peta == set(prov["provinsi"]) and len(nama_peta) == 38,
        f"selisih {nama_peta ^ set(prov['provinsi'])}",
    )


def uji_kombinasi(prov, nas, geo):
    print("3. Semua kombinasi fungsi analisis + grafik")
    jalur = dl.jalur_provinsi(geo)
    pilihan_wilayah = [da.SEMUA_WILAYAH] + [[w] for w in da.SEMUA_WILAYAH] + [["Jawa", "Papua"]]
    gagal = []
    n = 0
    for th, kom in itertools.product(da.daftar_tahun(prov), sorted(prov["komoditas"].unique())):
        for w in pilihan_wilayah:
            n += 1
            try:
                kpi = da.hitung_kpi(prov, nas, kom, th, w)
                d = da.data_peta(prov, nas, kom, th, w)
                da.judul_peta(d, kom, th, w)
                viz.fig_peta(d, jalur, kom, kpi.satuan)
                viz.fig_peringkat(da.data_peringkat(d), kom, kpi.satuan)
                for seg in da.pilihan_segmen(kom):
                    p = da.data_perubahan(prov, nas, kom, seg, w, 1.0)
                    da.judul_perubahan(p, kom, seg)
                    viz.fig_perubahan(p, seg)
            except Exception as e:  # noqa: BLE001
                gagal.append(f"{th}/{kom}/{w}: {type(e).__name__}: {e}")
        for w in pilihan_wilayah:
            try:
                for top, urut in [(10, False), (15, True), (None, False)]:
                    m = da.data_heatmap(prov, nas, th, w, top, urut)
                    da.judul_heatmap(m, th)
                for pas in da.PASANGAN_SCATTER:
                    j, r = da.data_scatter(prov, nas, pas, th, w)
                    da.judul_scatter(j, pas, th)
                    viz.fig_scatter(j, r, *da.PASANGAN_SCATTER[pas])
            except Exception as e:  # noqa: BLE001
                gagal.append(f"{th}/heatmap-scatter/{w}: {type(e).__name__}: {e}")
    for w in pilihan_wilayah:
        for mode in ("ton", "indeks"):
            try:
                d = da.data_tren(prov, nas, da.KOMODITAS_TREN, w)
                da.judul_tren(d)
                viz.fig_tren(d, mode, 2024)
                viz.fig_tren(da.data_tren(prov, nas, [], w), mode, 2024)
                viz.fig_tren(da.data_tren(prov, nas, da.KOMODITAS_TREN, w, (2019, 2022)), mode, 2024)
            except Exception as e:  # noqa: BLE001
                gagal.append(f"tren/{w}/{mode}: {e}")
    cek(f"{n} kombinasi tahun x komoditas x wilayah tanpa error", not gagal, "; ".join(gagal[:3]))


def uji_kpi(prov, nas):
    print("4-6. Ketepatan KPI dan aturan metodologi")
    # Total nasional = baris nasional
    for kom, th in [("Sapi Potong", 2022), ("Sapi Potong", 2025), ("Daging Sapi", 2024), ("Susu Sapi Perah", 2021)]:
        kpi = da.hitung_kpi(prov, nas, kom, th, da.SEMUA_WILAYAH)
        manual = nas[(nas["komoditas"] == kom) & (nas["tahun"] == th)]["nilai"].iloc[0]
        cek(f"KPI total {kom} {th} = angka nasional", np.isclose(kpi.total, manual))
    # Total wilayah = jumlah provinsi wilayah itu
    kpi = da.hitung_kpi(prov, nas, "Sapi Potong", 2025, ["Jawa"])
    manual = prov[(prov["komoditas"] == "Sapi Potong") & (prov["tahun"] == 2025) & (prov["wilayah"] == "Jawa")][
        "nilai"
    ].sum()
    cek("KPI total Jawa = jumlah provinsi Jawa", np.isclose(kpi.total, manual))
    # Perubahan dihitung benar dalam segmen
    a = nas[(nas["komoditas"] == "Daging Sapi") & (nas["tahun"] == 2025)]["nilai"].iloc[0]
    b = nas[(nas["komoditas"] == "Daging Sapi") & (nas["tahun"] == 2024)]["nilai"].iloc[0]
    kpi = da.hitung_kpi(prov, nas, "Daging Sapi", 2025, da.SEMUA_WILAYAH)
    cek("KPI perubahan daging sapi 2025 = manual", kpi.perubahan_bisa and np.isclose(kpi.perubahan, 100 * (a / b - 1)))
    # Lintas metode tidak pernah dihitung
    lintas_ok = True
    for kom in config.KOMODITAS_TERDAMPAK_ST2023:
        for th in (2023, 2024):
            if da.hitung_kpi(prov, nas, kom, th, da.SEMUA_WILAYAH).perubahan_bisa:
                lintas_ok = False
    cek("perubahan lintas metode (2022→2023, 2023→2024) tidak dihitung", lintas_ok)
    # Komoditas kontinu tetap dihitung di 2023
    cek(
        "komoditas kontinu (daging sapi) tetap dihitung 2022→2023",
        da.hitung_kpi(prov, nas, "Daging Sapi", 2023, da.SEMUA_WILAYAH).perubahan_bisa,
    )
    # Segmen perubahan tidak melintasi metode
    cek("pilihan segmen komoditas terdampak tidak memuat 2017→2025*", "2017 → 2025*" not in da.pilihan_segmen("Babi"))
    # Porsi peta menjumlah ~100% bila tidak ada NA
    d = da.data_peta(prov, nas, "Sapi Potong", 2025, da.SEMUA_WILAYAH)
    cek("porsi semua provinsi sapi potong 2025 = 100%", abs(d["porsi"].sum() - 100) < 0.01, f"{d['porsi'].sum():.3f}")
    # Label tahun sementara konsisten
    cek("label 2025 = '2025*'", da.label_tahun(2025) == "2025*" and da.label_tahun(2024) == "2024")


def uji_aplikasi(penuh: bool):
    print("7. Aplikasi Streamlit (AppTest)")
    from streamlit.testing.v1 import AppTest

    def jalan(atur=None):
        at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120).run()
        if atur:
            atur(at)
            at.run()
        return at

    at = jalan()
    cek("aplikasi terbuka tanpa error", not at.exception, str([e.value for e in at.exception][:1]))
    cek("lima grafik + peringkat tampil", len(at.get("plotly_chart")) == 6, f"{len(at.get('plotly_chart'))} grafik")

    def pilih(a, kunci, nilai):
        a.get_by_key(kunci).set_value(nilai)

    skenario = [
        ("Tahun 2023 + Kambing (banyak NA)", lambda a: (pilih(a, "f_tahun", 2023), pilih(a, "f_komoditas", "Kambing"))),
        ("Tahun 2017 (tahun pertama)", lambda a: pilih(a, "f_tahun", 2017)),
        ("Wilayah dikosongkan", lambda a: pilih(a, "f_wilayah", [])),
        ("Wilayah Papua saja + Babi", lambda a: (pilih(a, "f_wilayah", ["Papua"]), pilih(a, "f_komoditas", "Babi"))),
        ("Tren tanpa komoditas", lambda a: pilih(a, "tren_kom", [])),
        (
            "Tren rentang 2019–2022, mode ton",
            lambda a: (pilih(a, "tren_rentang", (2019, 2022)), pilih(a, "tren_mode", "Ton")),
        ),
        ("Tren rentang satu tahun (2020–2020)", lambda a: pilih(a, "tren_rentang", (2020, 2020))),
        ("Heatmap semua provinsi per pulau", lambda a: (pilih(a, "hm_top", "Semua"), pilih(a, "hm_pulau", True))),
        (
            "Scatter sapi perah vs susu tahun 2019",
            lambda a: (pilih(a, "sc_pair", "Sapi perah vs susu"), pilih(a, "f_tahun", 2019)),
        ),
        (
            "Susu 2021 (total nasional diperbaiki)",
            lambda a: (pilih(a, "f_tahun", 2021), pilih(a, "f_komoditas", "Susu Sapi Perah")),
        ),
    ]
    for nama, atur in skenario:
        at = jalan(atur)
        cek(f"skenario: {nama}", not at.exception, str([e.value for e in at.exception][:1]))

    # Tombol reset mengembalikan filter ke bawaan
    at = jalan(lambda a: (pilih(a, "f_tahun", 2019), pilih(a, "f_wilayah", ["Jawa"])))
    at.button[0].click().run()
    cek(
        "tombol reset mengembalikan tahun & wilayah bawaan",
        not at.exception and at.get_by_key("f_tahun").value == 2025 and len(at.get_by_key("f_wilayah").value) == 7,
        f"tahun={at.get_by_key('f_tahun').value}",
    )

    if penuh:
        mulai = time.time()
        gagal = []
        for th in da.daftar_tahun(dl.muat_provinsi()):
            for kom in sorted(dl.muat_provinsi()["komoditas"].unique()):
                at = jalan(lambda a, th=th, kom=kom: (pilih(a, "f_tahun", th), pilih(a, "f_komoditas", kom)))
                if at.exception:
                    gagal.append(f"{th}/{kom}: {at.exception[0].value}")
        cek(f"aplikasi: semua tahun x komoditas ({time.time() - mulai:.0f} dtk)", not gagal, "; ".join(gagal[:3]))


def main():
    penuh = "--penuh" in sys.argv
    prov, nas, geo = dl.muat_provinsi(), dl.muat_nasional(), dl.muat_geojson()
    uji_data(prov, nas, geo)
    uji_kombinasi(prov, nas, geo)
    uji_kpi(prov, nas)
    uji_aplikasi(penuh)
    gagal = [h for h in HASIL if not h[1]]
    print(f"\nRingkasan: {len(HASIL) - len(gagal)}/{len(HASIL)} pemeriksaan lulus.")
    sys.exit(1 if gagal else 0)


if __name__ == "__main__":
    main()
