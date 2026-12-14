# 📊 Store Sales Performance Analysis

[![CI](https://github.com/ibrahim-abd-elhadi/store-sales-analysis/actions/workflows/ci.yml/badge.svg)](https://github.com/ibrahim-abd-elhadi/store-sales-analysis/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12-blue)
![pandas](https://img.shields.io/badge/pandas-analysis-150458)
![Streamlit](https://img.shields.io/badge/Streamlit-dashboard-FF4B4B)
![License](https://img.shields.io/badge/license-MIT-green)

An end-to-end analysis of **$10M in sales** (2,823 order lines, 307 orders, 7 apparel product lines, Jan 2023 to May 2025). It covers growth, seasonality, product mix, cross-sell, revenue at risk and a backtested forecast to year-end, and ends with concrete recommendations and an **interactive Streamlit dashboard**.

## Key findings

| | |
|---|---|
| 📈 **Growth is accelerating** | +34% in 2024 and +36% year-to-date in 2025. Most of the 2024 growth came from the off-season. |
| 🎄 **November is a quarter of the year** | November alone brings 23-29% of annual revenue, and Q4 brings 43-53%. |
| 👖 **Two lines carry the business** | Bottoms (39%) and Tops (19%) make up 58% of revenue, while Outerwear (+85%) and Dresses (+51%) grow fastest. |
| 🛍️ **Natural bundles** | Activewear sells with Essentials (lift 2.4) and Outerwear (lift 2.3). 87% of Essentials orders also include Bottoms. |
| ⚠️ **$396k still open, $194k cancelled** | Cancellations happened in only two quarters (20% of lines in 2024 Q2), which points to one incident and not ongoing churn. |
| 📅 **Mid-week is empty** | Wednesday and Thursday bring only 8% of revenue combined. |
| 🔮 **2025 outlook: about $5.8M (+22%)** | From a seasonal scenario model whose mid case was within 2% of the actual Jun-Dec 2024 total in a backtest. |

<p align="center"><img src="reports/figures/monthly_revenue.png" width="90%" alt="Monthly revenue by year"></p>

<p align="center">
  <img src="reports/figures/product_pareto.png" width="49%" alt="Product line Pareto">
  <img src="reports/figures/cross_sell_lift.png" width="45%" alt="Cross-sell lift heatmap">
</p>

<p align="center"><img src="reports/figures/forecast.png" width="100%" alt="Backtest and 2025 forecast"></p>

## Recommendations

1. **Plan for November:** secure Bottoms and Tops inventory and staffing by September.
2. **Bundle Activewear with Outerwear and Essentials,** and add Essentials as a checkout add-on to Bottoms orders.
3. **Work the $179k on hold** with a weekly review of held orders.
4. **Fill mid-week** with Wednesday/Thursday promotions.
5. **Track against the forecast range,** and update plans early if revenue falls below the low scenario.

## Interactive dashboard

```bash
streamlit run app/dashboard.py
```

Filter by date, product line and order status to update the KPIs, trends, product mix, cross-sell pairs and forecast.

## Methods

- **Data checks:** `priceeach` is capped at 100 in the source system (46% of lines), so the true unit price is recovered as `sales / quantity`.
- **Fair growth comparison:** year-to-date figures are compared on the same months only (Jan-May 2025 vs Jan-May 2024).
- **Market-basket analysis** at the product-line level: support, confidence and lift per pair.
- **Forecasting:** with only 2.4 years of history, a transparent seasonal scenario model (last year's month × {no growth, damped growth, full YTD growth}) is preferred over a complex model that would overfit. It is backtested by pretending it is May 2024.
- **Engineering:** all metrics live in a tested module ([src/store_sales/analysis.py](src/store_sales/analysis.py)) shared by the notebook and the dashboard. CI runs the unit tests and a headless dashboard smoke test.

## Quick start

```bash
git clone https://github.com/ibrahim-abd-elhadi/store-sales-analysis.git
cd store-sales-analysis
pip install -r requirements.txt
pytest -q
streamlit run app/dashboard.py
```

## Project structure

```
├── app/dashboard.py                    # Streamlit + Plotly dashboard with filters
├── data/sales.csv                      # order lines
├── notebooks/store_sales_analysis.ipynb  # full analysis with narrative and recommendations
├── reports/figures/
├── src/store_sales/analysis.py         # KPIs, YoY, product mix, cross-sell, forecast, backtest
└── tests/test_analysis.py
```

## Author

**Ibrahim Abd-Elhady** · [GitHub](https://github.com/ibrahim-abd-elhadi) · [LinkedIn](https://www.linkedin.com/in/ibrahim-abd-elhady)
