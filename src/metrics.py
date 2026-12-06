"""Perhitungan analitik. Tidak ada kode Streamlit/Plotly di sini agar mudah diuji."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .utils import WEEKDAYS, date_label, month_label, num, pct, rupiah


# ---------------------------------------------------------------- filter & agregasi dasar
def apply_filters(df: pd.DataFrame, start, end, brands: list[str], cats: list[str]) -> pd.DataFrame:
    m = (df["tanggal_order"] >= start) & (df["tanggal_order"] <= end)
    if brands:
        m &= df["brand"].isin(brands)
    if cats:
        m &= df["kategori"].isin(cats)
    return df[m]


def month_coverage(start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame:
    """Daftar bulan dalam rentang + penanda bulan parsial (rentang tidak menutup penuh satu bulan)."""
    rows = []
    for p in pd.period_range(start, end, freq="M"):
        ms, me = p.start_time.normalize(), p.end_time.normalize()
        cs, ce = max(ms, start), min(me, end)
        rows.append({"bulan": ms, "hari_data": (ce - cs).days + 1, "hari_bulan": p.days_in_month,
                     "parsial": bool(start > ms or end < me)})
    return pd.DataFrame(rows)


def monthly_summary(df: pd.DataFrame, start, end) -> pd.DataFrame:
    cov = month_coverage(start, end)
    g = df.groupby("bulan").agg(revenue=("total_value", "sum"), units=("quantity", "sum"),
                                lines=("total_value", "size"))
    out = cov.merge(g, left_on="bulan", right_index=True, how="left")
    for c in ("revenue", "units", "lines"):
        out[c] = out[c].fillna(0)
    out["avg_value"] = out["revenue"] / out["lines"].replace(0, np.nan)
    prev = out["revenue"].shift(1)
    prev_partial = out["parsial"].shift(1, fill_value=True).astype(bool)
    valid = (~out["parsial"]) & (~prev_partial) & (prev > 0)
    out["mom"] = np.where(valid, out["revenue"] / prev - 1, np.nan)
    out["label"] = out["bulan"].map(month_label)
    return out.reset_index(drop=True)


def kpis(df: pd.DataFrame) -> dict:
    lines = len(df)
    rev = float(df["total_value"].sum())
    return {
        "revenue": rev,
        "lines": lines,
        "units": int(df["quantity"].sum()),
        "avg_value": rev / lines if lines else np.nan,
        "products": int(df["nama_barang"].nunique()),
        "brands": int(df["brand"].nunique()),
    }


def last_full_growth(monthly: pd.DataFrame):
    """Pertumbuhan bulan penuh terakhir vs bulan sebelumnya (keduanya harus penuh). None jika tidak ada."""
    ok = monthly.dropna(subset=["mom"])
    if ok.empty:
        return None
    r = ok.iloc[-1]
    i = monthly.index[monthly["bulan"] == r["bulan"]][0]
    return {"growth": float(r["mom"]), "bulan": r["bulan"], "prev": monthly.loc[i - 1, "bulan"]}


def share_table(df: pd.DataFrame, by: str, top: int | None = None, other_label: str = "Lainnya") -> pd.DataFrame:
    t = df.groupby(by)["total_value"].sum().sort_values(ascending=False).rename("revenue").reset_index()
    tot = t["revenue"].sum()
    t["share"] = t["revenue"] / tot if tot else 0.0
    if top and len(t) > top:
        rest = t.iloc[top:]
        t = pd.concat([t.iloc[:top], pd.DataFrame({by: [other_label], "revenue": [rest["revenue"].sum()],
                                                    "share": [rest["share"].sum()]})], ignore_index=True)
    return t


# ---------------------------------------------------------------- ABC (metode proyek lama dipertahankan)
def abc_analysis(df: pd.DataFrame, a_cut: float = 0.80, b_cut: float = 0.95) -> pd.DataFrame:
    """Kelas A: kumulatif <= 80%, B: <= 95%, sisanya C (selaras dengan file produk_kelas_*.csv)."""
    p = df.groupby("nama_barang")["total_value"].sum().sort_values(ascending=False).rename("revenue").reset_index()
    tot = p["revenue"].sum()
    if tot <= 0:
        return p.assign(share=0.0, cum_share=0.0, kelas="C")
    p["share"] = p["revenue"] / tot
    p["cum_share"] = p["share"].cumsum()
    p["kelas"] = np.select([p["cum_share"] <= a_cut + 1e-12, p["cum_share"] <= b_cut + 1e-12], ["A", "B"], "C")
    return p


# ---------------------------------------------------------------- pola harian & anomali
def daily_series(df: pd.DataFrame, start, end) -> pd.Series:
    d = df.groupby("tanggal_order")["total_value"].sum()
    return d.reindex(pd.date_range(start, end, freq="D"), fill_value=0.0).rename("revenue")


def detect_anomalies(daily: pd.Series, threshold: float = 3.5) -> pd.DataFrame:
    """Skor-z modifikasi (median & MAD) — tahan terhadap sebaran penjualan yang miring."""
    x = daily.to_numpy(dtype=float)
    if len(x) < 14:
        return pd.DataFrame(columns=["tanggal", "revenue", "skor"])
    med = np.median(x)
    mad = np.median(np.abs(x - med))
    if mad == 0:
        return pd.DataFrame(columns=["tanggal", "revenue", "skor"])
    z = 0.6745 * (x - med) / mad
    out = pd.DataFrame({"tanggal": daily.index, "revenue": x, "skor": z})
    return out[np.abs(out["skor"]) >= threshold].sort_values("revenue", ascending=False).reset_index(drop=True)


def weekday_profile(daily: pd.Series) -> pd.DataFrame:
    t = daily.groupby(daily.index.dayofweek).agg(rata_rata="mean", total="sum").reindex(range(7))
    t["hari"] = WEEKDAYS
    return t.reset_index(drop=True)


def week_weekday_matrix(daily: pd.Series) -> pd.DataFrame:
    wk = daily.index.to_period("W-SUN").start_time
    m = daily.groupby([daily.index.dayofweek, wk]).sum().unstack(fill_value=0.0)
    return m.reindex(range(7), fill_value=0.0)


# ---------------------------------------------------------------- dekomposisi perubahan antarperiode
def period_compare(df: pd.DataFrame, month_a, month_b, by: str = "kategori") -> pd.DataFrame:
    a = df[df["bulan"] == month_a].groupby(by)["total_value"].sum()
    b = df[df["bulan"] == month_b].groupby(by)["total_value"].sum()
    t = pd.concat([a.rename("a"), b.rename("b")], axis=1).fillna(0.0)
    t["delta"] = t["b"] - t["a"]
    return t.sort_values("delta", ascending=False).reset_index().rename(columns={"index": by})


# ---------------------------------------------------------------- insight otomatis (semua dari data)
def build_insights(df: pd.DataFrame, monthly: pd.DataFrame, daily: pd.Series, abc: pd.DataFrame) -> list[str]:
    out: list[str] = []
    if df.empty:
        return out
    full = monthly[~monthly["parsial"] & (monthly["revenue"] > 0)]
    if len(full) >= 2:
        b, w = full.loc[full["revenue"].idxmax()], full.loc[full["revenue"].idxmin()]
        out.append(f"Bulan penuh terbaik adalah **{b['label']}** ({rupiah(b['revenue'])}), terendah **{w['label']}** "
                   f"({rupiah(w['revenue'])}); bulan terbaik {pct(b['revenue'] / w['revenue'] - 1, 0)} lebih tinggi dari terendah.")
    g = last_full_growth(monthly)
    if g:
        out.append(f"Pada bulan penuh terakhir ({month_label(g['bulan'])}), penjualan {'naik' if g['growth'] >= 0 else 'turun'} "
                   f"**{pct(abs(g['growth']))}** dibanding {month_label(g['prev'])}.")
    part = monthly[monthly["parsial"] & (monthly["hari_data"] > 0)]
    for _, r in part.iterrows():
        out.append(f"{r['label']} baru memuat **{int(r['hari_data'])} dari {int(r['hari_bulan'])} hari**, "
                   f"sehingga tidak dibandingkan dengan bulan penuh.")
    cat = share_table(df, "kategori")
    br = share_table(df, "brand")
    if len(cat) and len(br):
        out.append(f"Penjualan terkonsentrasi: kategori **{cat.loc[0, 'kategori']}** menyumbang {pct(cat.loc[0, 'share'], 0)} "
                   f"dan brand **{br.loc[0, 'brand']}** {pct(br.loc[0, 'share'], 0)} dari total.")
    if len(abc):
        n_a = int((abc["kelas"] == "A").sum())
        out.append(f"Sekitar **{num(n_a)} produk** ({pct(n_a / len(abc), 0)} dari {num(len(abc))} produk) "
                   f"menghasilkan 80% penjualan (Kelas A).")
    if len(daily) and daily.max() > 0 and len(full):
        d = daily.idxmax()
        mrev = daily[daily.index.to_period("M") == d.to_period("M")].sum()
        if mrev > 0:
            out.append(f"Hari tertinggi: **{date_label(d)}** ({rupiah(daily.max())}), setara {pct(daily.max() / mrev, 0)} "
                       f"dari penjualan bulan itu.")
    wd = weekday_profile(daily).dropna()
    if len(wd) == 7:
        out.append(f"Rata-rata penjualan harian tertinggi jatuh pada **{wd.loc[wd['rata_rata'].idxmax(), 'hari']}**, "
                   f"terendah pada **{wd.loc[wd['rata_rata'].idxmin(), 'hari']}**.")
    return out
