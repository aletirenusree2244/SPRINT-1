import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

from src.dashboard.utils.db import get_companies, get_ratios, get_pl, get_prosandcons


def _safe_value(value):
    if value is None or (isinstance(value, float) and (value != value)):
        return "N/A"
    return round(value, 2) if isinstance(value, (int, float)) else value


def _split_text(text):
    if not isinstance(text, str) or not text.strip():
        return []
    lines = []
    for sep in ["\n", ";"]:
        if sep in text:
            pieces = [part.strip() for part in text.split(sep) if part.strip()]
            if len(pieces) > 1:
                return pieces
    return [text.strip()]


def render() -> None:
    st.title("Company Profile")
    companies = get_companies()
    if companies.empty:
        st.warning("Company metadata is unavailable.")
        return

    search_query = st.text_input("Search by ticker or company name")
    filtered = companies
    if search_query:
        query = str(search_query).strip().upper()
        filtered = companies[
            companies["ticker"].astype(str).str.upper().str.contains(query)
            | companies["company_name"].astype(str).str.upper().str.contains(query)
        ]

    options = [f"{row['ticker']} | {row['company_name']}" for _, row in filtered.iterrows()]
    if not options:
        st.error("Ticker not found — please try another")
        return

    selected = st.selectbox("Select company", options)
    ticker = selected.split(" | ")[0]
    company = companies[companies["ticker"] == ticker].iloc[0]

    ratios = get_ratios(ticker)
    if ratios.empty:
        st.warning("No financial ratios are available for this company.")
        return

    latest = ratios.iloc[0]
    pl = get_pl(ticker)
    pl = pl.sort_values("year") if not pl.empty else pl

    st.subheader(f"{company['company_name']} ({ticker})")
    st.write(
        f"**Sector:** {company.get('sector', 'N/A')}  \
**Sub-sector:** {company.get('sub_sector', 'N/A')}  \
**About:** {company.get('about_company', 'No description available.')}"
    )

    metric_cols = st.columns(6)
    metric_cols[0].metric("ROE", _safe_value(latest.get("return_on_equity_pct")))
    metric_cols[1].metric("ROCE", _safe_value(latest.get("return_on_capital_employed_pct")))
    metric_cols[2].metric("Net Profit Margin", _safe_value(latest.get("net_profit_margin_pct")))
    metric_cols[3].metric("D/E", _safe_value(latest.get("debt_to_equity")))
    metric_cols[4].metric("Revenue CAGR 5yr", _safe_value(latest.get("revenue_cagr_5yr")))
    metric_cols[5].metric("FCF (latest year)", _safe_value(latest.get("free_cash_flow_cr")))

    if not pl.empty:
        st.subheader("Revenue and Profit History")
        revenue_series = pl["sales"]
        profit_series = pl.get("operating_profit", pd.Series(dtype=float))
        chart_df = pl[["year"]].copy()
        chart_df["Revenue"] = revenue_series
        chart_df["Profit"] = profit_series
        fig = px.bar(
            chart_df,
            x="year",
            y=["Revenue", "Profit"],
            title="Revenue and Operating Profit over time",
            labels={"value": "Crore", "year": "Year", "variable": "Metric"},
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Profit and loss history is not available for this company.")

    if "return_on_equity_pct" in ratios.columns or "return_on_capital_employed_pct" in ratios.columns:
        st.subheader("ROE and ROCE Trend")
        trend = ratios.sort_values("year")
        fig = go.Figure()
        if "return_on_equity_pct" in trend.columns:
            fig.add_trace(
                go.Scatter(
                    x=trend["year"],
                    y=trend["return_on_equity_pct"],
                    mode="lines+markers",
                    name="ROE",
                )
            )
        if "return_on_capital_employed_pct" in trend.columns:
            fig.add_trace(
                go.Scatter(
                    x=trend["year"],
                    y=trend["return_on_capital_employed_pct"],
                    mode="lines+markers",
                    name="ROCE",
                    yaxis="y2",
                )
            )
        fig.update_layout(
            xaxis_title="Year",
            yaxis_title="ROE (%)",
            legend_title="Metric",
            yaxis2=dict(title="ROCE (%)", overlaying="y", side="right"),
        )
        st.plotly_chart(fig, use_container_width=True)

    pros_cons = get_prosandcons()
    company_pros = pros_cons[pros_cons["ticker"] == ticker]
    if not company_pros.empty:
        st.subheader("Pros and Cons")
        row = company_pros.iloc[0]
        pros = _split_text(row.get("pros", ""))
        cons = _split_text(row.get("cons", ""))
        cols = st.columns(2)
        with cols[0]:
            st.markdown("**Pros**")
            for item in pros:
                st.markdown(f":white_check_mark: {item}")
        with cols[1]:
            st.markdown("**Cons**")
            for item in cons:
                st.markdown(f":x: {item}")
    else:
        st.info("Pros and cons are not available for this company.")
