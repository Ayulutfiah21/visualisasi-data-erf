"""Format angka dan tanggal berbahasa Indonesia."""
from __future__ import annotations

import pandas as pd

_MONTHS = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
WEEKDAYS = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]


def _id(x: float, d: int = 1) -> str:
    """Angka gaya Indonesia: titik ribuan, koma desimal."""
    s = f"{x:,.{d}f}"
    return s.replace(",", "\x00").replace(".", ",").replace("\x00", ".")


def num(v: float, d: int = 0) -> str:
    return "-" if pd.isna(v) else _id(v, d)


def rupiah(v: float, compact: bool = True, d: int = 2) -> str:
    if pd.isna(v):
        return "-"
    sign = "-" if v < 0 else ""
    a = abs(float(v))
    if not compact:
        return f"{sign}Rp{_id(a, 0)}"
    if a >= 1e12:
        return f"{sign}Rp{_id(a / 1e12, d)} T"
    if a >= 1e9:
        return f"{sign}Rp{_id(a / 1e9, d)} M"
    if a >= 1e6:
        return f"{sign}Rp{_id(a / 1e6, 1)} jt"
    return f"{sign}Rp{_id(a, 0)}"


def pct(frac: float, d: int = 1, signed: bool = False) -> str:
    """Terima pecahan (0.12 -> 12,0%)."""
    if pd.isna(frac):
        return "-"
    v = round(frac * 100, d)
    if v == 0:
        v = 0.0  # hindari "-0,0%"
    sign = "+" if signed and v > 0 else ""
    return f"{sign}{_id(v, d)}%"


def month_label(ts) -> str:
    ts = pd.Timestamp(ts)
    return f"{_MONTHS[ts.month - 1]} {ts.year}"


def date_label(ts) -> str:
    ts = pd.Timestamp(ts)
    return f"{ts.day} {_MONTHS[ts.month - 1]} {ts.year}"
