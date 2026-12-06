"""Pemuatan data. Semua path relatif terhadap folder proyek (aman untuk Streamlit Cloud)."""
from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st

from .config import CATEGORY_LABELS, DATA_DIR

TX_COLUMNS = {"tanggal_order", "brand", "nama_barang", "quantity", "price", "total_value", "cat_norm"}
RULE_COLUMNS = {"antecedents", "consequents", "support", "confidence", "lift", "business_score",
                "business_strategy", "execution_priority"}


class DataError(RuntimeError):
    """Error data yang pesannya aman ditampilkan ke pengguna."""


def _read(name: str, **kw) -> pd.DataFrame:
    path = DATA_DIR / name
    if not path.exists():
        raise DataError(f"File data `{name}` tidak ditemukan di folder `data/`.")
    return pd.read_csv(path, **kw)


@st.cache_data(show_spinner="Memuat data penjualan…")
def load_transactions() -> pd.DataFrame:
    df = _read("df_analysis.csv", parse_dates=["tanggal_order"])
    missing = TX_COLUMNS - set(df.columns)
    if missing:
        raise DataError(f"Kolom wajib tidak ada di df_analysis.csv: {sorted(missing)}")
    df["tanggal_order"] = df["tanggal_order"].dt.normalize()
    df["kategori"] = df["cat_norm"].map(CATEGORY_LABELS).fillna(df["cat_norm"].astype(str).str.title())
    df["bulan"] = df["tanggal_order"].dt.to_period("M").dt.to_timestamp()
    # Baris identik (item, tanggal, harga sama). Tanpa ID order tidak bisa dipastikan salah/benar,
    # jadi DIPERTAHANKAN dan hanya ditandai.
    df["baris_identik"] = df.duplicated(keep="first")
    return df


@st.cache_data(show_spinner=False)
def load_rules() -> tuple[pd.DataFrame, pd.DataFrame, int | None]:
    out = []
    for name in ("decision_bundling.csv", "decision_cross_selling.csv"):
        r = _read(name)
        missing = RULE_COLUMNS - set(r.columns)
        if missing:
            raise DataError(f"Kolom wajib tidak ada di {name}: {sorted(missing)}")
        out.append(r)
    allsup = pd.concat([o["support"] for o in out]).round(6).drop_duplicates().sort_values().to_numpy()
    return out[0], out[1], infer_basket_count(allsup)


def infer_basket_count(supports: np.ndarray) -> int | None:
    """Perkirakan jumlah 'keranjang' dari kuantisasi nilai support (kelipatan 1/N)."""
    if len(supports) < 2:
        return None
    step = float(np.min(np.diff(supports)))
    if step <= 0:
        return None
    n = int(round(1 / step))
    if n < 10 or np.max(np.abs(supports * n - np.round(supports * n))) > 0.02:
        return None
    return n


@st.cache_data(show_spinner=False)
def load_legacy_forecast() -> pd.DataFrame | None:
    """Proyeksi bawaan proyek lama (hanya sebagai pembanding)."""
    try:
        f = _read("time_series_revenue_forecast.csv")
        f["tanggal"] = pd.to_datetime(f["tanggal"], format="%m/%d/%Y")
        return f
    except Exception:
        return None
