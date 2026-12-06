"""Halaman 2 — Kinerja Penjualan."""
import pandas as pd
import streamlit as st

from .. import charts, metrics as M, ui
from ..utils import num, pct, rupiah

METRIC_NAMES = {"Penjualan": "revenue", "Unit terjual": "units", "Jumlah transaksi": "lines",
                "Rata-rata per transaksi": "avg_value"}
H = 440


def _trend_tab(f: ui.Filters) -> None:
    c1, c2 = st.columns([1.6, 1])
    metric_label = c1.segmented_control("Metrik", list(METRIC_NAMES), default="Penjualan", key="perf_metric") or "Penjualan"
    gran = c2.segmented_control("Rincian waktu", ["Bulanan", "Mingguan", "Harian"], default="Bulanan", key="perf_gran") or "Bulanan"
    metric = METRIC_NAMES[metric_label]
    with ui.card(f"{metric_label} — {gran.lower()}", H):
        if gran == "Bulanan":
            ev = ui.show(charts.monthly_bar(f.monthly, metric, ui.inner(H)), "perf_month_bar",
                         on_select="rerun", selection_mode="points")
        else:
            d = f.df.copy()
            d["_p"] = d["tanggal_order"].dt.to_period("W-SUN").dt.start_time if gran == "Mingguan" else d["tanggal_order"]
            s = d.groupby("_p").agg(revenue=("total_value", "sum"), units=("quantity", "sum"), lines=("total_value", "size"))
            s["avg_value"] = s["revenue"] / s["lines"]
            ui.show(charts.trend_line(s[metric], metric_label, money=metric in ("revenue", "avg_value"),
                                      height=ui.inner(H), area=metric != "avg_value"), f"perf_trend_{gran}")
            return
    clicked = None
    try:
        pts = ev.selection.points if ev and ev.selection else []
        clicked = pts[0]["x"] if pts else None
    except Exception:
        pass
    labels = list(f.monthly["label"])
    full_idx = [i for i, ok in enumerate(~f.monthly["parsial"]) if ok]
    default = labels.index(clicked) if clicked in labels else (full_idx[-1] if full_idx else max(len(labels) - 1, 0))
    sel = st.selectbox("Rincian bulan (atau klik batang)", labels, index=default, key=f"perf_drill_{clicked}")
    _drill(f, f.monthly.loc[f.monthly["label"] == sel].iloc[0])


def _drill(f: ui.Filters, row: pd.Series) -> None:
    d = f.df[f.df["bulan"] == row["bulan"]]
    if d.empty:
        st.info("Tidak ada penjualan pada bulan ini.")
        return
    k = M.kpis(d)
    ui.kpi_row([("Penjualan", rupiah(k["revenue"]), "parsial" if row["parsial"] else None), ("Transaksi", num(k["lines"])),
                ("Unit", num(k["units"])), ("Rata-rata per transaksi", rupiah(k["avg_value"]))], height=124)
    cat, br = M.share_table(d, "kategori"), M.share_table(d, "brand", top=6)
    c1, c2 = st.columns(2, gap="medium")
    with c1, ui.card("Kategori", 330):
        ui.show(charts.hbar(cat["kategori"].head(6), cat["revenue"].head(6), ui.inner(330), text=[pct(s, 0) for s in cat["share"].head(6)]), "drill_cat")
    with c2, ui.card("Brand", 330):
        ui.show(charts.hbar(br["brand"], br["revenue"], ui.inner(330), text=[pct(s, 0) for s in br["share"]]), "drill_brand")


def _compare_tab(f: ui.Filters) -> None:
    labels = list(f.monthly["label"])
    if len(labels) < 2:
        st.info("Perluas periode hingga minimal dua bulan.")
        return
    c1, c2, c3 = st.columns(3)
    a = c1.selectbox("Periode A", labels, index=max(len(labels) - 3, 0), key="cmp_a")
    b = c2.selectbox("Periode B", labels, index=max(len(labels) - 2, 0), key="cmp_b")
    by = c3.segmented_control("Dipecah menurut", ["kategori", "brand"], default="kategori", key="cmp_by") or "kategori"
    if a == b:
        st.info("Pilih dua bulan yang berbeda.")
        return
    ra, rb = f.monthly.loc[f.monthly["label"] == a].iloc[0], f.monthly.loc[f.monthly["label"] == b].iloc[0]
    if ra["parsial"] or rb["parsial"]:
        st.warning("Salah satu bulan belum lengkap datanya; pilih bulan penuh agar selisih adil.")
    delta = rb["revenue"] - ra["revenue"]
    dl = rb["lines"] - ra["lines"]
    ui.kpi_row([
        (f"Penjualan {a}", rupiah(ra["revenue"])), (f"Penjualan {b}", rupiah(rb["revenue"])),
        ("Selisih", rupiah(delta), pct(delta / ra["revenue"], 1, True) if ra["revenue"] else None),
        ("Transaksi", num(rb["lines"]), f"{int(dl):+,}".replace(",", ".") if dl else None),
        ("Rata-rata per transaksi", rupiah(rb["avg_value"]),
         pct(rb["avg_value"] / ra["avg_value"] - 1, 1, True) if ra["avg_value"] and not pd.isna(ra["avg_value"]) else None),
    ])
    with ui.card(f"Sumber selisih {a} → {b}", 460):
        ui.show(charts.waterfall_change(M.period_compare(f.df, ra["bulan"], rb["bulan"], by), a, b, by, ui.inner(460)), "cmp_waterfall")


def _pattern_tab(f: ui.Filters) -> None:
    daily = M.daily_series(f.df, f.start, f.end)
    with ui.card("Penjualan per pekan dan hari", 400):
        ui.show(charts.weekday_heatmap(M.week_weekday_matrix(daily), ui.inner(400)), "pat_heat")
    c1, c2 = st.columns(2, gap="medium")
    with c1, ui.card("Rata-rata per hari dalam pekan", 400):
        ui.show(charts.weekday_bar(M.weekday_profile(daily), ui.inner(400)), "pat_wd")
    with c2, ui.card("Bauran kategori per bulan", 400):
        as_share = st.toggle("Persentase", value=True, key="pat_share")
        ui.show(charts.stacked_by_month(f.df, "kategori", 5, as_share, f.monthly, ui.inner(400) - 40), "pat_stack")


def render(f: ui.Filters) -> None:
    ui.page_header("Kinerja Penjualan", "Tren, perbandingan periode, dan pola hari", "bars")
    t1, t2, t3 = st.tabs(["Tren", "Bandingkan periode", "Pola hari & bauran"])
    with t1:
        _trend_tab(f)
    with t2:
        _compare_tab(f)
    with t3:
        _pattern_tab(f)
