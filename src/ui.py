"""Komponen UI Streamlit: CSS, banner halaman, kartu KPI, kartu grafik, sidebar filter."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from html import escape

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from . import metrics as M
from .config import APP_NAME, COLORS as C
from .utils import date_label

# Ikon SVG sederhana (stroke) — tidak bergantung pada font eksternal.
_ICONS = {
    "cash": '<rect x="2" y="6" width="20" height="12" rx="2"/><circle cx="12" cy="12" r="2.6"/><path d="M6 9v.01M18 15v.01"/>',
    "trend": '<polyline points="3 17 9 11 13 15 21 7"/><polyline points="15 7 21 7 21 13"/>',
    "receipt": '<path d="M6 2h12v20l-3-2-3 2-3-2-3 2z"/><path d="M9 8h6M9 12h6"/>',
    "box": '<path d="M21 8l-9-5-9 5v8l9 5 9-5z"/><path d="M3 8l9 5 9-5M12 13v8"/>',
    "tag": '<path d="M20 12l-8 8-9-9V3h8z"/><circle cx="7.5" cy="7.5" r="1.4"/>',
    "target": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.2"/>',
    "flag": '<path d="M5 21V4"/><path d="M5 4h12l-2 4 2 4H5"/>',
    "grid": '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
    "bars": '<path d="M4 20V10M10 20V4M16 20v-8M22 20H2"/>',
    "bag": '<path d="M5 8h14l-1 13H6z"/><path d="M9 8a3 3 0 016 0"/>',
    "bulb": '<path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 00-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0012 3z"/>',
    "sliders": '<path d="M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0"/><circle cx="16" cy="6" r="2"/><circle cx="10" cy="12" r="2"/><circle cx="18" cy="18" r="2"/>',
}
_KPI_ICONS = ["cash", "trend", "receipt", "box", "tag"]


def _svg(name: str, size: int = 20) -> str:
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round">{_ICONS[name]}</svg>')


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
:root { --red:#C8102E; --red-dark:#8C0B1E; --ink:#2A1F1F; --muted:#7A6B6B; --line:#EBD9D5; --card:#FFFFFF; }
.stApp, [data-testid="stMarkdownContainer"], [data-testid="stSidebar"] {
    font-family: 'Plus Jakarta Sans', 'Segoe UI', system-ui, sans-serif; }
[data-testid="stToolbarActions"], [data-testid="stAppDeployButton"], [data-testid="stMainMenu"], [data-testid="stDecoration"], [data-testid="stStatusWidget"] { display: none !important; }
.block-container { max-width: 1320px; padding-top: 4.6rem; padding-bottom: 3rem; animation: epfade .45s ease both; }
@keyframes epfade { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }

/* Banner halaman */
.ep-hero { position: relative; overflow: hidden; display: flex; align-items: center; gap: 1rem; color: #fff;
    background:
      radial-gradient(circle at 92% 20%, rgba(255,255,255,.16) 0, rgba(255,255,255,0) 38%),
      radial-gradient(circle at 78% 120%, rgba(255,210,77,.16) 0, rgba(255,210,77,0) 40%),
      linear-gradient(120deg, #C8102E 0%, #A30D26 60%, #7F0A1D 100%);
    border-radius: 18px; padding: 1.2rem 1.5rem; margin: 0 0 .9rem 0; box-shadow: 0 8px 24px rgba(163,13,38,.18); }
.ep-hero .ico { flex: 0 0 auto; width: 46px; height: 46px; border-radius: 14px; background: rgba(255,255,255,.18);
    display: flex; align-items: center; justify-content: center; }
.ep-hero h1 { color: #fff; font-size: 1.65rem; font-weight: 800; margin: 0; padding: 0; line-height: 1.15; letter-spacing: -.01em; }
.ep-hero p { color: rgba(255,255,255,.85); margin: .15rem 0 0 0; font-size: .9rem; }
.ep-chips { display: flex; flex-wrap: wrap; gap: .4rem; margin: 0 0 1rem 0; }
.ep-chip { font-size: .78rem; font-weight: 600; color: var(--red-dark); background: #fff; border: 1px solid var(--line);
    border-radius: 999px; padding: .22rem .7rem; }

/* Kartu KPI */
.ep-kpi { position: relative; background: var(--card); border: 1px solid var(--line); border-radius: 16px; padding: .85rem 1rem;
    height: 122px; margin-bottom: .9rem; display: flex; flex-direction: column; justify-content: space-between; overflow: hidden;
    transition: transform .18s ease, box-shadow .18s ease; }
.ep-kpi::before { content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 4px; background: linear-gradient(var(--red), var(--red-dark)); }
.ep-kpi:hover { transform: translateY(-3px); box-shadow: 0 10px 22px rgba(163,13,38,.14); }
.ep-kpi .top { display: flex; justify-content: space-between; align-items: center; gap: .5rem; }
.ep-kpi .lab { font-size: .8rem; font-weight: 600; color: var(--muted); line-height: 1.2; }
.ep-kpi .ico { flex: 0 0 auto; width: 32px; height: 32px; border-radius: 10px; background: #FDECEE; color: var(--red);
    display: flex; align-items: center; justify-content: center; }
.ep-kpi .val { font-size: 1.55rem; font-weight: 800; color: var(--ink); font-variant-numeric: tabular-nums; line-height: 1.1; }
.ep-kpi .pill { align-self: flex-start; font-size: .74rem; font-weight: 700; border-radius: 999px; padding: .1rem .55rem;
    background: #F3EEEC; color: #6B5B5B; }
.ep-kpi .pill.up { background: #E3F4E8; color: #1E8449; }
.ep-kpi .pill.down { background: #FBE4E1; color: #B03A2E; }
.ep-kpi .pill.empty { visibility: hidden; }

/* Kartu grafik & tab */
[data-testid="stVerticalBlockBorderWrapper"] { transition: box-shadow .18s ease, border-color .18s ease; }
[data-testid="stVerticalBlockBorderWrapper"]:hover { box-shadow: 0 6px 18px rgba(163,13,38,.08); }
.stTabs [data-baseweb="tab-list"] { gap: .4rem; border-bottom: none; }
.stTabs button[role="tab"] { height: auto; background: #fff; border: 1px solid var(--line); border-radius: 999px; padding: .35rem 1rem; }
.stTabs button[role="tab"] p { font-weight: 600; font-size: .88rem; }
.stTabs button[role="tab"][aria-selected="true"] { background: var(--red); border-color: var(--red); }
.stTabs button[role="tab"][aria-selected="true"] p { color: #fff; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none; }
h2, h3 { letter-spacing: -.01em; font-weight: 700; }

/* Sidebar */
.ep-brand { display: flex; align-items: center; gap: .6rem; margin: .1rem 0 1rem 0; }
.ep-brand .ep-logo { width: 38px; height: 38px; border-radius: 11px; background: #fff; color: var(--red);
    display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 1.2rem; }
.ep-brand b { font-size: 1.02rem; line-height: 1.15; color: #fff; }
.ep-side-title { font-size: .72rem; letter-spacing: .08em; text-transform: uppercase; font-weight: 700; opacity: .75; margin: .6rem 0 .3rem 0; }

@media (max-width: 760px) { .ep-kpi { height: auto; gap: .5rem; } .ep-hero h1 { font-size: 1.3rem; } }
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def page_header(title: str, lead: str = "", icon: str = "grid") -> None:
    chips = "".join(f'<span class="ep-chip">{escape(c)}</span>' for c in st.session_state.get("_chips", []))
    lead_html = f"<p>{escape(lead)}</p>" if lead else ""
    st.markdown(f'<div class="ep-hero"><div class="ico">{_svg(icon, 24)}</div><div><h1>{escape(title)}</h1>{lead_html}</div></div>'
                f'<div class="ep-chips">{chips}</div>', unsafe_allow_html=True)


def show(fig: go.Figure, key: str, **kw):
    return st.plotly_chart(fig, width="stretch", theme=None, key=key,
                           config={"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}, **kw)


@contextmanager
def card(title: str | None = None, height: int | None = None):
    """Kotak bergaris dengan tinggi tetap agar kotak sebaris selalu sama besar."""
    kw = {"height": height} if height else {}
    with st.container(border=True, **kw):
        if title:
            st.markdown(f"**{title}**")
        yield


def inner(height: int) -> int:
    """Tinggi grafik yang muat di dalam kartu bertinggi `height`."""
    return max(height - 66, 160)


def kpi_row(items: list[tuple], height: int | None = None) -> None:
    """items: (label, value, delta|None, tooltip|None, icon|None). Semua kartu sama tinggi."""
    cols = st.columns(len(items))
    for i, (col, it) in enumerate(zip(cols, items)):
        label, value, delta, tip, icon = (list(it) + [None, None, None])[:5]
        icon = icon if icon in _ICONS else _KPI_ICONS[i % len(_KPI_ICONS)]
        tone = "up" if isinstance(delta, str) and delta[:1] == "+" else "down" if isinstance(delta, str) and delta[:1] in "-−" else ""
        arrow = "▲ " if tone == "up" else "▼ " if tone == "down" else ""
        pill = f'<span class="pill {tone}">{arrow}{escape(delta)}</span>' if delta else '<span class="pill empty">–</span>'
        with col:
            st.markdown(f'<div class="ep-kpi" title="{escape(tip or "")}"><div class="top"><span class="lab">{escape(label)}</span>'
                        f'<span class="ico">{_svg(icon, 18)}</span></div><div class="val">{escape(str(value))}</div>{pill}</div>',
                        unsafe_allow_html=True)


def insight_card(lines: list[str], title: str | None = None, height: int | None = None) -> None:
    with card(title, height):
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


def _set_period(start, end) -> None:
    st.session_state["f_date"] = (start.date(), end.date())


def _reset(dmin, dmax) -> None:
    _set_period(dmin, dmax)
    st.session_state["f_brand"] = []
    st.session_state["f_cat"] = []


def sidebar(df_all: pd.DataFrame) -> Filters:
    dmin, dmax = df_all["tanggal_order"].min(), df_all["tanggal_order"].max()
    with st.sidebar:
        st.markdown(f'<div class="ep-brand"><div class="ep-logo">E</div><b>{escape(APP_NAME)}</b></div>', unsafe_allow_html=True)
        st.markdown('<div class="ep-side-title">Periode cepat</div>', unsafe_allow_html=True)
        b1, b2, b3 = st.columns(3)
        b1.button("Maks", on_click=_set_period, args=(dmin, dmax), width="stretch", key="pre_all")
        b2.button("90 hr", on_click=_set_period, args=(max(dmin, dmax - pd.Timedelta(days=89)), dmax), width="stretch", key="pre_90")
        b3.button("30 hr", on_click=_set_period, args=(max(dmin, dmax - pd.Timedelta(days=29)), dmax), width="stretch", key="pre_30")
        st.markdown('<div class="ep-side-title">Filter</div>', unsafe_allow_html=True)
        st.session_state.setdefault("f_date", (dmin.date(), dmax.date()))
        st.session_state.setdefault("f_brand", [])
        st.session_state.setdefault("f_cat", [])
        rng = st.date_input("Periode", key="f_date", min_value=dmin.date(), max_value=dmax.date(), format="DD/MM/YYYY")
        brand_opts = df_all.groupby("brand")["total_value"].sum().sort_values(ascending=False).index.tolist()
        cat_opts = df_all.groupby("kategori")["total_value"].sum().sort_values(ascending=False).index.tolist()
        brands = st.multiselect("Brand", brand_opts, key="f_brand", placeholder="Semua brand")
        cats = st.multiselect("Kategori", cat_opts, key="f_cat", placeholder="Semua kategori")
        st.button("Reset semua filter", on_click=_reset, args=(dmin, dmax), width="stretch")

    if not (isinstance(rng, (tuple, list)) and len(rng) == 2):
        st.info("Pilih tanggal akhir pada filter Periode.")
        st.stop()
    start, end = pd.Timestamp(rng[0]), pd.Timestamp(rng[1])
    df = M.apply_filters(df_all, start, end, brands, cats)
    monthly = M.monthly_summary(df, start, end)
    st.session_state["_chips"] = [
        f"{date_label(start)} – {date_label(end)}",
        ", ".join(brands) if 0 < len(brands) <= 2 else (f"{len(brands)} brand" if brands else "Semua brand"),
        ", ".join(cats) if 0 < len(cats) <= 2 else (f"{len(cats)} kategori" if cats else "Semua kategori"),
    ]
    return Filters(start, end, brands, cats, df, monthly)


def require_data(f: Filters) -> None:
    if f.df.empty:
        st.warning("Tidak ada penjualan untuk kombinasi filter ini. Ubah periode, brand, atau kategori.")
        st.stop()
