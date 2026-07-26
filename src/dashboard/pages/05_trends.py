import streamlit as st
import plotly.graph_objects as go
import pandas as pd

from src.dashboard.utils.db import get_companies, get_ratios

TREND_METRICS = [
    ("return_on_equity_pct", "ROE"),
    ("return_on_capital_employed_pct", "ROCE"),
    ("net_profit_margin_pct", "Net Profit Margin"),
    ("debt_to_equity", "D/E"),
    ("revenue_cagr_5yr", "Revenue CAGR 5yr"),
    ("pat_cagr_5yr", "PAT CAGR 5yr"),
    ("operating_profit_margin_pct", "OPM"),
    ("free_cash_flow_cr", "FCF"),
]


def _extract_year(value):
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        import re

        match = re.search(r"(\d{4})", value)
        if match:
            return int(match.group(1))
    return None


def render() -> None:
    st.title("Trends")
    companies = get_companies()
    if companies.empty:
        st.warning("Company metadata not available.")
        return

    search_query = st.text_input("Search by ticker or company name")
    filtered = companies
    if search_query:
        query = str(search_query).strip().upper()
        filtered = companies[
            companies["ticker"].astype(str).str.upper().str.contains(query)
            | companies["company_name"].astype(str).str.upper().str.contains(query)
        ]

    if filtered.empty:
        st.error("Ticker not found — please try another")
        return

    selected_option = st.selectbox(
        "Select company",
        [f"{row['ticker']} | {row['company_name']}" for _, row in filtered.iterrows()],
    )
    ticker = selected_option.split(" | ")[0]
    ratios = get_ratios(ticker)
    if ratios.empty:
        st.warning("No ratio history is available for this company.")
        return

    ratios = ratios.copy()
    ratios["year_int"] = ratios["year"].apply(_extract_year)
    ratios = ratios.sort_values("year_int")
    if ratios["year_int"].isna().all():
        st.warning("Year values are not parseable for this company.")
        return

    metric_choices = [label for _, label in TREND_METRICS]
    selected_metrics = st.multiselect(
        "Select metrics (up to 3)", metric_choices, default=metric_choices[:3]
    )
    if len(selected_metrics) > 3:
        st.warning("Please select up to 3 metrics.")
        selected_metrics = selected_metrics[:3]

    metric_map = {label: metric for metric, label in TREND_METRICS}
    fig = go.Figure()
    for label in selected_metrics:
        metric = metric_map[label]
        if metric not in ratios.columns:
            continue
        series = ratios[["year_int", metric]].dropna(subset=[metric])
        if series.empty:
            continue
        fig.add_trace(
            go.Scatter(
                x=series["year_int"],
                y=series[metric],
                mode="lines+markers",
                name=label,
                text=[f"{((series[metric].pct_change() * 100).round(1)).fillna(0).iloc[i]}%" for i in range(len(series))],
                hovertemplate="Year: %{x}<br>Value: %{y:.2f}<br>YoY: %{text}",
            )
        )

    if not fig.data:
        st.warning("No chartable metrics are available for this company.")
        return

    fig.update_layout(
        title="Trend Analysis",
        xaxis_title="Year",
        yaxis_title="Metric Value",
        legend_title="Metric",
        height=550,
    )
    st.plotly_chart(fig, use_container_width=True)

    if len(ratios) < 10:
        st.info("This company has fewer than 10 years of available data.")
