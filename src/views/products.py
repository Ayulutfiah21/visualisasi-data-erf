"""Halaman 3 — Produk & Kategori (visual-first)."""
import streamlit as st

from .. import charts, metrics as M, ui
from ..utils import num, pct

H = 440
KELAS = {"A": "Andalan (A)", "B": "Pendukung (B)", "C": "Pelengkap (C)"}


def render(f: ui.Filters) -> None:
    ui.page_header("Produk & Kategori", "Siapa penyumbang penjualan terbesar dan di mana peluangnya", "bag")
    abc = M.abc_analysis(f.df)
    t1, t2, t3, t4 = st.tabs(["Kontribusi", "Produk andalan", "Bandingkan produk", "Peluang"])

    with t1:
        cat = M.share_table(f.df, "kategori", top=4)
        br = M.share_table(f.df, "brand", top=8)
        top_p = f.df.groupby("nama_barang")["total_value"].sum().sort_values(ascending=False).head(8)
        c1, c2 = st.columns([1.6, 1], gap="medium")
        with c1, ui.card("Kategori dan brand", H):
            ui.show(charts.treemap(f.df, ui.inner(H)), "prod_tree")
        with c2, ui.card("Porsi kategori", H):
            ui.show(charts.donut(cat["kategori"], cat["revenue"], ui.inner(H)), "prod_cat")
        c3, c4 = st.columns([1.6, 1], gap="medium")
        with c3, ui.card("Produk terlaris", 400):
            ui.show(charts.hbar([p[:34] + ("…" if len(p) > 34 else "") for p in top_p.index], top_p.values, ui.inner(400)), "prod_top")
        with c4, ui.card("Brand teratas", 400):
            ui.show(charts.hbar(br["brand"], br["revenue"], ui.inner(400), text=[pct(s, 0) for s in br["share"]]), "prod_brand")

    with t2:
        counts = abc["kelas"].value_counts()
        rev = abc.groupby("kelas")["revenue"].sum()
        tot = rev.sum()
        ui.kpi_row([(f"Produk {KELAS[k].split(' ')[0].lower()}", f"{num(counts.get(k, 0))} produk", f"{pct(rev.get(k, 0) / tot, 0)} dari penjualan")
                    for k in "ABC"], height=124)
        c1, c2 = st.columns([1, 1.25], gap="medium")
        with c1, ui.card("Konsentrasi penjualan", H):
            ui.show(charts.pareto_curve(abc, ui.inner(H)), "prod_pareto")
        with c2, ui.card("Produk teratas per kelompok", H):
            kelas = st.segmented_control("Kelompok", list(KELAS), format_func=KELAS.get, default="A", key="abc_kelas") or "A"
            t = abc[abc["kelas"] == kelas].head(8)
            ui.show(charts.hbar([p[:32] + ("…" if len(p) > 32 else "") for p in t["nama_barang"]], t["revenue"], ui.inner(H) - 50), "prod_class")

    with t3:
        ranked = abc["nama_barang"].tolist()
        picks = st.multiselect("Pilih produk (maks. 5)", ranked, default=ranked[:3], max_selections=5, key="cmp_products")
        with ui.card("Penjualan bulanan per produk", 460):
            ui.show(charts.product_lines(f.df, picks, f.monthly, ui.inner(460)), "prod_lines")

    with t4:
        cand = abc[abc["kelas"] == "B"].head(10)
        c1, c2 = st.columns(2, gap="medium")
        with c1, ui.card("Kandidat produk andalan berikutnya", H):
            ui.show(charts.hbar([p[:28] + ("…" if len(p) > 28 else "") for p in cand["nama_barang"]], cand["revenue"], ui.inner(H)), "prod_cand")
        with c2, ui.card("Nilai aksesori dibanding perangkat", H):
            mm = (f.df[f.df["kategori"].isin(["Device", "Accessories + IoT"])].groupby(["bulan", "kategori"])["total_value"].sum().unstack(fill_value=0.0))
            if {"Device", "Accessories + IoT"} <= set(mm.columns):
                r = f.monthly[~f.monthly["parsial"]][["bulan", "label"]].merge(mm, left_on="bulan", right_index=True)
                r["ratio"] = r["Accessories + IoT"] / r["Device"].replace(0, float("nan"))
                ui.show(charts.attach_ratio_line(r.dropna(subset=["ratio"]), ui.inner(H)), "prod_attach")
            else:
                st.info("Sertakan kategori Device dan Accessories + IoT pada filter.")
