"""Komponen UI Streamlit: CSS, sidebar (navigasi + filter), pembungkus grafik, kartu KPI."""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from . import metrics as M
from .config import APP_NAME, COLORS as C, PAGES
from .utils import date_label, num

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
.stApp, [data-testid="stMarkdownContainer"], [data-testid="stMetric"], [data-testid="stSidebar"] {{
    font-family: 'Plus Jakarta Sans', 'Segoe UI', system-ui, sans-serif;
}}
.block-container {{ max-width: 1320px; padding-top: 2.2rem; padding-bottom: 4rem; }}
h1, h2, h3 {{ letter-spacing: -0.015em; font-weight: 700; color: {C['primary']}; }}
h1 {{ font-size: 2rem; margin-bottom: .1rem; }}
[data-testid="stMetricValue"] {{ font-weight: 700; font-size: 1.6rem; font-variant-numeric: tabular-nums; }}
[data-testid="stMetricLabel"] {{ color: {C['muted']}; }}
[data-testid="stMetricLabel"] p, [data-testid="stMetricDelta"] {{ white-space: normal; overflow-wrap: anywhere; }}
.ep-brand {{ display:flex; align-items:center; gap:.6rem; margin:.2rem 0 1rem 0; }}
.ep-mark {{ width:6px; height:34px; background:{C['accent']}; border-radius:3px; }}
.ep-brand b {{ font-size:1.05rem; color:{C['primary']}; line-height:1.1; }}
.ep-brand span {{ display:block; font-size:.78rem; color:{C['muted']}; font-weight:500; }}
.ep-lead {{ color:{C['muted']}; margin:.2rem 0 1.2rem 0; max-width: 62rem; }}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def page_header(title: str, lead: str) -> None:
    st.title(title)
    st.markdown(f'<p class="ep-lead">{lead}</p>', unsafe_allow_html=True)


def show(fig: go.Figure, key: str, **kw):
    return st.plotly_chart(fig, width="stretch", theme=None, key=key,
                           config={"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}, **kw)


def kpi_row(items: list[tuple]) -> None:
    """items: (label, value, delta|None, help|None)."""
    cols = st.columns(len(items))
    for col, it in zip(cols, items):
        label, value, delta, hlp = (list(it) + [None, None])[:4]
        with col:
            is_change = isinstance(delta, str) and delta[:1] in "+-−"
            st.metric(label, value, delta, help=hlp, border=True,
                      delta_arrow="auto" if is_change else "off", delta_color="normal" if is_change else "off")


def insight_card(lines: list[str], title: str | None = None) -> None:
    with st.container(border=True):
        if title:
            st.markdown(f"**{title}**")
        if not lines:
            st.caption("Belum ada insight untuk filter ini.")
        for l in lines:
            st.markdown(f"- {l}")


@dataclass
class Filters:
    start: pd.Timestamp
    end: pd.Timestamp
    brands: list[str]
    cats: list[str]
    df: pd.DataFrame
    monthly: pd.DataFrame
    page: str


def _reset(dmin, dmax) -> None:
    st.session_state["f_date"] = (dmin.date(), dmax.date())
    st.session_state["f_brand"] = []
    st.session_state["f_cat"] = []


def sidebar(df_all: pd.DataFrame) -> Filters:
    dmin, dmax = df_all["tanggal_order"].min(), df_all["tanggal_order"].max()
    with st.sidebar:
        st.markdown(f'<div class="ep-brand"><div class="ep-mark"></div><div><b>{APP_NAME}</b>'
                    f'<span>Dashboard keputusan penjualan</span></div></div>', unsafe_allow_html=True)
        page = st.radio("Halaman", PAGES, key="nav", label_visibility="collapsed")
        st.divider()
        st.markdown("**Filter global**")
        st.session_state.setdefault("f_date", (dmin.date(), dmax.date()))
        st.session_state.setdefault("f_brand", [])
        st.session_state.setdefault("f_cat", [])
        rng = st.date_input("Periode", key="f_date", min_value=dmin.date(), max_value=dmax.date(), format="DD/MM/YYYY")
        brand_opts = df_all.groupby("brand")["total_value"].sum().sort_values(ascending=False).index.tolist()
        cat_opts = df_all.groupby("kategori")["total_value"].sum().sort_values(ascending=False).index.tolist()
        brands = st.multiselect("Brand", brand_opts, key="f_brand", placeholder="Semua brand")
        cats = st.multiselect("Kategori", cat_opts, key="f_cat", placeholder="Semua kategori")
        st.button("Reset filter", on_click=_reset, args=(dmin, dmax), width="stretch")
        with st.expander("Catatan data"):
            n_dup = int(df_all["baris_identik"].sum())
            st.caption(
                f"Data {date_label(dmin)} – {date_label(dmax)}, {num(len(df_all))} baris, "
                f"{num(df_all['nama_barang'].nunique())} produk.\n\n"
                f"Terdapat **{num(n_dup)} baris identik** (item, tanggal, dan harga sama). Tanpa ID order tidak bisa "
                f"dipastikan apakah itu duplikat atau penjualan ganda, sehingga dipertahankan.\n\n"
                f"“Transaksi” di dashboard = baris penjualan, bukan struk/pelanggan.")

    if not (isinstance(rng, (tuple, list)) and len(rng) == 2):
        st.info("Pilih tanggal akhir pada filter Periode untuk melanjutkan.")
        st.stop()
    start, end = pd.Timestamp(rng[0]), pd.Timestamp(rng[1])
    df = M.apply_filters(df_all, start, end, brands, cats)
    monthly = M.monthly_summary(df, start, end)
    return Filters(start, end, brands, cats, df, monthly, page)


def require_data(f: Filters) -> None:
    if f.df.empty:
        st.warning("Tidak ada penjualan untuk kombinasi filter ini. Ubah periode, brand, atau kategori di sidebar.")
        st.stop()
