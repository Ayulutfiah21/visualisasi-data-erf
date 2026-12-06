"""Proyeksi dasar dan simulasi what-if.

PENTING (integritas metodologi): proyek asli tidak menyertakan model dengan variabel input, sehingga
semua yang ada di sini adalah (1) proyeksi statistik sederhana dari bulan penuh dan (2) perhitungan
aritmetika berbasis asumsi. Bukan prediksi model machine learning. Tuas diasumsikan independen
dan bersifat multiplikatif; tidak ada elastisitas harga yang diestimasi dari data.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

METHODS = {
    "ds": "ARIMA (hasil analisis Data Science)",
    "avg": "Rata-rata bulan penuh",
    "avg3": "Rata-rata 3 bulan penuh terakhir",
    "trend": "Tren linear bulan penuh",
}
MIN_FULL_MONTHS = 4


@dataclass
class SimParams:
    horizon: int = 3
    method: str = "avg"
    target_pct: float = 0.15
    d_lines: float = 0.0   # perubahan jumlah transaksi
    d_avg: float = 0.0     # perubahan nilai rata-rata per transaksi
    cat_changes: dict[str, float] = field(default_factory=dict)  # perubahan penjualan per kategori


def baseline_projection(full: pd.DataFrame, method: str, horizon: int) -> tuple[pd.DataFrame, dict]:
    """Proyeksi dasar dari bulan penuh. Rentang = sebaran historis (±1,96 SD), bukan interval model."""
    y = full["revenue"].to_numpy(dtype=float)
    n = len(y)
    start = (full["bulan"].iloc[-1] + pd.offsets.MonthBegin(1)).normalize()
    months = pd.date_range(start, periods=horizon, freq="MS")
    info: dict = {"n": n, "method": method}
    if method == "avg3":
        level = np.full(horizon, y[-3:].mean())
        sd = y.std(ddof=1)
    elif method == "trend":
        x = np.arange(n)
        slope, intercept = np.polyfit(x, y, 1)
        fit = intercept + slope * x
        ss_res, ss_tot = float(((y - fit) ** 2).sum()), float(((y - y.mean()) ** 2).sum())
        sd = np.sqrt(ss_res / max(n - 2, 1))
        level = np.clip(intercept + slope * np.arange(n, n + horizon), 0, None)
        info.update(slope=float(slope), r2=1 - ss_res / ss_tot if ss_tot else 0.0)
    else:
        level = np.full(horizon, y.mean())
        sd = y.std(ddof=1)
    out = pd.DataFrame({"bulan": months, "baseline": level,
                        "lo": np.clip(level - 1.96 * sd, 0, None), "hi": level + 1.96 * sd})
    info["sd"] = float(sd)
    return out, info


def legacy_projection(legacy: pd.DataFrame, horizon: int) -> pd.DataFrame:
    """Proyeksi hasil analisis Data Science (time_series_revenue_forecast.csv) apa adanya, termasuk batas bawah/atas."""
    t = legacy.sort_values("tanggal").head(horizon)
    return pd.DataFrame({"bulan": t["tanggal"].dt.to_period("M").dt.to_timestamp().to_numpy(),
                         "baseline": t["forecast_revenue"].to_numpy(dtype=float),
                         "lo": t["lower_ci"].to_numpy(dtype=float), "hi": t["upper_ci"].to_numpy(dtype=float)})


def scenario_ratios(full: pd.DataFrame) -> tuple[float, float]:
    """Conservative/Optimistic = persentil ke-25 / ke-75 bulanan relatif terhadap rata-rata historis."""
    y = full["revenue"].to_numpy(dtype=float)
    return float(np.percentile(y, 25) / y.mean()), float(np.percentile(y, 75) / y.mean())


def category_mix(df_full_months: pd.DataFrame) -> pd.Series:
    s = df_full_months.groupby("kategori")["total_value"].sum()
    return (s / s.sum()).sort_values(ascending=False)


def multiplier(mix: pd.Series, p: SimParams) -> float:
    cat_factor = float(sum(sh * (1 + p.cat_changes.get(c, 0.0)) for c, sh in mix.items()))
    return cat_factor * (1 + p.d_lines) * (1 + p.d_avg)


def required_single_lever(mix: pd.Series, p: SimParams, base_total: float, target_total: float) -> pd.DataFrame:
    """Berapa kenaikan yang dibutuhkan jika HANYA satu tuas yang digerakkan (tuas lain tetap seperti input)."""
    cat_factor = float(sum(sh * (1 + p.cat_changes.get(c, 0.0)) for c, sh in mix.items()))
    need_ratio = target_total / base_total  # kelipatan terhadap baseline
    rows = []
    rows.append(("Jumlah transaksi", need_ratio / (cat_factor * (1 + p.d_avg)) - 1))
    rows.append(("Nilai rata-rata per transaksi", need_ratio / (cat_factor * (1 + p.d_lines)) - 1))
    rest = need_ratio / ((1 + p.d_lines) * (1 + p.d_avg))
    for c, sh in mix.items():
        if sh < 0.005:
            continue
        others = cat_factor - sh * (1 + p.cat_changes.get(c, 0.0))
        rows.append((f"Penjualan {c}", (rest - others) / sh - 1))
    t = pd.DataFrame(rows, columns=["tuas", "perlu_naik"])
    t["kategori"] = [None, None] + [r[0].replace("Penjualan ", "") for r in rows[2:]]
    return t


def sensitivity(mix: pd.Series, step: float = 0.10, top: int = 6) -> pd.DataFrame:
    """Dampak kenaikan `step` pada satu tuas (tuas lain 0), dinyatakan sebagai % dari baseline."""
    rows = [("Jumlah transaksi", step), ("Nilai rata-rata per transaksi", step)]
    for c, sh in mix.head(top).items():
        rows.append((f"Penjualan {c}", sh * step))
    return pd.DataFrame(rows, columns=["tuas", "dampak"]).sort_values("dampak", ascending=False)


def max_historical_rise(full_months_df: pd.DataFrame, monthly_full: pd.DataFrame) -> dict[str, float]:
    """Kenaikan bulan-ke-bulan terbesar di antara bulan penuh yang berurutan (konteks kelayakan)."""
    def max_rise(s: pd.Series) -> float:
        s = s.sort_index()
        idx = s.index
        ok = [(idx[i] - idx[i - 1]).days <= 31 for i in range(1, len(idx))]
        ch = (s / s.shift(1) - 1).iloc[1:]
        ch = ch[np.array(ok, dtype=bool)] if len(ok) else ch
        return float(ch.max()) if len(ch) else np.nan

    res = {"Jumlah transaksi": max_rise(monthly_full.set_index("bulan")["lines"]),
           "Nilai rata-rata per transaksi": max_rise(monthly_full.set_index("bulan")["avg_value"])}
    cat = full_months_df.groupby(["bulan", "kategori"])["total_value"].sum().unstack(fill_value=0.0)
    for c in cat.columns:
        res[f"Penjualan {c}"] = max_rise(cat[c].replace(0, np.nan).dropna())
    return res
