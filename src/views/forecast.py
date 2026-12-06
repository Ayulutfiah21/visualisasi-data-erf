"""Halaman 5 — Proyeksi & Simulasi (what-if). Hasil = perhitungan berbasis asumsi, bukan prediksi model."""
import math
from dataclasses import replace

import pandas as pd
import streamlit as st

from .. import charts, simulation as S, ui
from ..config import COLORS as C
from ..data import load_legacy_forecast, load_transactions
from ..utils import month_label, pct, rupiah

DEFAULT = S.SimParams(method="ds")


def _init_state(cur: S.SimParams) -> None:
    for k, v in (("sim_horizon", cur.horizon), ("sim_target", int(round(cur.target_pct * 100))),
                 ("sim_lines", int(round(cur.d_lines * 100))), ("sim_avg", int(round(cur.d_avg * 100)))):
        st.session_state.setdefault(k, v)


def _apply_levers(d_lines: int, d_avg: int) -> None:
    """Callback tombol skenario cepat: isi slider dan langsung terapkan ke simulasi."""
    st.session_state["sim_lines"], st.session_state["sim_avg"] = d_lines, d_avg
    cur = st.session_state.get("sim_params", DEFAULT)
    st.session_state["sim_params"] = replace(cur, d_lines=d_lines / 100, d_avg=d_avg / 100,
                                             target_pct=st.session_state.get("sim_target", 15) / 100)


def _balanced() -> None:
    t = st.session_state.get("sim_target", 15) / 100
    x = math.ceil(((1 + t) ** 0.5 - 1) * 100)  # transaksi dan nilai per transaksi naik sama besar
    _apply_levers(x, x)


def _form(mix: pd.Series, cur: S.SimParams, method: str) -> S.SimParams | None:
    _init_state(cur)
    q1, q2, _ = st.columns([1, 1.4, 2])
    q1.button("Reset asumsi", on_click=_apply_levers, args=(0, 0), width="stretch", icon=":material/restart_alt:")
    q2.button("Capai target secara seimbang", on_click=_balanced, width="stretch", icon=":material/auto_fix_high:")
    with st.form("sim_form"):
        c1, c3 = st.columns(2)
        horizon = c1.slider("Periode proyeksi (bulan)", 1, 6, key="sim_horizon")
        target = c3.slider("Target pertumbuhan (%)", 0, 50, key="sim_target")
        d1, d2 = st.columns(2)
        d_lines = d1.slider("Perubahan jumlah transaksi (%)", -30, 60, key="sim_lines")
        d_avg = d2.slider("Perubahan nilai per transaksi (%)", -30, 60, key="sim_avg")
        cat_changes: dict[str, float] = {}
        with st.expander("Pertumbuhan per kategori"):
            cols = st.columns(3)
            for i, (c, sh) in enumerate(mix.head(6).items()):
                st.session_state.setdefault(f"sim_cat_{c}", int(round(cur.cat_changes.get(c, 0) * 100)))
                v = cols[i % 3].number_input(f"{c} (%)", -50, 300, step=5, key=f"sim_cat_{c}")
                cat_changes[c] = v / 100
        go = st.form_submit_button("Jalankan simulasi", type="primary", icon=":material/play_arrow:")
    if go:
        return S.SimParams(horizon, method, target / 100, d_lines / 100, d_avg / 100, cat_changes)
    return None


def render(f: ui.Filters) -> None:
    ui.page_header("Proyeksi & Simulasi", "Tetapkan target dan lihat apa yang perlu ditingkatkan (simulasi berdasarkan asumsi Anda)", "sliders")
    full = f.monthly[(~f.monthly["parsial"]) & (f.monthly["revenue"] > 0)].reset_index(drop=True)
    if len(full) < S.MIN_FULL_MONTHS:
        st.warning(f"Simulasi membutuhkan minimal {S.MIN_FULL_MONTHS} bulan penuh; filter aktif hanya memuat {len(full)}.")
        return
    dfm = f.df[f.df["bulan"].isin(full["bulan"])]
    mix = S.category_mix(dfm)

    legacy = load_legacy_forecast()
    all_tx = load_transactions()
    ds_ok = (legacy is not None and not f.brands and not f.cats
             and f.start <= all_tx["tanggal_order"].min() and f.end >= all_tx["tanggal_order"].max())
    method = "ds" if ds_ok else "avg"
    cur: S.SimParams = replace(st.session_state.get("sim_params", DEFAULT), method=method)
    new = _form(mix, cur, method)
    if new is not None:
        st.session_state["sim_params"] = new
        cur = new
    p = cur
    p.cat_changes = {c: v for c, v in p.cat_changes.items() if c in mix.index}

    if p.method == "ds":
        proj = S.legacy_projection(legacy, p.horizon)
        info = {"n": len(full)}
        base = proj["baseline"].to_numpy()
        cons, opt = proj["lo"].to_numpy(), proj["hi"].to_numpy()
    else:
        proj, info = S.baseline_projection(full, p.method, p.horizon)
        r_c, r_o = S.scenario_ratios(full)
        base = proj["baseline"].to_numpy()
        cons, opt = base * r_c, base * r_o
    user = base * S.multiplier(mix, p)
    target = base * (1 + p.target_pct)
    base_total, user_total, target_total = float(base.sum()), float(user.sum()), float(target.sum())
    gap = user_total - target_total
    achieved = gap >= -1e-6

    ui.kpi_row([
        ("Proyeksi dasar", rupiah(base_total), f"{len(base)} bulan dari {month_label(proj['bulan'].iloc[0])}", None, "trend"),
        ("Skenario Anda", rupiah(user_total), pct(user_total / base_total - 1, 1, True) + " vs dasar", None, "sliders"),
        ("Target", rupiah(target_total), pct(p.target_pct, 0, True) + " vs dasar", None, "target"),
        ("Status target", "Tercapai" if achieved else "Belum tercapai",
         ("+" if achieved else "-") + rupiah(abs(gap)) + (" di atas target" if achieved else " dari target"), None, "flag"),
    ])

    with ui.card("Realisasi, proyeksi, dan skenario", 520):
        ui.show(charts.forecast_chart(full, proj, {"conservative": cons, "optimistic": opt}, user, target, ui.inner(520)), "fc_main")

    c1, c2 = st.columns(2, gap="medium")
    with c1, ui.card("Perbandingan skenario (total)", 380):
        ui.show(charts.scenario_bars([("Conservative", float(cons.sum()), C["actual_soft"]), ("Baseline", base_total, C["forecast"]),
                                      ("Optimistic", float(opt.sum()), C["actual"]), ("Skenario Anda", user_total, C["scenario"]),
                                      ("Target", target_total, C["target"])], ui.inner(380)), "fc_scen")
    with c2, ui.card("Dampak jika tiap faktor naik 10%", 380):
        ui.show(charts.sensitivity_chart(S.sensitivity(mix), ui.inner(380)), "fc_sens")

    req = S.required_single_lever(mix, p, base_total, target_total)
    rise = S.max_historical_rise(dfm, full)
    with ui.card("Kenaikan yang dibutuhkan jika hanya satu faktor ditingkatkan", 420):
        ui.show(charts.lever_chart(req, rise, ui.inner(420)), "fc_lever")

    lines = [f"Skenario **{'melampaui' if achieved else 'masih kurang'} {rupiah(abs(gap))}** dari target."]
    top_c = mix.index[0]
    r_top = req.loc[req["tuas"] == f"Penjualan {top_c}", "perlu_naik"]
    if len(r_top):
        lines.append(f"**{top_c}** = {pct(mix.iloc[0], 0)} penjualan; target bisa dikejar dari kategori ini bila naik {pct(r_top.iloc[0], 1)}.")
    if len(mix) > 1:
        r_sec = req.loc[req["tuas"] == f"Penjualan {mix.index[1]}", "perlu_naik"]
        if len(r_sec):
            lines.append(f"Lewat **{mix.index[1]}** ({pct(mix.iloc[1], 0)} penjualan) butuh naik {pct(r_sec.iloc[0], 0)} — terlalu berat jika hanya mengandalkan satu faktor.")
    ok = req.assign(hist=req["tuas"].map(rise)).dropna(subset=["hist"])
    if len(ok):
        best = ok.loc[(ok["perlu_naik"] / ok["hist"]).idxmin()]
        lines.append(f"Paling realistis dicapai: **{best['tuas']}** (perlu naik {pct(best['perlu_naik'], 1)}, kenaikan bulanan terbesar yang pernah terjadi {pct(best['hist'], 0)}).")
    ui.insight_card(lines)
