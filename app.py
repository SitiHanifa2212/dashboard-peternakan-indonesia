"""Dashboard Peternakan Indonesia 2017–2025*.

Jalankan dari folder proyek:
    python -m streamlit run app.py

Alur: muat data (di-cache) -> filter di panel samping -> tampilkan setiap bagian.
Logika ada di modules/, berkas ini hanya menyusun halaman.
"""

from __future__ import annotations

import streamlit as st

from modules import data_analysis as da
from modules import data_loader as dl
from modules import sections, sidebar, theme

st.set_page_config(page_title="Dashboard Peternakan Indonesia", page_icon="🐄", layout="wide")
st.markdown(theme.css(), unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def muat_data():
    return dl.muat_provinsi(), dl.muat_nasional()


@st.cache_data(show_spinner=False)
def muat_peta():
    return dl.jalur_provinsi(dl.muat_geojson())


@st.cache_data(show_spinner=False)
def hitung_temuan(_prov, _nas):
    return da.temuan_utama(_prov, _nas)


try:
    prov, nas = muat_data()
    jalur = muat_peta()
except (dl.DataTidakDitemukan, ValueError) as e:
    st.error(f"Data belum siap: {e}")
    st.stop()

f = sidebar.tampilkan(prov)

sections.banner(prov, f)
sections.catatan_filter(f)
sections.kpi(prov, nas, f)
sections.tren(prov, nas, f)
sections.peta(prov, nas, jalur, f)
sections.heatmap(prov, nas, f)
sections.scatter(prov, nas, f)
sections.perubahan(prov, nas, f)
sections.temuan(hitung_temuan(prov, nas))
sections.metodologi()
