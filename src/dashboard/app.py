import streamlit as st

from src.dashboard.pages import (
    home,
    profile,
    screener,
    peers,
    trends,
    sectors,
    capital,
    reports,
    cashflow_intelligence,
)

from src.dashboard.utils.db import get_companies, get_sectors

st.set_page_config(
    page_title="Nifty 100 Analytics",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.sidebar.title("Nifty 100 Analytics")
page = st.sidebar.radio(
    "Navigation",
    [
        "Home",
        "Profile",
        "Screener",
        "Peers",
        "Trends",
        "Sectors",
        "Capital",
        "Cashflow Intelligence",
        "Reports",
    ],
)

with st.sidebar.expander("Data summary", expanded=False):
    companies = get_companies()
    sectors = get_sectors()
    st.write(f"Companies: {len(companies)}")
    st.write(f"Sectors: {len(sectors)}")

if page == "Home":
    home()
elif page == "Profile":
    profile()
elif page == "Screener":
    screener()
elif page == "Peers":
    peers()
elif page == "Trends":
    trends()
elif page == "Sectors":
    sectors()
elif page == "Capital":
    capital()
elif page == "Cashflow Intelligence":
    cashflow_intelligence()
elif page == "Reports":
    reports()
