import pandas as pd
import plotly.express as px
import streamlit as st

from src.dashboard.utils.db import get_companies


def render() -> None:
    st.title("Cashflow Intelligence")

    try:
        cashflow_df = pd.read_excel("output/cashflow_intelligence.xlsx")
    except FileNotFoundError:
        st.warning("Cashflow intelligence output is missing. Run the ETL load to generate output/cashflow_intelligence.xlsx.")
        return
    except Exception:
        st.warning("Unable to read cashflow intelligence output.")
        return

    if cashflow_df.empty:
        st.warning("Cashflow intelligence output is empty.")
        return

    companies = get_companies()
    if companies.empty:
        st.warning("Company metadata is unavailable.")
        return

    latest = cashflow_df.sort_values(["company_id", "year"]).groupby("company_id", sort=False).last().reset_index()
    latest = latest.merge(
        companies[["company_id", "ticker", "company_name"]],
        on="company_id",
        how="left",
    )
    latest["cfo_quality_label_5yr"] = latest["cfo_quality_label_5yr"].fillna("Unknown")

    st.subheader("Cashflow Quality Summary")
    metrics = st.columns(3)
    metrics[0].metric("Total records", len(cashflow_df))
    metrics[1].metric("Latest distress alerts", int(latest["distress_alert"].sum()))
    metrics[2].metric("Companies covered", int(latest["company_id"].nunique()))

    label_counts = latest["cfo_quality_label_5yr"].value_counts().reset_index()
    label_counts.columns = ["CFO Quality", "Count"]
    fig = px.bar(
        label_counts,
        x="CFO Quality",
        y="Count",
        title="Latest CFO Quality Labels",
        labels={"Count": "Companies", "CFO Quality": "Label"},
    )
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Distress Alert Details")
    alert_df = latest[latest["distress_alert"]].copy()
    if alert_df.empty:
        st.success("No distress alerts were detected in the latest company-year records.")
    else:
        alert_df = alert_df.sort_values(["year", "company_name"], ascending=[False, True])
        st.dataframe(
            alert_df[
                ["ticker", "company_name", "year", "cfo_quality_label_5yr", "fcf_conversion_rate_pct", "distress_reasons"]
            ].rename(
                columns={
                    "ticker": "Ticker",
                    "company_name": "Company",
                    "year": "Year",
                    "cfo_quality_label_5yr": "CFO Quality",
                    "fcf_conversion_rate_pct": "FCF Conversion (%)",
                    "distress_reasons": "Distress Reasons",
                }
            ),
            use_container_width=True,
        )

    st.subheader("Company-level Intelligence")
    selected_company = st.selectbox(
        "Select a company",
        ["All"] + latest["company_name"].fillna("Unknown").astype(str).sort_values().unique().tolist(),
    )
    company_filter = latest if selected_company == "All" else latest[latest["company_name"] == selected_company]
    if company_filter.empty:
        st.info("No data is available for the selected company.")
        return

    st.dataframe(
        company_filter[
            [
                "year",
                "ticker",
                "company_name",
                "net_cash_flow",
                "operating_profit",
                "free_cash_flow",
                "fcf_conversion_rate_pct",
                "cfo_quality_score_5yr",
                "cfo_quality_label_5yr",
                "distress_alert",
                "distress_reasons",
            ]
        ].rename(
            columns={
                "year": "Year",
                "ticker": "Ticker",
                "company_name": "Company",
                "net_cash_flow": "Net Cash Flow",
                "operating_profit": "Operating Profit",
                "free_cash_flow": "Free Cash Flow",
                "fcf_conversion_rate_pct": "FCF Conversion (%)",
                "cfo_quality_score_5yr": "CFO Quality Score",
                "cfo_quality_label_5yr": "CFO Quality Label",
                "distress_alert": "Distress Alert",
                "distress_reasons": "Distress Reasons",
            }
        ),
        use_container_width=True,
    )
