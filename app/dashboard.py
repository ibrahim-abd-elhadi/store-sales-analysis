"""Interactive sales dashboard.  Run: streamlit run app/dashboard.py"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from store_sales.analysis import cross_sell, kpis, load_sales, monthly_revenue, product_line_summary, seasonal_naive_forecast  # noqa: E402

st.set_page_config(page_title="Store Sales Dashboard", page_icon="📊", layout="wide")


@st.cache_data
def data() -> pd.DataFrame:
    return load_sales()


df_all = data()

with st.sidebar:
    st.header("Filters")
    dates = st.date_input(
        "Order date", (df_all["date"].min().date(), df_all["date"].max().date()),
        min_value=df_all["date"].min().date(), max_value=df_all["date"].max().date(),
    )
    lines = st.multiselect("Product lines", sorted(df_all["product_line"].unique()),
                           default=sorted(df_all["product_line"].unique()))
    statuses = st.multiselect("Order status", sorted(df_all["status"].unique()),
                              default=sorted(df_all["status"].unique()))

if len(dates) != 2:
    st.info("Pick an end date to complete the date range.")
    st.stop()
start, end = dates
df = df_all[
    df_all["date"].between(pd.Timestamp(start), pd.Timestamp(end))
    & df_all["product_line"].isin(lines) & df_all["status"].isin(statuses)
]

st.title("📊 Store Sales Dashboard")
if df.empty:
    st.warning("No orders match the current filters.")
    st.stop()

k = kpis(df)
c = st.columns(5)
c[0].metric("Revenue", f"${k['revenue'] / 1e6:,.2f}M")
c[1].metric("Orders", f"{k['orders']:,}")
c[2].metric("Avg order value", f"${k['avg_order_value']:,.0f}")
c[3].metric("Units sold", f"{k['units']:,}")
c[4].metric("Cancelled", f"${k['cancelled_revenue'] / 1e3:,.0f}k",
            f"{k['cancelled_revenue'] / k['revenue']:.1%} of revenue", delta_color="off")

tab_trend, tab_mix, tab_basket, tab_fc = st.tabs(["Trend", "Product mix", "Cross-sell", "Forecast"])

with tab_trend:
    m = monthly_revenue(df).reset_index().rename(columns={"index": "month"})
    m["year"] = m["month"].dt.year.astype(str)
    m["mon"] = m["month"].dt.strftime("%b")
    fig = px.line(m, x="mon", y="revenue", color="year", markers=True, title="Monthly revenue by year",
                  category_orders={"mon": pd.date_range("2000-01-01", periods=12, freq="MS").strftime("%b").tolist()})
    fig.update_layout(xaxis_title="", yaxis_title="revenue ($)")
    st.plotly_chart(fig, use_container_width=True)
    wd = df.groupby("weekday")["sales"].sum().reindex(
        ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]).reset_index()
    st.plotly_chart(px.bar(wd, x="weekday", y="sales", title="Revenue by weekday"), use_container_width=True)

with tab_mix:
    pl = product_line_summary(df).reset_index()
    left, right = st.columns(2)
    left.plotly_chart(px.pie(pl, names="product_line", values="revenue", hole=0.45, title="Revenue share"),
                      use_container_width=True)
    right.plotly_chart(px.box(df, x="product_line", y="price_vs_msrp", points=False,
                              title="Realised price vs MSRP").update_yaxes(tickformat=".0%"),
                       use_container_width=True)
    st.dataframe(pl.style.format({"revenue": "${:,.0f}", "share": "{:.1%}", "cumulative_share": "{:.1%}",
                                  "avg_price_vs_msrp": "{:+.1%}", "avg_line_value": "${:,.0f}"}),
                 use_container_width=True, hide_index=True)

with tab_basket:
    cs = cross_sell(df, min_orders=5)
    if cs.empty:
        st.info("Not enough multi-line orders in this selection.")
    else:
        st.plotly_chart(px.bar(cs.head(12).sort_values("lift"), x="lift", y="pair", orientation="h",
                               title="Product-line pairs bought together (lift > 1 = more than chance)"),
                        use_container_width=True)
        st.dataframe(cs, use_container_width=True, hide_index=True)

with tab_fc:
    full = monthly_revenue(df_all)
    fc = seasonal_naive_forecast(full, "2025-12-01")
    fig = go.Figure()
    fig.add_scatter(x=full.index, y=full.values, mode="lines+markers", name="actual", line_color="black")
    fig.add_scatter(x=fc.index, y=fc["high"], line_width=0, showlegend=False)
    fig.add_scatter(x=fc.index, y=fc["low"], fill="tonexty", line_width=0, name="scenario range",
                    fillcolor="rgba(196,78,82,0.2)")
    fig.add_scatter(x=fc.index, y=fc["mid"], mode="lines+markers", name="mid forecast", line_dash="dash",
                    line_color="#C44E52")
    fig.update_layout(title="Revenue outlook to December 2025 (all products, all statuses)", yaxis_title="revenue ($)")
    st.plotly_chart(fig, use_container_width=True)
    st.caption(f"Seasonal scenario model: last year's month × growth. Year-to-date growth = {fc['ytd_growth'].iloc[0] - 1:+.1%}. "
               "Backtested on Jun-Dec 2024: the mid case was within 2% of the half-year total.")
