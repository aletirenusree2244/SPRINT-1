import streamlit as st
import pandas as pd

st.set_page_config(page_title="Company Profile", layout="wide")

st.title("🏢 Company Profile")

# Load data
df = pd.read_excel("data/financial_ratios.xlsx")
st.subheader("🔍 Search Company")

company_id = st.number_input(
    "Enter Company ID",
    min_value=1,
    step=1
)

company = df[df["company_id"] == company_id]

# Remove unwanted columns
df = df.loc[:, ~df.columns.astype(str).str.contains("^Unnamed")]

# Company ID selector
company_ids = sorted(df["company_id"].unique())

selected_company = st.selectbox(
    "Select Company ID",
    company_ids
)

company = df[df["company_id"] == selected_company]
latest = company.sort_values("year").iloc[-1]

col1, col2, col3 = st.columns(3)

col1.metric(
    "ROE",
    round(latest["return_on_equity_pct"], 2)
)

col2.metric(
    "Net Profit Margin",
    round(latest["net_profit_margin_pct"], 2)
)

col3.metric(
    "Debt to Equity",
    round(latest["debt_to_equity"], 2)
)
import plotly.express as px

fig = px.line(
    company,
    x="year",
    y=["free_cash_flow_cr", "cash_from_operations_cr"],
    markers=True,
    title="Cash Flow Trend"
)

st.plotly_chart(fig, use_container_width=True)
st.subheader("Financial History")

st.dataframe(company)