import streamlit as st
import pandas as pd
import plotly.express as px

from src.dashboard.utils.db import get_companies, get_latest_market_cap
from src.screener.engine import build_screener_dataframe


def _extract_latest(df: pd.DataFrame) -> pd.DataFrame:
    return df.sort_values(["company_id", "year"]).groupby("company_id", sort=False).last().reset_index()


def render() -> None:
    st.title("Sectors")
    companies = get_companies()
    if companies.empty or "broad_sector" not in companies.columns:
        st.warning("Sector metadata is unavailable.")
        return

    sector_name = st.selectbox(
        "Select broad sector",
        sorted(companies["broad_sector"].dropna().unique().tolist()),
    )

    screener_df = build_screener_dataframe()
    if screener_df.empty:
        st.warning("Screener data is unavailable.")
        return

    latest = _extract_latest(screener_df)
    market_cap = get_latest_market_cap()
    if not market_cap.empty:
        latest = latest.merge(market_cap[["ticker", "market_cap_crore"]], on="ticker", how="left")

    latest = latest.merge(
        companies[["ticker", "company_name", "broad_sector", "sub_sector"]],
        on="ticker",
        how="left",
    )
    latest = latest[latest["broad_sector"] == sector_name]
    if latest.empty:
        st.warning(f"No companies found for sector {sector_name}.")
        return

    st.subheader("Sector Bubble Chart")
    bubble = latest.copy()
    bubble["market_cap_crore"] = bubble["market_cap_crore"].fillna(0)
    fig = px.scatter(
        bubble,
        x="sales",
        y="return_on_equity_pct",
        size="market_cap_crore",
        color="sub_sector",
        hover_name="company_name",
        labels={
            "sales": "Revenue",
            "return_on_equity_pct": "ROE",
            "market_cap_crore": "Market Cap (crore)",
            "sub_sector": "Sub-sector",
        },
        title=f"Revenue vs ROE for {sector_name}",
        size_max=60,
    )
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Sector Median KPIs")
    kpis = ["return_on_equity_pct", "revenue_cagr_5yr", "pat_cagr_5yr", "operating_profit_margin_pct", "pe"]
    median_df = latest[kpis].median().reset_index()
    median_df.columns = ["Metric", "Median"]
    fig2 = px.bar(
        median_df,
        x="Metric",
        y="Median",
        title=f"Median KPIs for {sector_name}",
        text_auto=True,
    )
    st.plotly_chart(fig2, use_container_width=True)
