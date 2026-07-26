import streamlit as st
from functools import lru_cache

from src.dashboard.utils.db import get_companies, get_documents, check_url


def _search_companies(companies, query):
    if not query:
        return companies
    q = str(query).strip().upper()
    return companies[
        companies["ticker"].astype(str).str.upper().str.contains(q)
        | companies["company_name"].astype(str).str.upper().str.contains(q)
    ]


@lru_cache(maxsize=256)
def _check_url_cached(url: str) -> bool:
    return check_url(url)


def render() -> None:
    st.title("Annual Reports")
    companies = get_companies()
    if companies.empty:
        st.warning("Company list is unavailable.")
        return

    search = st.text_input("Search by ticker or company name")
    filtered = _search_companies(companies, search)
    if filtered.empty:
        st.error("Ticker not found — please try another")
        return

    selection = st.selectbox(
        "Select company",
        [f"{row['ticker']} | {row['company_name']}" for _, row in filtered.iterrows()],
    )
    ticker = selection.split(" | ")[0]
    docs = get_documents()
    docs = docs[docs["ticker"] == ticker]
    docs = docs[docs["doc_type"] == "annual_report"] if "doc_type" in docs.columns else docs

    if docs.empty:
        st.info("No annual reports are available for this company.")
        return

    st.subheader(f"Annual Reports for {ticker}")
    docs = docs.sort_values("year", ascending=False)
    for _, row in docs.iterrows():
        url = row.get("annual_report")
        year = row.get("year")
        available = _check_url_cached(str(url)) if url else False
        if available:
            st.markdown(f"- [{year}]({url})")
        else:
            st.markdown(f"- {year} — **Report unavailable**", unsafe_allow_html=True)
