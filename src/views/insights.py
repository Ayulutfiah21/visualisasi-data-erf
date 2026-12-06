"""Halaman 4 — Wawasan Bisnis (visual-first)."""
import pandas as pd
import streamlit as st

from .. import charts, metrics as M, ui
from ..data import load_rules
from ..utils import pct


def _attention(f: ui.Filters, abc: pd.DataFrame) -> list[str]:
    out = []
    cat, br = M.share_table(f.df, "kategori"), M.share_table(f.df, "brand")
    if len(cat) and cat.loc[0, "share"] >= 0.6:
        out.append(f"**Bergantung pada satu kategori:** {cat.loc[0, 'kategori']} = {pct(cat.loc[0, 'share'], 0)} penjualan.")
    if len(br) and br.loc[0, "share"] >= 0.3:
        out.append(f"**Bergantung pada satu brand:** {br.loc[0, 'brand']} = {pct(br.loc[0, 'share'], 0)} penjualan.")
    full = f.monthly[~f.monthly["parsial"] & (f.monthly["revenue"] > 0)]
    if len(full) >= 3:
        cv = full["revenue"].std(ddof=1) / full["revenue"].mean()
        if cv >= 0.2:
            out.append(f"**Penjualan naik-turun cukup tajam:** rata-rata menyimpang sekitar {pct(cv, 0)} tiap bulan.")
        for _, r in full[full["mom"] <= -0.2].iterrows():
            out.append(f"**Penurunan tajam:** {r['label']} turun {pct(abs(r['mom']), 0)} dari bulan sebelumnya.")
    if len(abc):
        out.append(f"**Banyak produk berkontribusi kecil:** {pct((abc['kelas'] == 'C').mean(), 0)} produk hanya menyumbang 5% penjualan.")
    return out[:5]


def _short(items: str, n: int = 34) -> str:
    first = items.split(",")[0].strip()
    return first[:n].rstrip() + ("…" if len(first) > n else "")


def _pair_list(rules: pd.DataFrame, n_basket: int | None, top: int = 6) -> list[tuple[str, str, str]]:
    r = rules[rules["execution_priority"] == "Prioritas Tinggi"].copy()
    if r.empty:
        r = rules.copy()
    r["_key"] = [frozenset(a.split(", ") + c.split(", ")) for a, c in zip(r["antecedents"], r["consequents"])]
    r = r.sort_values(["business_score", "lift"], ascending=False).drop_duplicates("_key").head(top)
    out = []
    for a, c, sup in zip(r["antecedents"], r["consequents"], r["support"]):
        note = f"terjual bersamaan pada {int(round(sup * n_basket))} hari" if n_basket else "sering terjual bersamaan"
        out.append((_short(a), _short(c), note))
    return out


def _render_pairs(title: str, rules: pd.DataFrame, n_basket: int | None, height: int) -> None:
    with ui.card(title, height):
        for i, (a, c, note) in enumerate(_pair_list(rules, n_basket, 4), 1):
            st.markdown(f"**{i}.** {a} **+** {c}  \n:gray[{note}]")


def render(f: ui.Filters) -> None:
    ui.page_header("Wawasan Bisnis", "Temuan penting dan peluang yang bisa ditindaklanjuti", "bulb")
    abc = M.abc_analysis(f.df)
    daily = M.daily_series(f.df, f.start, f.end)
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        ui.insight_card(M.build_insights(f.df, f.monthly, daily, abc, partial_note=False)[:5], "Temuan penting", 430)
    with c2:
        ui.insight_card(_attention(f, abc), "Perlu perhatian", 430)
    with ui.card("Lonjakan penjualan harian", 420):
        ui.show(charts.anomaly_chart(daily, M.detect_anomalies(daily), ui.inner(420)), "ins_anom")

    try:
        bundling, cross, n_basket = load_rules()
    except Exception:
        return
    b1, b2 = st.columns(2, gap="medium")
    with b1:
        _render_pairs("Paket bundling yang disarankan", bundling, n_basket, 440)
    with b2:
        _render_pairs("Peluang cross-selling", cross, n_basket, 440)
