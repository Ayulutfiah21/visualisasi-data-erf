"""Halaman 1 — Ringkasan Eksekutif: kondisi bisnis dalam satu layar."""
import streamlit as st

from .. import charts, metrics as M, ui
from ..utils import month_label, num, pct, rupiah


def render(f: ui.Filters) -> None:
    ui.page_header("Ringkasan Eksekutif",
                   "Kondisi penjualan pada periode dan filter yang dipilih. Bulan yang datanya belum lengkap "
                   "ditandai agar tidak terbaca sebagai penurunan.")
    k = M.kpis(f.df)
    g = M.last_full_growth(f.monthly)
    ui.kpi_row([
        ("Total penjualan", rupiah(k["revenue"]), None, "Jumlah nilai penjualan pada filter aktif."),
        ("Pertumbuhan bulanan", pct(g["growth"], 1, True) if g else "n/a",
         f"{month_label(g['bulan'])} vs {month_label(g['prev'])}" if g else None,
         "Hanya membandingkan dua bulan penuh yang berurutan; bulan parsial dikecualikan."),
        ("Rata-rata per transaksi", rupiah(k["avg_value"]), None, "Total penjualan ÷ jumlah baris penjualan."),
        ("Unit terjual", num(k["units"]), None, None),
        ("Produk terjual", num(k["products"]), f"{num(k['brands'])} brand", "Jumlah nama produk unik."),
    ])

    left, right = st.columns([1.75, 1], gap="large")
    with left:
        st.subheader("Tren penjualan bulanan")
        ui.show(charts.monthly_bar(f.monthly, "revenue"), "ov_trend")
    with right:
        st.subheader("Temuan utama")
        abc = M.abc_analysis(f.df)
        daily = M.daily_series(f.df, f.start, f.end)
        ui.insight_card(M.build_insights(f.df, f.monthly, daily, abc))

    st.subheader("Siapa penyumbang penjualan?")
    c1, c2, c3 = st.columns(3, gap="large")
    cat, br = M.share_table(f.df, "kategori"), M.share_table(f.df, "brand", top=5)
    top_p = f.df.groupby("nama_barang")["total_value"].sum().sort_values(ascending=False).head(5)
    with c1:
        st.caption("Kategori")
        ui.show(charts.hbar(cat["kategori"].head(6), cat["revenue"].head(6), 280,
                            text=[f"{pct(s, 0)}" for s in cat["share"].head(6)]), "ov_cat")
    with c2:
        st.caption("Brand teratas")
        ui.show(charts.hbar(br["brand"], br["revenue"], 280, text=[f"{pct(s, 0)}" for s in br["share"]]), "ov_brand")
    with c3:
        st.caption("Produk teratas")
        ui.show(charts.hbar([p[:30] + ("…" if len(p) > 30 else "") for p in top_p.index], top_p.values, 280), "ov_prod")
