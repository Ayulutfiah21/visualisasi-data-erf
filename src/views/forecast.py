"""Halaman 5 — Proyeksi & Simulasi (what-if).

Empat lapisan dipisahkan secara eksplisit:
  1. Proyeksi dasar  = ekstrapolasi statistik sederhana dari bulan penuh (bukan model machine learning).
  2. Target bisnis   = angka yang Anda tetapkan, relatif terhadap proyeksi dasar.
  3. Asumsi simulasi = tuas yang Anda geser (transaksi, nilai per transaksi, pertumbuhan kategori).
  4. Hasil skenario  = perhitungan aritmetika dari 1 dan 3 — bukan prediksi.
"""
import pandas as pd
import streamlit as st

from .. import charts, simulation as S, ui
from ..config import COLORS as C
from ..data import load_legacy_forecast, load_transactions
from ..utils import month_label, num, pct, rupiah

DEFAULT = S.SimParams()


def _form(mix: pd.Series, cur: S.SimParams) -> S.SimParams | None:
    with st.form("sim_form"):
        c1, c2, c3 = st.columns(3)
        horizon = c1.slider("Periode proyeksi (bulan)", 1, 6, cur.horizon, key="sim_horizon")
        method = c2.selectbox("Metode proyeksi dasar", list(S.METHODS), index=list(S.METHODS).index(cur.method),
                              format_func=S.METHODS.get, key="sim_method",
                              help="Ketiganya ekstrapolasi sederhana dari bulan penuh. Lihat bagian Metode di bawah.")
        target = c3.slider("Target pertumbuhan (%)", 0, 50, int(round(cur.target_pct * 100)), key="sim_target",
                           help="Dihitung terhadap proyeksi dasar pada periode yang sama.")
        d1, d2 = st.columns(2)
        d_lines = d1.slider("Perubahan jumlah transaksi (%)", -30, 60, int(round(cur.d_lines * 100)), key="sim_lines")
        d_avg = d2.slider("Perubahan nilai rata-rata per transaksi (%)", -30, 60, int(round(cur.d_avg * 100)), key="sim_avg")
        cat_changes: dict[str, float] = {}
        with st.expander("Pertumbuhan per kategori (opsional)"):
            st.caption("Dipakai bila Anda ingin menguji fokus pada kategori tertentu. Nilai 0 berarti kategori mengikuti baseline.")
            cols = st.columns(3)
            for i, (c, sh) in enumerate(mix.head(6).items()):
                v = cols[i % 3].number_input(f"{c} ({pct(sh, 1)} dari penjualan) %", -50, 300, int(round(cur.cat_changes.get(c, 0) * 100)),
                                             step=5, key=f"sim_cat_{c}")
                cat_changes[c] = v / 100
        go = st.form_submit_button("Jalankan simulasi", type="primary")
    if go:
        return S.SimParams(horizon, method, target / 100, d_lines / 100, d_avg / 100, cat_changes)
    return None


def render(f: ui.Filters) -> None:
    ui.page_header("Proyeksi & Simulasi",
                   "Uji target pertumbuhan: apa yang perlu naik agar target tercapai? Hasil di halaman ini adalah "
                   "perhitungan berbasis asumsi, bukan prediksi model.")
    full = f.monthly[(~f.monthly["parsial"]) & (f.monthly["revenue"] > 0)].reset_index(drop=True)
    if len(full) < S.MIN_FULL_MONTHS:
        st.warning(f"Simulasi membutuhkan minimal {S.MIN_FULL_MONTHS} bulan penuh dengan penjualan; filter aktif hanya memuat "
                   f"{len(full)}. Perluas periode di sidebar.")
        return
    dfm = f.df[f.df["bulan"].isin(full["bulan"])]
    mix = S.category_mix(dfm)

    with st.container(border=True):
        st.markdown("**Cara membaca halaman ini**")
        st.markdown(
            "- **Proyeksi dasar** — ekstrapolasi statistik dari bulan penuh (Desember parsial dikecualikan). Proyek ini tidak memiliki model "
            "dengan variabel input, jadi tidak ada prediksi berbasis fitur.\n"
            "- **Target** — angka keputusan Anda, bukan hasil prediksi.\n"
            "- **Asumsi** — tuas yang Anda geser. Tuas dianggap independen dan dikalikan; tidak ada elastisitas harga yang diestimasi.\n"
            "- **Skenario** — hasil hitungan dari proyeksi dasar × asumsi.")

    cur: S.SimParams = st.session_state.get("sim_params", DEFAULT)
    new = _form(mix, cur)
    if new is not None:
        st.session_state["sim_params"] = new
        cur = new
    p = cur
    p.cat_changes = {c: v for c, v in p.cat_changes.items() if c in mix.index}

    proj, info = S.baseline_projection(full, p.method, p.horizon)
    r_c, r_o = S.scenario_ratios(full)
    cons, opt = proj["baseline"].to_numpy() * r_c, proj["baseline"].to_numpy() * r_o
    mult = S.multiplier(mix, p)
    user = proj["baseline"].to_numpy() * mult
    target = proj["baseline"].to_numpy() * (1 + p.target_pct)
    base_total, user_total, target_total = float(proj["baseline"].sum()), float(user.sum()), float(target.sum())
    gap = user_total - target_total
    achieved = gap >= -1e-6

    ui.kpi_row([
        ("Proyeksi dasar", rupiah(base_total), f"{p.horizon} bulan dari {month_label(proj['bulan'].iloc[0])}"),
        ("Skenario Anda", rupiah(user_total), pct(user_total / base_total - 1, 1, True) + " vs proyeksi dasar"),
        ("Target", rupiah(target_total), pct(p.target_pct, 0, True) + " vs proyeksi dasar"),
        ("Status target", "Tercapai" if achieved else "Belum tercapai",
         ("Lebih " if achieved else "Kurang ") + rupiah(abs(gap)), None),
    ])
    if info.get("r2") is not None and p.method == "trend" and info["r2"] < 0.3:
        st.warning(f"Tren linear hanya menjelaskan {pct(info['r2'], 0)} variasi bulanan (R² rendah, {info['n']} titik). "
                   f"Pertimbangkan metode rata-rata, yang lebih hati-hati.")

    st.subheader("Realisasi, proyeksi, dan skenario")
    ui.show(charts.forecast_chart(full, proj, {"conservative": cons, "optimistic": opt}, user, target), "fc_main")
    st.caption(f"Rentang Conservative–Optimistic = proyeksi dasar × {r_c:.2f} / × {r_o:.2f}, yaitu persentil ke-25 dan ke-75 "
               f"penjualan bulanan historis relatif terhadap rata-ratanya. Ini sebaran historis, bukan interval kepercayaan model.")

    c1, c2 = st.columns([1, 1], gap="large")
    with c1:
        st.subheader("Perbandingan skenario")
        ui.show(charts.scenario_bars([
            ("Conservative", float(cons.sum()), C["actual_soft"]), ("Baseline", base_total, C["forecast"]),
            ("Optimistic", float(opt.sum()), C["actual"]), ("Skenario Anda", user_total, C["scenario"]),
            ("Target", target_total, C["target"])]), "fc_scen")
    with c2:
        st.subheader("Faktor yang paling memengaruhi hasil")
        ui.show(charts.sensitivity_chart(S.sensitivity(mix)), "fc_sens")
        st.caption("Dampak jika masing-masing tuas naik 10% (tuas lain tetap), sebagai % dari total penjualan.")

    st.subheader("Apa yang perlu naik untuk mencapai target?")
    req = S.required_single_lever(mix, p, base_total, target_total) if base_total > 0 else None
    rise = S.max_historical_rise(dfm, full)
    if req is not None:
        ui.show(charts.lever_chart(req, rise), "fc_lever")
        st.caption("Batang = kenaikan yang dibutuhkan jika hanya satu tuas yang digerakkan (tuas lain mengikuti isian Anda). "
                   "Berlian = kenaikan bulan-ke-bulan terbesar yang pernah terjadi pada data, sebagai pembanding kelayakan. Batang dipotong di 200% agar tuas lain tetap terbaca.")

    tab1, tab2, tab3 = st.tabs(["Insight & rekomendasi", "Tabel bulanan", "Metode & pembanding"])
    with tab1:
        lines = []
        if achieved:
            lines.append(f"Dengan asumsi Anda, skenario **melampaui target** sebesar {rupiah(gap)} ({pct(user_total / target_total - 1, 1)}).")
        else:
            lines.append(f"Dengan asumsi Anda, skenario **masih kurang {rupiah(-gap)}** dari target ({pct(-gap / target_total, 1)}).")
        if req is not None and len(mix):
            top_c = mix.index[0]
            r_top = req.loc[req["tuas"] == f"Penjualan {top_c}", "perlu_naik"]
            lines.append(f"**{top_c}** menyumbang {pct(mix.iloc[0], 0)} penjualan, sehingga menjadi tuas kategori paling berpengaruh"
                         + (f": agar target tercapai hanya dari {top_c}, penjualannya perlu naik {pct(r_top.iloc[0], 1)}." if len(r_top) else "."))
            if len(mix) > 1:
                sec = mix.index[1]
                r_sec = req.loc[req["tuas"] == f"Penjualan {sec}", "perlu_naik"]
                if len(r_sec):
                    lines.append(f"Sebaliknya, {sec} hanya {pct(mix.iloc[1], 0)} dari penjualan; mengejar target lewat kategori ini saja "
                                 f"butuh kenaikan {pct(r_sec.iloc[0], 0)} — {'tidak realistis' if r_sec.iloc[0] > 1 else 'berat'} sebagai tuas tunggal.")
            ok = req.copy()
            ok["hist"] = ok["tuas"].map(rise)
            ok = ok.dropna(subset=["hist"])
            if len(ok):
                ok["rasio"] = ok["perlu_naik"] / ok["hist"]
                best = ok.loc[ok["rasio"].idxmin()]
                lines.append(f"Tuas tunggal yang paling dekat dengan pengalaman historis: **{best['tuas']}** (butuh {pct(best['perlu_naik'], 1)}; "
                             f"kenaikan bulanan terbesar yang pernah tercatat {pct(best['hist'], 0)}).")
        lines.append("Kombinasi beberapa tuas (misalnya transaksi dan nilai per transaksi sama-sama naik) lebih ringan daripada satu tuas saja; "
                     "geser slider di atas untuk mengujinya.")
        ui.insight_card(lines)
        st.caption("Rekomendasi bersifat arah analisis, bukan jaminan hasil: dampak nyata bergantung pada kapasitas stok, promo, dan pasar.")
    with tab2:
        t = pd.DataFrame({"Bulan": [month_label(m) for m in proj["bulan"]], "Conservative": cons / 1e6, "Baseline": proj["baseline"] / 1e6,
                          "Optimistic": opt / 1e6, "Skenario Anda": user / 1e6, "Target": target / 1e6}).round(1)
        st.caption("Nilai dalam Rp juta per bulan.")
        st.dataframe(t, hide_index=True, width="stretch",
                     column_config={c: st.column_config.NumberColumn(format="localized") for c in t.columns[1:]})
    with tab3:
        st.markdown(
            f"**Metode dipilih: {S.METHODS[p.method]}.** Dasar perhitungan: {info['n']} bulan penuh "
            f"({month_label(full['bulan'].iloc[0])}–{month_label(full['bulan'].iloc[-1])}). "
            f"Rata-rata {rupiah(full['revenue'].mean())}, simpangan baku {rupiah(info['sd'])}."
            + (f" Kemiringan tren {rupiah(info['slope'])} per bulan, R² = {info['r2']:.2f}." if "slope" in info else ""))
        st.markdown("Dengan data kurang dari satu tahun, pola musiman (misalnya lebaran, akhir tahun) tidak dapat dipelajari; "
                    "semua proyeksi di sini mengabaikannya.")
        legacy = load_legacy_forecast()
        if legacy is not None and len(legacy):
            all_tx = load_transactions()
            mean9 = all_tx["total_value"].sum() / all_tx["bulan"].nunique()
            same = abs(legacy["forecast_revenue"].iloc[0] - mean9) / mean9 < 0.001
            st.markdown("**Pembanding: proyeksi bawaan proyek lama**")
            lg = legacy.assign(tanggal=legacy["tanggal"].map(month_label))
            for c in ("forecast_revenue", "lower_ci", "upper_ci"):
                lg[c] = (lg[c] / 1e6).round(1)
            st.caption("Nilai dalam Rp juta.")
            st.dataframe(lg.rename(columns={"tanggal": "Bulan", "forecast_revenue": "Proyeksi", "lower_ci": "Batas bawah", "upper_ci": "Batas atas"}),
                         hide_index=True, width="stretch",
                         column_config={c: st.column_config.NumberColumn(format="localized") for c in ("Proyeksi", "Batas bawah", "Batas atas")})
            if same:
                st.caption("Nilai proyeksi lama sama persis di semua bulan dan identik dengan total penjualan ÷ jumlah bulan "
                           "(termasuk Desember yang baru 7 hari), jadi setara rata-rata historis yang sedikit terlalu rendah.")
