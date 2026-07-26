import streamlit as st
import pandas as pd

st.set_page_config(page_title="Stock Screener", layout="wide")

st.title("📊 Stock Screener")

# Load data
df = pd.read_excel("data/financial_ratios.xlsx")

# Remove unwanted columns
df = df.loc[:, ~df.columns.astype(str).str.contains("^Unnamed")]
st.sidebar.header("Filter Companies")

roe = st.sidebar.slider("Minimum ROE", 0.0, 100.0, 15.0)

de = st.sidebar.slider("Maximum Debt to Equity", 0.0, 5.0, 1.0)

npm = st.sidebar.slider("Minimum Net Profit Margin", 0.0, 100.0, 10.0)

fcf = st.sidebar.number_input("Minimum Free Cash Flow", value=0.0)
filtered = df[
    (df["return_on_equity_pct"] >= roe) &
    (df["debt_to_equity"] <= de) &
    (df["net_profit_margin_pct"] >= npm) &
    (df["free_cash_flow_cr"] >= fcf)
]
st.subheader(f"Matching Companies: {len(filtered)}")
st.dataframe(filtered)
csv = filtered.to_csv(index=False)

st.download_button(
    label="📥 Download CSV",
    data=csv,
    file_name="screener_output.csv",
    mime="text/csv"
)