import streamlit as st
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(page_title="Peer Comparison", layout="wide")

st.title("📊 Peer Comparison")

# Load data
df = pd.read_excel("data/financial_ratios.xlsx")

# Remove unwanted columns
df = df.loc[:, ~df.columns.astype(str).str.contains("^Unnamed")]
company_ids = sorted(df["company_id"].unique())

selected_company = st.selectbox(
    "Select Company",
    company_ids
)

company = df[df["company_id"] == selected_company]
latest = company.sort_values("year").iloc[-1]
c1, c2, c3 = st.columns(3)

c1.metric(
    "ROE",
    round(latest["return_on_equity_pct"], 2)
)

c2.metric(
    "Debt/Equity",
    round(latest["debt_to_equity"], 2)
)

c3.metric(
    "Net Profit Margin",
    round(latest["net_profit_margin_pct"], 2)
)
metrics = [
    "return_on_equity_pct",
    "net_profit_margin_pct",
    "operating_profit_margin_pct",
    "interest_coverage",
]

values = [
    latest["return_on_equity_pct"],
    latest["net_profit_margin_pct"],
    latest["operating_profit_margin_pct"],
    latest["interest_coverage"],
]

fig = go.Figure()

fig.add_trace(go.Scatterpolar(
    r=values,
    theta=metrics,
    fill="toself",
    name="Selected Company"
))

fig.update_layout(
    polar=dict(radialaxis=dict(visible=True)),
    showlegend=True
)

st.plotly_chart(fig, use_container_width=True)
st.subheader("Financial Details")

st.dataframe(company)
csv = company.to_csv(index=False)

st.download_button(
    "📥 Download Company Data",
    csv,
    "company_data.csv",
    "text/csv"
)