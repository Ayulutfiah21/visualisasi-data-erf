"""Fungsi grafik Plotly. Setiap grafik menjawab satu pertanyaan bisnis (dicatat di docstring)."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from .config import COLORS as C, FONT, SERIES
from .utils import WEEKDAYS, month_label, num, pct, rupiah

MJT = 1e6  # sumbu uang dalam Rp juta


def _base(fig: go.Figure, height: int = 360, legend: bool = True) -> go.Figure:
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=28, b=8), separators=",.",
        font=dict(family=FONT, size=12, color=C["text"]),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        hoverlabel=dict(bgcolor="white", font=dict(family=FONT, size=12, color=C["text"])),
        showlegend=legend, legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0, bgcolor="rgba(0,0,0,0)"),
        bargap=0.28,
    )
    fig.update_xaxes(showgrid=False, linecolor=C["grid"], tickfont=dict(color=C["muted"]), automargin=True)
    fig.update_yaxes(gridcolor=C["grid"], zeroline=False, tickfont=dict(color=C["muted"]), automargin=True)
    return fig


def empty_fig(msg: str = "Tidak ada data untuk filter ini") -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=msg, showarrow=False, font=dict(size=14, color=C["muted"]))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return _base(fig, 240, legend=False)


METRICS = {
    "revenue": ("Penjualan", True), "units": ("Unit terjual", False),
    "lines": ("Jumlah transaksi", False), "avg_value": ("Rata-rata per transaksi", True),
}


def _fmt(metric: str, v: float) -> str:
    return rupiah(v) if METRICS[metric][1] else num(v)


def monthly_bar(monthly: pd.DataFrame, metric: str = "revenue", height: int = 380) -> go.Figure:
    """Bagaimana penjualan bergerak tiap bulan? Bulan parsial diarsir agar tidak disalahbaca sebagai penurunan."""
    if monthly.empty or monthly[metric].fillna(0).sum() == 0:
        return empty_fig()
    money = METRICS[metric][1]
    sc = MJT if money else 1.0
    full, part = monthly[~monthly["parsial"]], monthly[monthly["parsial"]]
    fig = go.Figure()
    if len(full):
        fig.add_bar(x=full["label"], y=full[metric] / sc, name="Bulan penuh", marker_color=C["actual"],
                    text=[_fmt(metric, v) for v in full[metric]], textposition="outside", cliponaxis=False,
                    customdata=np.stack([[_fmt(metric, v) for v in full[metric]],
                                         [pct(v, 1, True) for v in full["mom"]]], axis=-1),
                    hovertemplate="<b>%{x}</b><br>" + METRICS[metric][0] + ": %{customdata[0]}<br>"
                                  "Perubahan vs bulan lalu: %{customdata[1]}<extra></extra>")
    if len(part):
        fig.add_bar(x=part["label"], y=part[metric] / sc, name="Bulan parsial (belum lengkap)",
                    marker=dict(color="white", line=dict(color=C["actual_soft"], width=1.5),
                                pattern=dict(shape="/", fgcolor=C["actual_soft"], bgcolor="white")),
                    text=[_fmt(metric, v) for v in part[metric]], textposition="outside", cliponaxis=False,
                    customdata=np.stack([[_fmt(metric, v) for v in part[metric]],
                                         [f"{int(a)} dari {int(b)} hari" for a, b in zip(part["hari_data"], part["hari_bulan"])]], axis=-1),
                    hovertemplate="<b>%{x}</b> (parsial)<br>" + METRICS[metric][0] + ": %{customdata[0]}<br>"
                                  "Cakupan: %{customdata[1]}<extra></extra>")
    if len(full) >= 2:
        mean = full[metric].mean()
        fig.add_hline(y=mean / sc, line_dash="dot", line_color=C["muted"],
                      annotation_text=f"Rata-rata bulan penuh {_fmt(metric, mean)}", annotation_position="top left",
                      annotation_font=dict(size=11, color=C["muted"]))
    fig.update_xaxes(categoryorder="array", categoryarray=list(monthly["label"]))
    fig.update_yaxes(title_text="Rp juta" if money else None, tickformat=",.0f", rangemode="tozero")
    return _base(fig, height)


def trend_line(series: pd.Series, name: str, money: bool = True, height: int = 340, area: bool = True) -> go.Figure:
    """Tren harian/mingguan satu metrik; zoom & pan aktif."""
    if series.empty or series.sum() == 0:
        return empty_fig()
    sc = MJT if money else 1.0
    fig = go.Figure(go.Scatter(x=series.index, y=series.values / sc, mode="lines", name=name,
                               line=dict(color=C["actual"], width=2), fill="tozeroy" if area else None,
                               fillcolor="rgba(200,16,46,0.08)",
                               customdata=[rupiah(v) if money else num(v) for v in series.values],
                               hovertemplate="%{x|%d %b %Y}<br>" + name + ": %{customdata}<extra></extra>"))
    fig.update_yaxes(title_text="Rp juta" if money else None, tickformat=",.0f", rangemode="tozero")
    return _base(fig, height, legend=False)


def hbar(labels, values, height: int = 300, money: bool = True, color: str | None = None, text=None) -> go.Figure:
    """Peringkat: siapa/apa yang berkontribusi paling besar?"""
    if len(labels) == 0:
        return empty_fig()
    labels, values = list(labels)[::-1], list(values)[::-1]
    txt = (list(text)[::-1] if text is not None else [rupiah(v) if money else num(v) for v in values])
    fig = go.Figure(go.Bar(x=values, y=labels, orientation="h", marker_color=color or C["actual"],
                           text=txt, textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}<br>%{text}<extra></extra>"))
    fig.update_xaxes(visible=False, range=[0, max(values) * (1.9 if money else 1.3) if max(values) > 0 else 1])
    fig.update_yaxes(gridcolor="rgba(0,0,0,0)", automargin=True)
    return _base(fig, height, legend=False)


def stacked_by_month(df: pd.DataFrame, by: str, top: int = 6, as_share: bool = False, monthly: pd.DataFrame | None = None,
                     height: int = 380) -> go.Figure:
    """Bagaimana bauran kategori/brand berubah dari bulan ke bulan?"""
    if df.empty:
        return empty_fig()
    order = df.groupby(by)["total_value"].sum().sort_values(ascending=False).index.tolist()
    keep = order[:top]
    d = df.assign(_g=np.where(df[by].isin(keep), df[by], "Lainnya"))
    p = d.groupby(["bulan", "_g"])["total_value"].sum().unstack(fill_value=0.0)
    cols = [c for c in keep if c in p.columns] + (["Lainnya"] if "Lainnya" in p.columns else [])
    p = p[cols]
    if monthly is not None:
        p = p.reindex(monthly["bulan"], fill_value=0.0)
    labels = [month_label(i) for i in p.index]
    part = set(monthly.loc[monthly["parsial"], "label"]) if monthly is not None else set()
    tot = p.sum(axis=1).replace(0, np.nan)
    fig = go.Figure()
    for i, c in enumerate(cols):
        y = (p[c] / tot * 100) if as_share else p[c] / MJT
        fig.add_bar(x=labels, y=y, name=c, marker_color=SERIES[i % len(SERIES)] if c != "Lainnya" else C["actual_soft"],
                    customdata=[rupiah(v) for v in p[c]],
                    hovertemplate="<b>%{x}</b><br>" + c + ": %{customdata}" + ("<br>Porsi: %{y:.1f}%" if as_share else "") + "<extra></extra>")
    fig.update_layout(barmode="stack")
    fig.update_xaxes(categoryorder="array", categoryarray=labels,
                     ticktext=[f"{l} (parsial)" if l in part else l for l in labels], tickvals=labels)
    fig.update_yaxes(title_text="% dari penjualan bulan itu" if as_share else "Rp juta", tickformat=",.0f")
    return _base(fig, height)


def waterfall_change(cmp: pd.DataFrame, label_a: str, label_b: str, by: str = "kategori", height: int = 400) -> go.Figure:
    """Dari mana selisih penjualan dua bulan berasal?"""
    if cmp.empty:
        return empty_fig()
    top = cmp.reindex(cmp["delta"].abs().sort_values(ascending=False).index).head(6)
    rest = cmp.drop(top.index)
    names = [label_a] + top[by].tolist() + (["Lainnya"] if len(rest) else []) + [label_b]
    deltas = top["delta"].tolist() + ([rest["delta"].sum()] if len(rest) else [])
    a_total, b_total = cmp["a"].sum(), cmp["b"].sum()
    fig = go.Figure(go.Waterfall(
        x=names, measure=["absolute"] + ["relative"] * len(deltas) + ["total"],
        y=[a_total / MJT] + [d / MJT for d in deltas] + [b_total / MJT],
        text=[rupiah(a_total)] + [rupiah(d) if d < 0 else "+" + rupiah(d) for d in deltas] + [rupiah(b_total)],
        textposition="outside", connector=dict(line=dict(color=C["grid"])),
        increasing=dict(marker=dict(color=C["positive"])), decreasing=dict(marker=dict(color=C["negative"])),
        totals=dict(marker=dict(color=C["actual"])), cliponaxis=False,
        hovertemplate="%{x}<br>%{text}<extra></extra>"))
    fig.update_yaxes(title_text="Rp juta", tickformat=",.0f")
    return _base(fig, height, legend=False)


def weekday_heatmap(matrix: pd.DataFrame, height: int = 330) -> go.Figure:
    """Pada minggu dan hari apa penjualan menumpuk?"""
    if matrix.empty or matrix.to_numpy().sum() == 0:
        return empty_fig()
    cols = [pd.Timestamp(c).strftime("%d %b") for c in matrix.columns]
    fig = go.Figure(go.Heatmap(z=matrix.to_numpy() / MJT, x=cols, y=WEEKDAYS,
                               colorscale=[[0, "#FDF1F0"], [0.5, "#F0A5AD"], [1, C["actual"]]],
                               xgap=2, ygap=2, colorbar=dict(title="Rp juta", thickness=10),
                               hovertemplate="Pekan mulai %{x}<br>%{y}: Rp%{z:,.1f} juta<extra></extra>"))
    fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)")
    fig.update_xaxes(tickangle=-60, nticks=18)
    return _base(fig, height, legend=False)


def weekday_bar(profile: pd.DataFrame, height: int = 300) -> go.Figure:
    """Hari apa yang rata-rata paling kuat?"""
    p = profile.dropna()
    if p.empty:
        return empty_fig()
    best = p["rata_rata"].idxmax()
    fig = go.Figure(go.Bar(x=p["hari"], y=p["rata_rata"] / MJT,
                           marker_color=[C["actual"] if i == best else C["actual_soft"] for i in p.index],
                           text=[rupiah(v) for v in p["rata_rata"]], textposition="outside", cliponaxis=False,
                           hovertemplate="%{x}<br>Rata-rata per hari: %{text}<extra></extra>"))
    fig.update_yaxes(title_text="Rp juta per hari", tickformat=",.0f", rangemode="tozero")
    return _base(fig, height, legend=False)


def treemap(df: pd.DataFrame, height: int = 440) -> go.Figure:
    """Seberapa besar kontribusi tiap kategori, dan brand mana yang mengisinya?"""
    if df.empty:
        return empty_fig()
    t = df.groupby(["kategori", "brand"])["total_value"].sum().reset_index()
    t = t[t["total_value"] > 0]
    tot = t["total_value"].sum()
    ids, labels, parents, values = ["Semua"], ["Semua"], [""], [tot]
    for cat, g in t.groupby("kategori"):
        ids.append(f"c|{cat}"); labels.append(cat); parents.append("Semua"); values.append(g["total_value"].sum())
    for _, r in t.iterrows():
        ids.append(f"b|{r['kategori']}|{r['brand']}"); labels.append(r["brand"])
        parents.append(f"c|{r['kategori']}"); values.append(r["total_value"])
    fig = go.Figure(go.Treemap(
        ids=ids, labels=labels, parents=parents, values=values, branchvalues="total",
                texttemplate="<b>%{label}</b><br>%{percentRoot:.1%}", textfont=dict(family=FONT, color="white"),
        hovertemplate="%{label}<br>%{value:,.0f} (%{percentRoot:.1%} dari total)<extra></extra>",
        root_color="rgba(0,0,0,0)"))
    blues = ["#C8102E", "#1F2A44", "#8C1C2B", "#5B6B8C", "#D9534F", "#9AA3B2", "#E4747F"]
    cat_ids = sorted([x for x in ids if x.startswith("c|")], key=lambda i: -values[ids.index(i)])
    shade = {i: blues[k % len(blues)] for k, i in enumerate(cat_ids)}
    cols = ["rgba(0,0,0,0)"]
    for i, p in zip(ids[1:], parents[1:]):
        cols.append(shade[i] if i.startswith("c|") else shade[p])
    fig.update_traces(marker=dict(colors=cols, line=dict(width=1.5, color="white")))
    return _base(fig, height, legend=False)


def pareto_curve(abc: pd.DataFrame, height: int = 360) -> go.Figure:
    """Seberapa terkonsentrasi penjualan pada sedikit produk? (analisis ABC)"""
    if abc.empty:
        return empty_fig()
    n = len(abc)
    x = np.arange(1, n + 1) / n * 100
    fig = go.Figure(go.Scatter(x=np.r_[0, x], y=np.r_[0, abc["cum_share"] * 100], mode="lines", name="Kumulatif penjualan",
                               line=dict(color=C["actual"], width=2.5), fill="tozeroy", fillcolor="rgba(200,16,46,0.08)",
                               hovertemplate="%{x:.1f}% produk teratas → %{y:.1f}% penjualan<extra></extra>"))
    for k, col in (("A", C["actual"]), ("B", C["actual_soft"])):
        cnt = int((abc["kelas"] == k).sum())
        upto = int(abc["kelas"].isin(list("ABC"[: "ABC".index(k) + 1])).sum())
        if cnt:
            xx = upto / n * 100
            yy = abc.loc[abc["kelas"] == k, "cum_share"].iloc[-1] * 100
            fig.add_scatter(x=[xx], y=[yy], mode="markers+text", marker=dict(size=10, color=col, line=dict(color="white", width=1.5)),
                            showlegend=False, text=[f"{ {'A': 'Andalan', 'B': '+ Pendukung'}[k]}: {num(cnt)} produk → {yy:.0f}% penjualan"],
                            textposition="bottom right", hoverinfo="skip")
    fig.update_xaxes(title_text="% produk (urut dari penjualan terbesar)", ticksuffix="%", range=[0, 100])
    fig.update_yaxes(title_text="% kumulatif penjualan", ticksuffix="%", range=[0, 102])
    return _base(fig, height, legend=False)


def product_lines(df: pd.DataFrame, products: list[str], monthly: pd.DataFrame, height: int = 340) -> go.Figure:
    """Bagaimana produk-produk pilihan dibandingkan dari bulan ke bulan?"""
    if not products or df.empty:
        return empty_fig("Pilih minimal satu produk")
    fig = go.Figure()
    labels = list(monthly["label"])
    for i, p in enumerate(products):
        s = df[df["nama_barang"] == p].groupby("bulan")["total_value"].sum().reindex(monthly["bulan"], fill_value=0.0)
        fig.add_scatter(x=labels, y=s.values / MJT, mode="lines+markers", name=p[:38] + ("…" if len(p) > 38 else ""),
                        line=dict(color=SERIES[i % len(SERIES)], width=2), customdata=[rupiah(v) for v in s.values],
                        hovertemplate=p + "<br>%{x}: %{customdata}<extra></extra>")
    fig.update_xaxes(categoryorder="array", categoryarray=labels)
    fig.update_yaxes(title_text="Rp juta", tickformat=",.0f", rangemode="tozero")
    return _base(fig, height)


def anomaly_chart(daily: pd.Series, anomalies: pd.DataFrame, height: int = 340) -> go.Figure:
    """Hari mana yang menyimpang jauh dari pola normal?"""
    if daily.empty or daily.sum() == 0:
        return empty_fig()
    fig = trend_line(daily, "Penjualan harian", height=height, area=False)
    fig.update_layout(showlegend=True)
    if len(anomalies):
        fig.add_scatter(x=anomalies["tanggal"], y=anomalies["revenue"] / MJT, mode="markers", name="Lonjakan",
                        marker=dict(size=10, color=C["forecast"], line=dict(color="white", width=1.5)),
                        customdata=[rupiah(v) for v in anomalies["revenue"]],
                        hovertemplate="%{x|%d %b %Y}<br>%{customdata}<extra>Lonjakan</extra>")
    return fig


def attach_ratio_line(monthly_ratio: pd.DataFrame, height: int = 300) -> go.Figure:
    """Seberapa besar nilai aksesori dibanding nilai perangkat tiap bulan?"""
    if monthly_ratio.empty:
        return empty_fig()
    fig = go.Figure(go.Scatter(x=monthly_ratio["label"], y=monthly_ratio["ratio"] * 100, mode="lines+markers+text",
                               line=dict(color=C["scenario"], width=2.5), text=[pct(v, 1) for v in monthly_ratio["ratio"]],
                               textposition="top center", hovertemplate="%{x}: %{y:.1f}% dari nilai Device<extra></extra>"))
    fig.update_xaxes(categoryorder="array", categoryarray=list(monthly_ratio["label"]))
    fig.update_yaxes(title_text="% terhadap penjualan Device", ticksuffix="%", rangemode="tozero")
    return _base(fig, height, legend=False)


# ---------------------------------------------------------------- proyeksi & simulasi
def forecast_chart(hist: pd.DataFrame, proj: pd.DataFrame, scen: dict, user_series: np.ndarray,
                   target_series: np.ndarray, height: int = 440) -> go.Figure:
    """Bagaimana realisasi, proyeksi dasar, rentang skenario, skenario pengguna, dan target berhubungan?"""
    hx = list(hist["label"])
    px_ = [month_label(m) for m in proj["bulan"]]
    fig = go.Figure()
    fig.add_scatter(x=hx, y=hist["revenue"] / MJT, mode="lines+markers", name="Realisasi (bulan penuh)",
                    line=dict(color=C["actual"], width=3), marker=dict(size=7),
                    customdata=[rupiah(v) for v in hist["revenue"]], hovertemplate="%{x}<br>Realisasi: %{customdata}<extra></extra>")
    fig.add_scatter(x=px_ + px_[::-1], y=list(scen["optimistic"] / MJT) + list((scen["conservative"] / MJT)[::-1]),
                    mode="lines", fill="toself", fillcolor="rgba(242,169,0,0.16)", line=dict(width=0), hoverinfo="skip",
                    name="Rentang Conservative–Optimistic")
    fig.add_scatter(x=px_, y=user_series / MJT, mode="lines+markers", name="Skenario Anda",
                    line=dict(color=C["scenario"], width=3), marker=dict(size=8),
                    customdata=[rupiah(v) for v in user_series], hovertemplate="%{x}<br>Skenario Anda: %{customdata}<extra></extra>")
    fig.add_scatter(x=px_, y=proj["baseline"] / MJT, mode="lines+markers", name="Proyeksi dasar",
                    line=dict(color=C["forecast"], width=2.5, dash="dash"),
                    customdata=[rupiah(v) for v in proj["baseline"]], hovertemplate="%{x}<br>Proyeksi dasar: %{customdata}<extra></extra>")
    fig.add_scatter(x=px_, y=target_series / MJT, mode="lines", name="Target",
                    line=dict(color=C["target"], width=2, dash="dot"),
                    customdata=[rupiah(v) for v in target_series], hovertemplate="%{x}<br>Target: %{customdata}<extra></extra>")
    fig.update_xaxes(categoryorder="array", categoryarray=hx + px_)
    fig.update_yaxes(title_text="Rp juta per bulan", tickformat=",.0f", rangemode="tozero")
    return _base(fig, height)


def scenario_bars(items: list[tuple[str, float, str]], height: int = 330) -> go.Figure:
    """Total sepanjang horizon: skenario mana yang mencapai target?"""
    names = [i[0] for i in items][::-1]
    vals = [i[1] for i in items][::-1]
    cols = [i[2] for i in items][::-1]
    fig = go.Figure(go.Bar(x=[v / MJT for v in vals], y=names, orientation="h", marker_color=cols,
                           text=[rupiah(v) for v in vals], textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}: %{text}<extra></extra>"))
    fig.update_xaxes(visible=False, range=[0, max(vals) / MJT * 1.25])
    fig.update_yaxes(gridcolor="rgba(0,0,0,0)")
    return _base(fig, height, legend=False)


def lever_chart(req: pd.DataFrame, rise: dict[str, float], height: int = 330) -> go.Figure:
    """Jika hanya satu tuas yang digerakkan, berapa kenaikan yang dibutuhkan — dan seberapa realistis dibanding sejarah?"""
    r = req.copy().sort_values("perlu_naik")
    cap = 200.0
    fig = go.Figure(go.Bar(x=[min(v * 100, cap) for v in r["perlu_naik"]], y=r["tuas"], orientation="h",
                           name="Kenaikan yang dibutuhkan", marker_color=C["scenario"],
                           text=[pct(v, 1) + (" ▸" if v * 100 > cap else "") for v in r["perlu_naik"]],
                           textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}: perlu naik %{text}<extra></extra>"))
    hist = [rise.get(t) for t in r["tuas"]]
    if any(h is not None and not pd.isna(h) for h in hist):
        fig.add_scatter(x=[h * 100 if h is not None and not pd.isna(h) else None for h in hist], y=r["tuas"], mode="markers",
                        name="Kenaikan bulanan terbesar di data", marker=dict(symbol="diamond", size=11, color=C["forecast"],
                                                                             line=dict(color="white", width=1)),
                        hovertemplate="%{y}: kenaikan bulanan terbesar %{x:.0f}%<extra></extra>")
    fig.update_xaxes(ticksuffix="%", range=[0, cap * 1.45])
    fig.update_yaxes(gridcolor="rgba(0,0,0,0)", automargin=True)
    return _base(fig, height)


def sensitivity_chart(sens: pd.DataFrame, height: int = 320) -> go.Figure:
    """Tuas mana yang paling berpengaruh terhadap total penjualan jika dinaikkan 10%?"""
    s = sens.sort_values("dampak")
    fig = go.Figure(go.Bar(x=s["dampak"] * 100, y=s["tuas"], orientation="h", marker_color=C["actual"],
                           text=[pct(v, 2, True) for v in s["dampak"]], textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}: %{text} total penjualan<extra></extra>"))
    fig.update_xaxes(ticksuffix="%", range=[0, max(s["dampak"].max() * 100 * 1.3, 1)])
    fig.update_yaxes(gridcolor="rgba(0,0,0,0)", automargin=True)
    return _base(fig, height, legend=False)


def donut(labels, values, height: int = 340) -> go.Figure:
    """Seberapa besar porsi tiap kategori terhadap total?"""
    labels, values = list(labels), list(values)
    if not labels or sum(values) <= 0:
        return empty_fig()
    tot = float(sum(values))
    fig = go.Figure(go.Pie(
        labels=labels, values=values, hole=0.6, sort=False, direction="clockwise",
        marker=dict(colors=SERIES[: len(labels)], line=dict(color="white", width=2)),
        text=[pct(v / tot, 0) if v / tot >= 0.04 else "" for v in values], textinfo="text",
        textfont=dict(color="white", size=12, family=FONT), insidetextorientation="horizontal",
        customdata=[rupiah(v) for v in values], hovertemplate="%{label}<br>%{customdata} (%{percent})<extra></extra>"))
    fig.add_annotation(text=f"<b>{rupiah(tot)}</b>", showarrow=False, font=dict(size=12, color=C["text"]))
    _base(fig, height, legend=True)
    fig.update_layout(legend=dict(orientation="v", x=1.0, y=0.5, xanchor="left", yanchor="middle"))
    return fig
