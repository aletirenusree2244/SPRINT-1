import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from src.dashboard.utils.db import get_companies, get_peer_group_names, get_peer_group_members, get_ratios

METRICS = [
    ("return_on_equity_pct", "ROE", True),
    ("return_on_capital_employed_pct", "ROCE", True),
    ("net_profit_margin_pct", "Net Profit Margin", True),
    ("debt_to_equity", "D/E", False),
    ("free_cash_flow_cr", "FCF", True),
    ("pat_cagr_5yr", "PAT CAGR 5yr", True),
    ("revenue_cagr_5yr", "Revenue CAGR 5yr", True),
    ("composite_quality_score", "Quality Score", True),
]


def _normalize(series, ascending=True):
    values = pd.to_numeric(series, errors="coerce")
    if values.dropna().empty:
        return pd.Series(0.5, index=series.index)
    if not ascending:
        values = -values
    low = values.min()
    high = values.max()
    if low == high or pd.isna(low) or pd.isna(high):
        return pd.Series(0.5, index=series.index)
    normalized = (values - low) / (high - low)
    return normalized.fillna(0.0)


def _build_latest_metrics(tickers):
    rows = []
    for ticker in tickers:
        ratios = get_ratios(ticker)
        if ratios.empty:
            continue
        row = ratios.iloc[0]
        entry = {"ticker": ticker}
        for metric, _, _ in METRICS:
            entry[metric] = row.get(metric)
        rows.append(entry)
    return pd.DataFrame(rows)


def render() -> None:
    st.title("Peers")
    group_names = get_peer_group_names()
    if not group_names:
        st.warning("No peer groups are available.")
        return

    group_name = st.selectbox("Select peer group", group_names)
    members = get_peer_group_members(group_name)
    if members.empty:
        st.warning(f"No members found for peer group {group_name}.")
        return

    companies = get_companies().set_index("ticker")
    member_tickers = members["ticker"].tolist()
    metrics_df = _build_latest_metrics(member_tickers)
    if metrics_df.empty:
        st.warning("No financial ratios are available for this peer group.")
        return

    metrics_df = metrics_df.merge(
        companies[["company_name"]], left_on="ticker", right_index=True, how="left"
    )
    benchmark = members[members["is_benchmark"] == True]
    benchmark_ticker = benchmark["ticker"].iloc[0] if not benchmark.empty else member_tickers[0]

    selected_ticker = st.selectbox(
        "Select benchmark company",
        metrics_df["ticker"].tolist(),
        index=metrics_df[metrics_df["ticker"] == benchmark_ticker].index[0] if benchmark_ticker in metrics_df["ticker"].values else 0,
    )

    company_metric = metrics_df[metrics_df["ticker"] == selected_ticker].iloc[0]
    peer_avg = metrics_df.mean(numeric_only=True)

    labels = [label for _, label, _ in METRICS]
    company_values = []
    peer_values = []
    for metric, _, ascending in METRICS:
        series = metrics_df[metric]
        normalized = _normalize(series, ascending=ascending)
        company_values.append(float(normalized.loc[metrics_df[metrics_df["ticker"] == selected_ticker].index[0]]))
        peer_values.append(float(normalized.mean()))

    fig = go.Figure()
    fig.add_trace(
        go.Scatterpolar(
            r=company_values,
            theta=labels,
            fill="toself",
            name=selected_ticker,
        )
    )
    fig.add_trace(
        go.Scatterpolar(
            r=peer_values,
            theta=labels,
            fill="toself",
            name=f"{group_name} average",
            line=dict(dash="dash"),
        )
    )
    fig.update_layout(polar=dict(radialaxis=dict(visible=True, range=[0, 1])), showlegend=True)
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Peer Group KPI Table")
    kpi_columns = ["ticker", "company_name"] + [metric for metric, _, _ in METRICS]
    table = metrics_df[kpi_columns].copy()
    table = table.rename(columns={
        "ticker": "Ticker",
        "company_name": "Company",
        "return_on_equity_pct": "ROE",
        "return_on_capital_employed_pct": "ROCE",
        "net_profit_margin_pct": "NPM",
        "debt_to_equity": "D/E",
        "free_cash_flow_cr": "FCF",
        "pat_cagr_5yr": "PAT CAGR 5yr",
        "revenue_cagr_5yr": "Revenue CAGR 5yr",
        "composite_quality_score": "Quality Score",
    })

    def _highlight(row):
        return [
            "background-color: #cff4fc" if row["Ticker"] == selected_ticker else ""
            for _ in row
        ]

    st.dataframe(table.style.apply(_highlight, axis=1), use_container_width=True)
