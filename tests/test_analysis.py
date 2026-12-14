import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from store_sales.analysis import (backtest_forecast, cross_sell, kpis, load_sales, monthly_revenue,  # noqa: E402
                                  product_line_summary, seasonal_naive_forecast, yoy_growth)


@pytest.fixture(scope="module")
def df():
    return load_sales()


def test_load_and_derived_columns(df):
    assert len(df) == 2823
    np.testing.assert_allclose(df["unit_price"] * df["quantity"], df["sales"])
    assert df["deal_size"].notna().all()


def test_kpis_reconcile(df):
    k = kpis(df)
    assert k["revenue"] == pytest.approx(df["sales"].sum())
    assert k["orders"] == 307
    assert k["avg_order_value"] == pytest.approx(k["revenue"] / k["orders"])


def test_monthly_revenue_is_complete_and_sums(df):
    m = monthly_revenue(df)
    assert m.sum() == pytest.approx(df["sales"].sum())
    assert len(m) == 29  # Jan 2023 .. May 2025, no gaps
    assert m.idxmax().month == 11


def test_product_shares_sum_to_one(df):
    pl = product_line_summary(df)
    assert pl["share"].sum() == pytest.approx(1)
    assert pl["cumulative_share"].iloc[-1] == pytest.approx(1)
    assert pl["revenue"].is_monotonic_decreasing


def test_yoy_uses_comparable_months(df):
    y = yoy_growth(df)
    ytd = y.iloc[-1]
    assert "Jan-May" in ytd["period"]
    m = monthly_revenue(df)
    expected_prev = m["2024-01":"2024-05"].sum()
    assert ytd["previous"] == pytest.approx(expected_prev)


def test_cross_sell_toy_example():
    toy = pd.DataFrame({
        "order_id": [1, 1, 2, 2, 3, 4],
        "product_line": ["A", "B", "A", "B", "A", "C"],
    })
    cs = cross_sell(toy, min_orders=1)
    ab = cs.set_index("pair").loc["A + B"]
    # P(A)=3/4, P(B)=2/4, P(A&B)=2/4 -> lift = 0.5 / (0.75*0.5)
    assert ab["support"] == pytest.approx(0.5)
    assert ab["lift"] == pytest.approx(0.5 / 0.375)


def test_forecast_scenarios_are_ordered(df):
    fc = seasonal_naive_forecast(monthly_revenue(df), "2025-12-01")
    assert list(fc.index.month) == list(range(6, 13))
    assert (fc["low"] <= fc["mid"]).all() and (fc["mid"] <= fc["high"]).all()


def test_backtest_actual_within_range(df):
    bt = backtest_forecast(monthly_revenue(df), "2024-05-01")
    assert bt["low"].sum() <= bt["actual"].sum() <= bt["high"].sum()


def test_cross_sell_with_no_pairs_returns_empty_frame():
    single_line_orders = pd.DataFrame({"order_id": [1, 2], "product_line": ["A", "B"]})
    cs = cross_sell(single_line_orders)
    assert cs.empty and "lift" in cs.columns
