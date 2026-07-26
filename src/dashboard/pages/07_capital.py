import streamlit as st
import pandas as pd
import plotly.express as px

from src.dashboard.utils.db import get_companies


def render() -> None:
    st.title("Capital Allocation")
    try:
        capital_df = pd.read_csv("output/capital_allocation.csv")
    except FileNotFoundError:
        st.warning("Capital allocation CSV is missing.")
        return

    if capital_df.empty:
        st.warning("No capital allocation data is available.")
        return

    companies = get_companies()
    if companies.empty:
        st.warning("Company metadata is unavailable.")
        return

    latest = capital_df.sort_values(["company_id", "year"]).groupby("company_id", sort=False).last().reset_index()
    latest = latest.merge(
        companies[["company_id", "ticker", "company_name"]],
        on="company_id",
        how="left",
    )
    latest["pattern_label"] = latest["pattern_label"].fillna("Unknown")

    st.subheader("Capital Allocation Treemap")
    fig = px.treemap(
        latest,
        path=["pattern_label", "company_name"],
        values=[1] * len(latest),
        color="pattern_label",
        title="Companies grouped by capital allocation pattern",
    )
    st.plotly_chart(fig, use_container_width=True)

    pattern = st.selectbox("Select capital allocation pattern", sorted(latest["pattern_label"].unique()))
    companies_in_pattern = latest[latest["pattern_label"] == pattern].copy()
    if companies_in_pattern.empty:
        st.info("No companies are assigned to this pattern.")
        return

    st.subheader(f"Companies in {pattern}")
    st.dataframe(
        companies_in_pattern[["ticker", "company_name", "year"]].rename(
            columns={"ticker": "Ticker", "company_name": "Company", "year": "Year"}
        ),
        use_container_width=True,
    )
