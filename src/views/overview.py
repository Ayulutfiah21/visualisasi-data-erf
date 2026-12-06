"""Halaman 1 — Ringkasan Eksekutif."""
from .. import charts, metrics as M, ui
from ..utils import month_label, num, pct, rupiah

import streamlit as st

H1, H2 = 470, 330


def render(f: ui.Filters) -> None:
    ui.page_header("Ringkasan Eksekutif", "Kondisi penjualan pada filter aktif", "grid")
    k = M.kpis(f.df)
    g = M.last_full_growth(f.monthly)
    ui.kpi_row([
        ("Total penjualan", rupiah(k["revenue"]), None, None, "cash"),
        ("Pertumbuhan bulanan", pct(g["growth"], 1, True) if g else "n/a",
         f"{month_label(g['bulan'])[:3]} vs {month_label(g['prev'])}" if g else None,
         "Dua bulan penuh berurutan; bulan parsial dikecualikan.", "trend"),
        ("Rata-rata per transaksi", rupiah(k["avg_value"]), None, None, "receipt"),
        ("Unit terjual", num(k["units"]), None, None, "box"),
        ("Produk terjual", num(k["products"]), f"{num(k['brands'])} brand", None, "tag"),
    ])

    left, right = st.columns([1.75, 1], gap="medium")
    with left, ui.card("Tren penjualan bulanan", H1):
        ui.show(charts.monthly_bar(f.monthly, "revenue", ui.inner(H1)), "ov_trend")
    with right:
        daily = M.daily_series(f.df, f.start, f.end)
        lines = M.build_insights(f.df, f.monthly, daily, M.abc_analysis(f.df), partial_note=False)[:4]
        ui.insight_card(lines, "Temuan utama", H1)

    cat, br = M.share_table(f.df, "kategori"), M.share_table(f.df, "brand", top=5)
    top_p = f.df.groupby("nama_barang")["total_value"].sum().sort_values(ascending=False).head(5)
    c1, c2, c3 = st.columns(3, gap="medium")
    with c1, ui.card("Porsi kategori", H2):
        c4 = M.share_table(f.df, "kategori", top=4)
        ui.show(charts.donut(c4["kategori"], c4["revenue"], ui.inner(H2)), "ov_cat")
    with c2, ui.card("Brand teratas", H2):
        ui.show(charts.hbar(br["brand"], br["revenue"], ui.inner(H2), text=[pct(s, 0) for s in br["share"]]), "ov_brand")
    with c3, ui.card("Produk teratas", H2):
        ui.show(charts.hbar([p[:21] + ("…" if len(p) > 21 else "") for p in top_p.index], top_p.values, ui.inner(H2)), "ov_prod")
