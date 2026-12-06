"""Uji asap: jalankan dengan `pip install pytest` lalu `pytest -q` dari folder proyek."""
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

from src import metrics as M, simulation as S

ROOT = Path(__file__).resolve().parent.parent


def _df():
    df = pd.read_csv(ROOT / "data" / "df_analysis.csv", parse_dates=["tanggal_order"])
    df["kategori"] = df["cat_norm"].str.title()
    df["bulan"] = df["tanggal_order"].dt.to_period("M").dt.to_timestamp()
    return df


def test_abc_matches_legacy_counts():
    abc = M.abc_analysis(_df())
    assert abc["kelas"].value_counts().to_dict() == {"C": 431, "B": 234, "A": 184}


def test_partial_month_flagged_and_excluded_from_growth():
    df = _df()
    m = M.monthly_summary(df, df["tanggal_order"].min(), df["tanggal_order"].max())
    assert m.iloc[-1]["parsial"] and pd.isna(m.iloc[-1]["mom"])
    assert M.last_full_growth(m)["bulan"] == pd.Timestamp("2025-11-01")


def test_multiplier_identity():
    mix = pd.Series({"A": 0.6, "B": 0.4})
    assert abs(S.multiplier(mix, S.SimParams()) - 1.0) < 1e-9


def test_all_pages_render():
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=90).run()
    assert not at.exception, at.exception
    for page in ("overview", "performance", "products", "insights", "forecast"):
        at.switch_page(f"app_pages/{page}.py").run()
        assert not at.exception, (page, at.exception)
