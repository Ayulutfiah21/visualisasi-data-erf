"""Halaman 3 — Produk & Kategori: kontribusi, analisis ABC, perbandingan produk, peluang."""
import pandas as pd
import streamlit as st

from .. import charts, metrics as M, ui
from ..utils import num, pct, rupiah


def render(f: ui.Filters) -> None:
    ui.page_header("Produk & Kategori", "Siapa penyumbang penjualan terbesar, seberapa terkonsentrasi, dan di mana ruang tumbuhnya.")
    abc = M.abc_analysis(f.df)
    t1, t2, t3, t4 = st.tabs(["Kontribusi", "Analisis ABC", "Bandingkan produk", "Peluang"])

    with t1:
        c1, c2 = st.columns([1.5, 1], gap="large")
        with c1:
            st.subheader("Kategori dan brand")
            ui.show(charts.treemap(f.df), "prod_tree")
        with c2:
            st.subheader("Tabel kategori")
            cat = M.share_table(f.df, "kategori")
            units = f.df.groupby("kategori")["quantity"].sum()
            cat["unit"] = cat["kategori"].map(units)
            cat["revenue"] = (cat["revenue"] / 1e6).round(1)
            st.dataframe(cat.rename(columns={"kategori": "Kategori", "revenue": "Penjualan (Rp juta)", "share": "Kontribusi", "unit": "Unit"}),
                         hide_index=True, width="stretch",
                         column_config={"Penjualan (Rp juta)": st.column_config.NumberColumn(format="localized"),
                                        "Kontribusi": st.column_config.ProgressColumn(format="percent", min_value=0, max_value=1),
                                        "Unit": st.column_config.NumberColumn(format="%d")})
            st.subheader("Brand teratas")
            br = M.share_table(f.df, "brand", top=8)
            ui.show(charts.hbar(br["brand"], br["revenue"], 330, text=[pct(s, 1) for s in br["share"]]), "prod_brand")

    with t2:
        counts = abc["kelas"].value_counts()
        rev = abc.groupby("kelas")["revenue"].sum()
        tot = rev.sum()
        ui.kpi_row([(f"Kelas {k}", f"{num(counts.get(k, 0))} produk", f"{pct(rev.get(k, 0) / tot, 1)} dari penjualan",
                     {"A": "Produk yang bersama-sama membentuk 80% penjualan.", "B": "Produk berikutnya hingga 95%.",
                      "C": "Sisa 5% penjualan."}[k]) for k in "ABC"])
        c1, c2 = st.columns([1, 1.3], gap="large")
        with c1:
            st.subheader("Konsentrasi penjualan")
            ui.show(charts.pareto_curve(abc), "prod_pareto")
            st.caption("Metode ABC proyek lama dipertahankan (batas kumulatif 80% / 95%) dan dihitung ulang mengikuti filter.")
        with c2:
            st.subheader("Daftar produk")
            kelas = st.segmented_control("Kelas", ["A", "B", "C"], default="A", key="abc_kelas") or "A"
            q = st.text_input("Cari nama produk", key="abc_q", placeholder="mis. iphone 15")
            t = abc[abc["kelas"] == kelas]
            if q:
                t = t[t["nama_barang"].str.contains(q, case=False, regex=False)]
            t = t.assign(revenue=(t["revenue"] / 1e6).round(1))
            st.dataframe(t.rename(columns={"nama_barang": "Produk", "revenue": "Penjualan (Rp juta)", "share": "Kontribusi", "cum_share": "Kumulatif"})
                         [["Produk", "Penjualan (Rp juta)", "Kontribusi", "Kumulatif"]].head(300), hide_index=True, width="stretch", height=380,
                         column_config={"Produk": st.column_config.TextColumn(width="medium"),
                                        "Penjualan (Rp juta)": st.column_config.NumberColumn(format="localized"),
                                        "Kontribusi": st.column_config.NumberColumn(format="percent"),
                                        "Kumulatif": st.column_config.NumberColumn(format="percent")})
            st.caption(f"{num(len(t))} produk ditampilkan (maksimal 300 baris).")

    with t3:
        ranked = abc["nama_barang"].tolist()
        default = ranked[:3]
        picks = st.multiselect("Pilih produk (maks. 5)", ranked, default=default, max_selections=5, key="cmp_products")
        ui.show(charts.product_lines(f.df, picks, f.monthly), "prod_lines")
        if picks:
            t = (f.df[f.df["nama_barang"].isin(picks)].groupby("nama_barang")
                 .agg(Penjualan=("total_value", "sum"), Unit=("quantity", "sum"), Harga_rata_rata=("price", "mean")).reset_index())
            t["Penjualan"] = (t["Penjualan"] / 1e6).round(1)
            t["Harga_rata_rata"] = (t["Harga_rata_rata"] / 1e6).round(2)
            st.dataframe(t.rename(columns={"nama_barang": "Produk", "Penjualan": "Penjualan (Rp juta)", "Harga_rata_rata": "Harga rata-rata (Rp juta)"}),
                         hide_index=True, width="stretch",
                         column_config={"Penjualan (Rp juta)": st.column_config.NumberColumn(format="localized"),
                                        "Harga rata-rata (Rp juta)": st.column_config.NumberColumn(format="localized")})

    with t4:
        st.subheader("Kandidat naik kelas")
        st.caption("Produk Kelas B dengan penjualan tertinggi — paling dekat menjadi penyumbang utama.")
        cand = abc[abc["kelas"] == "B"].head(10)
        ui.show(charts.hbar([p[:34] + ("…" if len(p) > 34 else "") for p in cand["nama_barang"]], cand["revenue"], 380), "prod_cand")
        st.subheader("Aksesori dibanding perangkat")
        mm = (f.df[f.df["kategori"].isin(["Device", "Accessories + IoT"])].groupby(["bulan", "kategori"])["total_value"].sum()
              .unstack(fill_value=0.0))
        if {"Device", "Accessories + IoT"} <= set(mm.columns):
            r = f.monthly[~f.monthly["parsial"]][["bulan", "label"]].merge(mm, left_on="bulan", right_index=True)
            r["ratio"] = r["Accessories + IoT"] / r["Device"].replace(0, float("nan"))
            ui.show(charts.attach_ratio_line(r.dropna(subset=["ratio"])), "prod_attach")
            st.caption("Rasio nilai penjualan Accessories + IoT terhadap Device per bulan penuh. Ini indikator, bukan tingkat "
                       "keterikatan pembelian (tidak ada ID order untuk memastikan aksesori dibeli bersama perangkat).")
        else:
            st.info("Pilih kategori Device dan Accessories + IoT pada filter untuk melihat rasio ini.")
