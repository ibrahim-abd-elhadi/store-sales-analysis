"""Reusable analysis functions shared by the notebook, the dashboard and the tests."""
from __future__ import annotations

from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "sales.csv"

OPEN_STATUSES = ["In Process", "On Hold", "Disputed"]
DEAL_BINS = [0, 3_000, 7_000, np.inf]
DEAL_LABELS = ["Small (<3k)", "Medium (3k-7k)", "Large (>7k)"]


def load_sales(path: str | Path = DATA_PATH) -> pd.DataFrame:
    """Load order lines and derive analysis columns.

    `priceeach` is capped at 100 in the source data, so the real unit price is recovered as sales / quantity.
    """
    df = pd.read_csv(path, index_col=0, parse_dates=["date"])
    df = df.rename(columns={
        "ordernumber": "order_id", "quantityordered": "quantity", "priceeach": "price_capped",
        "orderlinenumber": "line_number", "productline": "product_line",
    })
    df["unit_price"] = df["sales"] / df["quantity"]
    df["price_vs_msrp"] = df["unit_price"] / df["msrp"] - 1
    df["month"] = df["date"].dt.to_period("M").dt.to_timestamp()
    df["weekday"] = df["date"].dt.day_name()
    df["deal_size"] = pd.cut(df["sales"], bins=DEAL_BINS, labels=DEAL_LABELS)
    return df.sort_values(["date", "order_id", "line_number"]).reset_index(drop=True)


def kpis(df: pd.DataFrame) -> dict:
    orders = df.groupby("order_id")["sales"].sum()
    return {
        "revenue": df["sales"].sum(),
        "orders": df["order_id"].nunique(),
        "units": int(df["quantity"].sum()),
        "avg_order_value": orders.mean(),
        "lines_per_order": len(df) / df["order_id"].nunique(),
        "cancelled_revenue": df.loc[df["status"] == "Cancelled", "sales"].sum(),
        "open_revenue": df.loc[df["status"].isin(OPEN_STATUSES), "sales"].sum(),
    }


def monthly_revenue(df: pd.DataFrame) -> pd.Series:
    s = df.groupby("month")["sales"].sum()
    full = pd.date_range(s.index.min(), s.index.max(), freq="MS")
    return s.reindex(full, fill_value=0.0).rename("revenue")


def yoy_growth(df: pd.DataFrame) -> pd.DataFrame:
    """Year-over-year growth on comparable periods (months present in every year being compared)."""
    m = monthly_revenue(df).to_frame()
    m["year"], m["mon"] = m.index.year, m.index.month
    last_year = m["year"].max()
    ytd_months = m.loc[m["year"] == last_year, "mon"].unique()
    rows = []
    for year in sorted(m["year"].unique())[1:]:
        months = ytd_months if year == last_year else range(1, 13)
        cur = m[(m["year"] == year) & m["mon"].isin(months)]["revenue"].sum()
        prev = m[(m["year"] == year - 1) & m["mon"].isin(months)]["revenue"].sum()
        label = f"{year} vs {year - 1}" + (f" (Jan-{pd.Timestamp(2000, max(months), 1):%b})" if year == last_year else "")
        rows.append({"period": label, "current": cur, "previous": prev, "growth": cur / prev - 1})
    return pd.DataFrame(rows)


def product_line_summary(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("product_line").agg(
        revenue=("sales", "sum"), units=("quantity", "sum"), lines=("sales", "size"),
        orders=("order_id", "nunique"), avg_price_vs_msrp=("price_vs_msrp", "median"),
    ).sort_values("revenue", ascending=False)
    g["share"] = g["revenue"] / g["revenue"].sum()
    g["cumulative_share"] = g["share"].cumsum()
    g["avg_line_value"] = g["revenue"] / g["lines"]
    return g


def cross_sell(df: pd.DataFrame, min_orders: int = 10) -> pd.DataFrame:
    """Product-line pairs bought in the same order, with support, confidence and lift."""
    baskets = df.groupby("order_id")["product_line"].apply(lambda s: frozenset(s))
    n = len(baskets)
    single = {pl: baskets.map(lambda b: pl in b).mean() for pl in df["product_line"].unique()}
    counts: dict[tuple[str, str], int] = {}
    for b in baskets:
        for a, c in combinations(sorted(b), 2):
            counts[(a, c)] = counts.get((a, c), 0) + 1
    rows = []
    for (a, c), k in counts.items():
        if k < min_orders:
            continue
        support = k / n
        rows.append({
            "pair": f"{a} + {c}", "orders": k, "support": support,
            "confidence_a_to_b": support / single[a], "confidence_b_to_a": support / single[c],
            "lift": support / (single[a] * single[c]),
        })
    columns = ["pair", "orders", "support", "confidence_a_to_b", "confidence_b_to_a", "lift"]
    return pd.DataFrame(rows, columns=columns).sort_values("lift", ascending=False).reset_index(drop=True)


def seasonal_naive_forecast(monthly: pd.Series, horizon_end: str | pd.Timestamp) -> pd.DataFrame:
    """Scenario forecast for strongly seasonal data with only ~2 years of history.

    Each future month starts from the same month last year and is scaled by year-to-date growth g:
      * low  = last year's value (no growth)
      * high = last year's value × g (year-to-date growth persists)
      * mid  = last year's value × sqrt(g) (damped: half of the growth, in log terms)
    """
    last = monthly.index.max()
    ytd = monthly[monthly.index.year == last.year]
    prev_ytd = monthly[(monthly.index.year == last.year - 1) & (monthly.index.month <= last.month)]
    growth = ytd.sum() / prev_ytd.sum()
    future = pd.date_range(last + pd.offsets.MonthBegin(1), horizon_end, freq="MS")
    base = monthly.reindex(future - pd.DateOffset(years=1)).to_numpy()
    return pd.DataFrame(
        {"low": base, "mid": base * np.sqrt(growth), "high": base * growth}, index=future
    ).assign(ytd_growth=growth)


def backtest_forecast(monthly: pd.Series, cutoff: str) -> pd.DataFrame:
    """Pretend we are at `cutoff` (inclusive), forecast to year end and compare with actuals."""
    cutoff = pd.Timestamp(cutoff)
    hist = monthly[monthly.index <= cutoff]
    fc = seasonal_naive_forecast(hist, f"{cutoff.year}-12-01")
    out = fc[["low", "mid", "high"]].join(monthly.rename("actual"))
    out["mid_abs_pct_error"] = (out["mid"] - out["actual"]).abs() / out["actual"]
    return out
