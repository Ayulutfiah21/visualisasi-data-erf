"""Entry point: streamlit run streamlit_app.py"""
import streamlit as st

st.set_page_config(page_title="EraPhone Retail Intelligence", page_icon="📱", layout="wide",
                   initial_sidebar_state="expanded")

from src import ui  # noqa: E402  (set_page_config harus dipanggil pertama)
from src.data import DataError, load_transactions  # noqa: E402
from src.views import forecast, insights, overview, performance, products  # noqa: E402

PAGE_FUNCS = {
    "Ringkasan Eksekutif": overview.render,
    "Kinerja Penjualan": performance.render,
    "Produk & Kategori": products.render,
    "Wawasan Bisnis": insights.render,
    "Proyeksi & Simulasi": forecast.render,
}

ui.inject_css()
try:
    df_all = load_transactions()
except DataError as e:
    st.error(str(e))
    st.stop()

f = ui.sidebar(df_all)
ui.require_data(f)
PAGE_FUNCS[f.page](f)
