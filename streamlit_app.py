"""Entry point: streamlit run streamlit_app.py"""
import streamlit as st

st.set_page_config(page_title="EraPhone Retail Intelligence", page_icon="📱", layout="wide",
                   initial_sidebar_state="expanded")

from src import ui  # noqa: E402  (set_page_config harus dipanggil pertama)
from src.data import DataError, load_transactions  # noqa: E402

ui.inject_css()
try:
    df_all = load_transactions()
except DataError as e:
    st.error(str(e))
    st.stop()

ctx = ui.sidebar(df_all)
ui.require_data(ctx)
st.session_state["ctx"] = ctx

pages = [
    st.Page("app_pages/overview.py", title="Ringkasan", icon=":material/space_dashboard:", url_path="ringkasan", default=True),
    st.Page("app_pages/performance.py", title="Kinerja", icon=":material/trending_up:", url_path="kinerja"),
    st.Page("app_pages/products.py", title="Produk", icon=":material/inventory_2:", url_path="produk"),
    st.Page("app_pages/insights.py", title="Wawasan", icon=":material/lightbulb:", url_path="wawasan"),
    st.Page("app_pages/forecast.py", title="Simulasi", icon=":material/tune:", url_path="simulasi"),
]
st.navigation(pages, position="top").run()
