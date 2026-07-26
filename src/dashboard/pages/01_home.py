import streamlit as st
import plotly.express as px

from src.dashboard.utils.db import get_companies, get_financial_ratios_by_year

YEAR_OPTIONS = [2019, 2020, 2021, 2022, 2023, 2024]


def _safe_mean(series):
    values = series.dropna()
    return float(values.mean()) if not values.empty else None


def _safe_median(series):
    values = series.dropna()
    return float(values.median()) if not values.empty else None


def _format_number(value, decimals=2):
    if value is None or (isinstance(value, float) and (value != value)):
        return "N/A"
    return f"{value:,.{decimals}f}"


def render() -> None:
    st.title("Home")
    st.markdown("## Nifty 100 Analytics Dashboard")
    year = st.sidebar.selectbox("Select Year", YEAR_OPTIONS, index=len(YEAR_OPTIONS) - 1)

    companies = get_companies()
    ratios = get_financial_ratios_by_year(year)

    if ratios.empty:
        st.warning(f"No financial ratio data found for {year}.")
        return

    merged = ratios.merge(companies, on="company_id", how="left")
    total_companies = merged["company_id"].nunique()
    avg_roe = _safe_mean(merged["return_on_equity_pct"])
    median_pe = _safe_median(merged["pe"])
    median_de = _safe_median(merged["debt_to_equity"])
    median_revenue_cagr = _safe_median(merged["revenue_cagr_5yr"])
    debt_free_count = int(merged.loc[merged["debt_to_equity"] == 0, "company_id"].nunique())

    kpi_cols = st.columns(6)
    kpi_cols[0].metric("Average ROE", _format_number(avg_roe))
    kpi_cols[1].metric("Median P/E", _format_number(median_pe))
    kpi_cols[2].metric("Median D/E", _format_number(median_de))
    kpi_cols[3].metric("Total Companies", total_companies)
    kpi_cols[4].metric("Median Revenue CAGR 5yr", _format_number(median_revenue_cagr))
    kpi_cols[5].metric("Debt-Free Companies", debt_free_count)

    st.markdown("---")
    st.subheader("Sector Breakdown")
    sector_counts = (
        companies.dropna(subset=["sector"]) \
        .groupby("sector", sort=False)["company_id"] \
        .nunique() \
        .reset_index(name="count")
        .sort_values("count", ascending=False)
    )

    if sector_counts.empty:
        st.warning("No sector data available.")
    else:
        fig = px.pie(
            sector_counts,
            names="sector",
            values="count",
            hole=0.45,
            title="Company Count by Sector",
        )
        fig.update_traces(textposition="inside", textinfo="percent+label")
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Top 5 Companies by Quality Score")
    top_quality = (
        merged.sort_values("composite_quality_score", ascending=False)
        .drop_duplicates(subset=["company_id"])
        .head(5)
    )
    if top_quality.empty:
        st.info("No quality score data available for the selected year.")
    else:
        st.dataframe(
            top_quality[
                ["ticker", "company_name", "sector", "composite_quality_score", "return_on_equity_pct", "pe"]
            ].rename(
                columns={
                    "ticker": "Ticker",
                    "company_name": "Company",
                    "sector": "Sector",
                    "composite_quality_score": "Quality Score",
                    "return_on_equity_pct": "ROE",
                    "pe": "P/E",
                }
            ),
            use_container_width=True,
        )
