"""Halaman 4 — Wawasan Bisnis: temuan, anomali, indikator perhatian, rekomendasi bundling/cross-selling."""
import pandas as pd
import streamlit as st

from .. import charts, metrics as M, ui
from ..data import load_rules
from ..utils import date_label, num, pct, rupiah


def _attention(f: ui.Filters, abc: pd.DataFrame) -> list[str]:
    out = []
    cat, br = M.share_table(f.df, "kategori"), M.share_table(f.df, "brand")
    if len(cat) and cat.loc[0, "share"] >= 0.6:
        out.append(f"**Ketergantungan kategori:** {cat.loc[0, 'kategori']} = {pct(cat.loc[0, 'share'], 0)} penjualan. "
                   f"Gejolak pada kategori ini langsung memengaruhi total.")
    if len(br) and br.loc[0, "share"] >= 0.3:
        out.append(f"**Ketergantungan brand:** {br.loc[0, 'brand']} = {pct(br.loc[0, 'share'], 0)} penjualan.")
    full = f.monthly[~f.monthly["parsial"] & (f.monthly["revenue"] > 0)]
    if len(full) >= 3:
        cv = full["revenue"].std(ddof=1) / full["revenue"].mean()
        if cv >= 0.2:
            out.append(f"**Penjualan bulanan berfluktuasi:** simpangan baku {pct(cv, 0)} dari rata-rata bulan penuh; "
                       f"perencanaan stok/target perlu margin.")
        drops = full[full["mom"] <= -0.2]
        for _, r in drops.iterrows():
            out.append(f"**Penurunan tajam:** {r['label']} turun {pct(abs(r['mom']), 0)} dari bulan sebelumnya.")
    if len(abc):
        c_share = (abc["kelas"] == "C").mean()
        out.append(f"**Ekor panjang:** {pct(c_share, 0)} produk (Kelas C) hanya menyumbang 5% penjualan — tinjau stok dan variasi SKU.")
    return out


def _rules_section() -> None:
    st.subheader("Rekomendasi bundling & cross-selling")
    try:
        bundling, cross, n_basket = load_rules()
    except Exception as e:  # file tidak ada / kolom berubah
        st.error(f"Data aturan asosiasi tidak dapat dimuat: {e}")
        return
    st.info(
        "Aturan ini berasal dari analisis asosiasi proyek lama (hasil jadi; kode pembuatnya tidak ada dalam proyek). "
        + (f"Pola nilai *support* (kelipatan {1 / n_basket:.1%}) menunjukkan basis ±{n_basket} “keranjang”, mendekati jumlah hari "
           f"penjualan — kemungkinan keranjang dihitung **per hari**, bukan per pelanggan. Artinya “dibeli bersama” bisa berarti "
           f"“terjual pada hari yang sama”. Mohon dikonfirmasi sebelum dipakai sebagai dasar paket promo." if n_basket else
           "Basis keranjang tidak dapat disimpulkan dari data."), icon="ℹ️")
    c1, c2, c3 = st.columns(3)
    prio = c1.selectbox("Prioritas", ["Semua", "Prioritas Tinggi", "Prioritas Menengah"], key="rule_prio")
    min_days = c2.slider("Minimal muncul bersama (hari)", 3, 20, 3, key="rule_days",
                         help="Makin besar, makin kecil kemungkinan pola hanya kebetulan.") if n_basket else 0
    q = c3.text_input("Cari produk", key="rule_q", placeholder="mis. IPHONE 15")
    tab_b, tab_c = st.tabs([f"Bundling ({num(len(bundling))})", f"Cross-selling ({num(len(cross))})"])
    for tab, rules, key in ((tab_b, bundling, "b"), (tab_c, cross, "c")):
        with tab:
            r = rules.copy()
            if n_basket:
                r["hari"] = (r["support"] * n_basket).round().astype(int)
                r = r[r["hari"] >= min_days]
            if prio != "Semua":
                r = r[r["execution_priority"] == prio]
            if q:
                m = r["antecedents"].str.contains(q, case=False, regex=False) | r["consequents"].str.contains(q, case=False, regex=False)
                r = r[m]
            r = r.sort_values(["business_score", "lift"], ascending=False)
            cols = {"antecedents": "Jika membeli", "consequents": "Sering bersama", "confidence": "Confidence", "lift": "Lift",
                    "business_score": "Skor bisnis", "execution_priority": "Prioritas"}
            show_cols = (["hari"] if n_basket else []) + list(cols)
            st.caption(f"{num(len(r))} aturan memenuhi filter (menampilkan 200 teratas).")
            st.dataframe(r.head(200)[show_cols].rename(columns={**cols, "hari": "Hari bersama"}), hide_index=True, width="stretch", height=380,
                         column_config={"Confidence": st.column_config.NumberColumn(format="percent"),
                                        "Lift": st.column_config.NumberColumn(format="%.1f"),
                                        "Skor bisnis": st.column_config.NumberColumn(format="%.2f")}, key=f"rules_{key}")


def render(f: ui.Filters) -> None:
    ui.page_header("Wawasan Bisnis", "Temuan, pola, dan hal yang perlu perhatian — semuanya dihitung dari data pada filter aktif.")
    abc = M.abc_analysis(f.df)
    daily = M.daily_series(f.df, f.start, f.end)

    c1, c2 = st.columns(2, gap="large")
    with c1:
        ui.insight_card(M.build_insights(f.df, f.monthly, daily, abc), "Temuan penting")
    with c2:
        ui.insight_card(_attention(f, abc), "Perlu perhatian")

    st.subheader("Hari yang menyimpang dari pola normal")
    an = M.detect_anomalies(daily)
    ui.show(charts.anomaly_chart(daily, an), "ins_anom")
    if len(an):
        st.caption("Metode: skor-z modifikasi (median & MAD) ≥ 3,5. Ini penanda untuk diperiksa (promo, peluncuran, pesanan besar), "
                   "bukan bukti penyebab.")
        t = an.assign(Tanggal=an["tanggal"].map(date_label), Penjualan=an["revenue"].map(rupiah), Skor=an["skor"].round(1))[["Tanggal", "Penjualan", "Skor"]]
        st.dataframe(t, hide_index=True, width="stretch")
        top = f.df[f.df["tanggal_order"] == an.loc[0, "tanggal"]].nlargest(3, "total_value")
        if len(top):
            st.caption("Item terbesar pada hari paling menyimpang (" + date_label(an.loc[0, "tanggal"]) + "): "
                       + "; ".join(f"{r.nama_barang} ({rupiah(r.total_value)})" for r in top.itertuples()))
    else:
        st.caption("Tidak ada hari yang menyimpang pada filter ini.")

    st.divider()
    _rules_section()
