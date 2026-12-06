"""Halaman 2 — Kinerja Penjualan: tren, perbandingan periode, pola hari."""
import pandas as pd
import streamlit as st

from .. import charts, metrics as M, ui
from ..utils import month_label, num, pct, rupiah

METRIC_NAMES = {"Penjualan": "revenue", "Unit terjual": "units", "Jumlah transaksi": "lines",
                "Rata-rata per transaksi": "avg_value"}


def _trend_tab(f: ui.Filters) -> None:
    c1, c2 = st.columns([1, 1])
    metric_label = c1.selectbox("Metrik", list(METRIC_NAMES), key="perf_metric")
    gran = c2.radio("Rincian waktu", ["Bulanan", "Mingguan", "Harian"], horizontal=True, key="perf_gran")
    metric = METRIC_NAMES[metric_label]
    if gran == "Bulanan":
        ev = ui.show(charts.monthly_bar(f.monthly, metric), "perf_month_bar", on_select="rerun", selection_mode="points")
        st.caption("Klik sebuah batang atau pilih bulan di bawah untuk melihat rinciannya. Zoom dan geser tersedia pada tampilan Mingguan dan Harian.")
        clicked = None
        try:
            pts = ev.selection.points if ev and ev.selection else []
            clicked = pts[0]["x"] if pts else None
        except Exception:
            clicked = None
        labels = list(f.monthly["label"])
        full_idx = [i for i, ok in enumerate(~f.monthly["parsial"]) if ok]
        default = labels.index(clicked) if clicked in labels else (full_idx[-1] if full_idx else max(len(labels) - 1, 0))
        sel = st.selectbox("Rincian bulan", labels, index=default, key=f"perf_drill_{clicked}")
        _drill(f, f.monthly.loc[f.monthly["label"] == sel].iloc[0])
    else:
        d = f.df.copy()
        if gran == "Mingguan":
            d["_p"] = d["tanggal_order"].dt.to_period("W-SUN").dt.start_time
            st.caption("Pekan dimulai hari Senin; pekan pertama/terakhir pada rentang bisa belum lengkap.")
        else:
            d["_p"] = d["tanggal_order"]
        s = d.groupby("_p").agg(revenue=("total_value", "sum"), units=("quantity", "sum"), lines=("total_value", "size"))
        s["avg_value"] = s["revenue"] / s["lines"]
        ui.show(charts.trend_line(s[metric], metric_label, money=metric in ("revenue", "avg_value"), area=metric != "avg_value"),
                f"perf_trend_{gran}")


def _drill(f: ui.Filters, row: pd.Series) -> None:
    d = f.df[f.df["bulan"] == row["bulan"]]
    st.markdown(f"**Rincian {row['label']}**" + (" (parsial)" if row["parsial"] else ""))
    if d.empty:
        st.info("Tidak ada penjualan pada bulan ini untuk filter aktif.")
        return
    k = M.kpis(d)
    ui.kpi_row([("Penjualan", rupiah(k["revenue"])), ("Transaksi", num(k["lines"])),
                ("Unit", num(k["units"])), ("Rata-rata per transaksi", rupiah(k["avg_value"]))])
    c1, c2 = st.columns(2, gap="large")
    cat, br = M.share_table(d, "kategori"), M.share_table(d, "brand", top=6)
    with c1:
        st.caption("Kategori")
        ui.show(charts.hbar(cat["kategori"].head(6), cat["revenue"].head(6), 260, text=[pct(s, 0) for s in cat["share"].head(6)]), "drill_cat")
    with c2:
        st.caption("Brand")
        ui.show(charts.hbar(br["brand"], br["revenue"], 260, text=[pct(s, 0) for s in br["share"]]), "drill_brand")


def _compare_tab(f: ui.Filters) -> None:
    labels = list(f.monthly["label"])
    if len(labels) < 2:
        st.info("Perluas periode hingga minimal dua bulan untuk membandingkan.")
        return
    c1, c2, c3 = st.columns([1, 1, 1])
    a = c1.selectbox("Periode pembanding (A)", labels, index=max(len(labels) - 3, 0), key="cmp_a")
    b = c2.selectbox("Periode dibandingkan (B)", labels, index=max(len(labels) - 2, 0), key="cmp_b")
    by = c3.radio("Dipecah menurut", ["kategori", "brand"], horizontal=True, key="cmp_by")
    ra, rb = f.monthly.loc[f.monthly["label"] == a].iloc[0], f.monthly.loc[f.monthly["label"] == b].iloc[0]
    if a == b:
        st.info("Pilih dua bulan yang berbeda.")
        return
    if ra["parsial"] or rb["parsial"]:
        st.warning("Salah satu bulan belum lengkap datanya, jadi selisih penjualan belum mencerminkan kinerja sebenarnya. "
                   "Bandingkan per hari-aktif atau pilih bulan penuh.")
    delta = rb["revenue"] - ra["revenue"]
    ui.kpi_row([
        (f"Penjualan {a}", rupiah(ra["revenue"])), (f"Penjualan {b}", rupiah(rb["revenue"])),
        ("Selisih", rupiah(delta), pct(delta / ra["revenue"], 1, True) if ra["revenue"] else None),
        ("Transaksi", num(rb["lines"]), (f"{int(rb['lines'] - ra['lines']):+,}".replace(",", ".") if rb["lines"] != ra["lines"] else "tidak berubah")),
        ("Rata-rata per transaksi", rupiah(rb["avg_value"]),
         pct(rb["avg_value"] / ra["avg_value"] - 1, 1, True) if ra["avg_value"] and not pd.isna(ra["avg_value"]) else None),
    ])
    st.subheader(f"Dari mana selisih {a} → {b}?")
    cmp = M.period_compare(f.df, ra["bulan"], rb["bulan"], by)
    ui.show(charts.waterfall_change(cmp, a, b, by), "cmp_waterfall")


def _pattern_tab(f: ui.Filters) -> None:
    daily = M.daily_series(f.df, f.start, f.end)
    st.subheader("Pola pekan dan hari")
    ui.show(charts.weekday_heatmap(M.week_weekday_matrix(daily)), "pat_heat")
    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.caption("Rata-rata penjualan per hari dalam pekan")
        ui.show(charts.weekday_bar(M.weekday_profile(daily)), "pat_wd")
    with c2:
        st.caption("Bauran kategori per bulan")
        as_share = st.toggle("Tampilkan sebagai persentase", value=True, key="pat_share")
        ui.show(charts.stacked_by_month(f.df, "kategori", 5, as_share, f.monthly, 330), "pat_stack")


def render(f: ui.Filters) -> None:
    ui.page_header("Kinerja Penjualan", "Telusuri tren, bandingkan dua periode, dan temukan pola harian.")
    t1, t2, t3 = st.tabs(["Tren", "Bandingkan periode", "Pola hari & bauran"])
    with t1:
        _trend_tab(f)
    with t2:
        _compare_tab(f)
    with t3:
        _pattern_tab(f)
    full = f.monthly[~f.monthly["parsial"] & (f.monthly["revenue"] > 0)]
    if len(full) >= 2:
        st.divider()
        c1, c2 = st.columns(2)
        b, w = full.loc[full["revenue"].idxmax()], full.loc[full["revenue"].idxmin()]
        c1.metric("Bulan penuh terbaik", b["label"], rupiah(b["revenue"]), delta_arrow="off", delta_color="off", border=True)
        c2.metric("Bulan penuh terendah", w["label"], rupiah(w["revenue"]), delta_arrow="off", delta_color="off", border=True)
