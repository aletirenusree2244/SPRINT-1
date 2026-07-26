import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
import requests
import streamlit as st
from sqlalchemy import create_engine

from src.etl.loader import get_engine

DB_PATH = os.getenv(
    "NIFTY_DB",
    str(Path(__file__).resolve().parents[3] / "nifty100.db"),
)
DATA_DIR = Path(__file__).resolve().parents[3] / "data"
COMPANY_FILE = DATA_DIR / "companies.xlsx"
SECTOR_FILE = DATA_DIR / "sectors.xlsx"
MARKET_CAP_FILE = DATA_DIR / "market_cap.xlsx"
DOCUMENTS_FILE = DATA_DIR / "documents.xlsx"
PROS_CONS_FILE = DATA_DIR / "prosandcons.xlsx"
PEER_GROUPS_FILE = DATA_DIR / "peer_groups.xlsx"


def _load_sql(query: str, params: Optional[Dict[str, Any]] = None) -> pd.DataFrame:
    eng = get_engine(DB_PATH)
    return pd.read_sql_query(query, eng, params=params or {})


def _load_excel(path: Path, sheet_name=0, header=0) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    try:
        return pd.read_excel(path, sheet_name=sheet_name, header=header)
    except Exception:
        return pd.DataFrame()


def _normalize_ticker(series: pd.Series) -> pd.Series:
    return series.astype(str).str.strip().str.upper()


@st.cache_data(ttl=600)
def get_company_metadata() -> pd.DataFrame:
    df = _load_excel(COMPANY_FILE, sheet_name="Companies", header=1)
    if df.empty:
        return df
    df = df.rename(columns={
        "id": "ticker",
        "company_name": "company_name",
        "about_company": "about_company",
        "company_logo": "company_logo",
        "website": "website",
        "nse_profile": "nse_profile",
        "bse_profile": "bse_profile",
        "face_value": "face_value",
        "book_value": "book_value",
        "roce_percentage": "roce_percentage",
        "roe_percentage": "roe_percentage",
    })
    if "ticker" in df.columns:
        df["ticker"] = _normalize_ticker(df["ticker"])
    return df


@st.cache_data(ttl=600)
def get_company_sector_metadata() -> pd.DataFrame:
    df = _load_excel(SECTOR_FILE, sheet_name="Sheet1", header=0)
    if df.empty:
        return df
    df = df.rename(columns={"company_id": "ticker"})
    if "ticker" in df.columns:
        df["ticker"] = _normalize_ticker(df["ticker"])
    return df


@st.cache_data(ttl=600)
def get_companies() -> pd.DataFrame:
    companies = _load_sql("SELECT * FROM companies ORDER BY name")
    if companies.empty:
        return companies
    sectors = _load_sql("SELECT sector_id, name AS sector FROM sectors")
    companies = companies.merge(sectors, on="sector_id", how="left")

    metadata = get_company_metadata()
    if not metadata.empty:
        companies = companies.merge(
            metadata[
                [
                    "ticker",
                    "company_name",
                    "about_company",
                    "company_logo",
                    "website",
                    "nse_profile",
                    "bse_profile",
                    "face_value",
                    "book_value",
                ]
            ],
            on="ticker",
            how="left",
        )

    sector_meta = get_company_sector_metadata()
    if not sector_meta.empty:
        companies = companies.merge(
            sector_meta[["ticker", "broad_sector", "sub_sector", "market_cap_category"]],
            on="ticker",
            how="left",
        )
    return companies


@st.cache_data(ttl=600)
def get_sectors() -> pd.DataFrame:
    return _load_sql("SELECT * FROM sectors ORDER BY name")


@st.cache_data(ttl=600)
def get_financial_ratios_by_year(year: int) -> pd.DataFrame:
    query = "SELECT fr.*, c.name as company_name, c.ticker FROM financial_ratios fr JOIN companies c ON fr.company_id = c.company_id WHERE fr.year = :year"
    return _load_sql(query, {"year": year})


@st.cache_data(ttl=600)
def get_latest_financial_ratios() -> pd.DataFrame:
    query = "SELECT fr.*, c.name as company_name, c.ticker FROM financial_ratios fr JOIN companies c ON fr.company_id = c.company_id JOIN (SELECT company_id, MAX(year) AS max_year FROM financial_ratios GROUP BY company_id) latest ON latest.company_id = fr.company_id AND latest.max_year = fr.year"
    return _load_sql(query)


@st.cache_data(ttl=600)
def get_ratios(ticker: str, year: Optional[int] = None) -> pd.DataFrame:
    ticker = str(ticker).strip().upper()
    query = "SELECT fr.* FROM financial_ratios fr JOIN companies c ON fr.company_id = c.company_id WHERE c.ticker = :ticker"
    params = {"ticker": ticker}
    if year is not None:
        query += " AND fr.year = :year"
        params["year"] = year
    query += " ORDER BY fr.year DESC"
    return _load_sql(query, params)


@st.cache_data(ttl=600)
def get_pl(ticker: str) -> pd.DataFrame:
    ticker = str(ticker).strip().upper()
    query = "SELECT pl.* FROM profitandloss pl JOIN companies c ON pl.company_id = c.company_id WHERE c.ticker = :ticker ORDER BY pl.year DESC"
    return _load_sql(query, {"ticker": ticker})


@st.cache_data(ttl=600)
def get_bs(ticker: str) -> pd.DataFrame:
    ticker = str(ticker).strip().upper()
    query = "SELECT bs.* FROM balancesheet bs JOIN companies c ON bs.company_id = c.company_id WHERE c.ticker = :ticker ORDER BY bs.year DESC"
    return _load_sql(query, {"ticker": ticker})


@st.cache_data(ttl=600)
def get_cf(ticker: str) -> pd.DataFrame:
    ticker = str(ticker).strip().upper()
    query = "SELECT cf.* FROM cashflow cf JOIN companies c ON cf.company_id = c.company_id WHERE c.ticker = :ticker ORDER BY cf.year DESC"
    return _load_sql(query, {"ticker": ticker})


@st.cache_data(ttl=600)
def get_peer_group_names() -> List[str]:
    df = _load_excel(PEER_GROUPS_FILE, sheet_name="Sheet1", header=0)
    if df.empty or "peer_group_name" not in df.columns:
        return []
    return sorted(df["peer_group_name"].dropna().astype(str).unique().tolist())


@st.cache_data(ttl=600)
def get_peer_group_members(group_name: str) -> pd.DataFrame:
    df = _load_excel(PEER_GROUPS_FILE, sheet_name="Sheet1", header=0)
    if df.empty or "peer_group_name" not in df.columns:
        return df
    df = df[df["peer_group_name"].astype(str).str.strip().str.lower() == str(group_name).strip().lower()].copy()
    df = df.rename(columns={"company_id": "ticker"})
    df["ticker"] = _normalize_ticker(df["ticker"])
    if "is_benchmark" in df.columns:
        df["is_benchmark"] = df["is_benchmark"].astype(bool)
    else:
        df["is_benchmark"] = False
    return df


@st.cache_data(ttl=600)
def get_latest_market_cap() -> pd.DataFrame:
    df = _load_excel(MARKET_CAP_FILE, sheet_name="Sheet1", header=0)
    if df.empty:
        return df
    df = df.rename(columns={"company_id": "ticker", "market_cap_crore": "market_cap_crore", "pe_ratio": "pe", "pb_ratio": "pb", "ev_ebitda": "ev_ebitda", "dividend_yield_pct": "dividend_yield_pct"})
    df["ticker"] = _normalize_ticker(df["ticker"])
    if "year" not in df.columns:
        return df
    df = df.sort_values(["ticker", "year"]).groupby("ticker", sort=False).last().reset_index()
    return df


@st.cache_data(ttl=600)
def get_valuation(ticker: str) -> pd.DataFrame:
    ticker = str(ticker).strip().upper()
    df = _load_excel(MARKET_CAP_FILE, sheet_name="Sheet1", header=0)
    if df.empty:
        return df
    df = df.rename(columns={"company_id": "ticker"})
    df["ticker"] = _normalize_ticker(df["ticker"])
    return df.loc[df["ticker"] == ticker].sort_values("year", ascending=False)


@st.cache_data(ttl=600)
def get_documents() -> pd.DataFrame:
    df = _load_excel(DOCUMENTS_FILE, sheet_name="Documents", header=1)
    if df.empty:
        return df
    df = df.rename(columns={"id": "id", "company_id": "ticker", "Year": "year", "Annual_Report": "annual_report"})
    if "ticker" in df.columns:
        df["ticker"] = _normalize_ticker(df["ticker"])
    return df


@st.cache_data(ttl=600)
def get_prosandcons() -> pd.DataFrame:
    df = _load_excel(PROS_CONS_FILE, sheet_name="Pros & Cons", header=1)
    if df.empty:
        return df
    df = df.rename(columns={"id": "id", "company_id": "ticker", "pros": "pros", "cons": "cons"})
    if "ticker" in df.columns:
        df["ticker"] = _normalize_ticker(df["ticker"])
    return df


@st.cache_data(ttl=600)
def check_url(url: str) -> bool:
    if not isinstance(url, str) or not url.strip():
        return False
    try:
        response = requests.head(url, allow_redirects=True, timeout=5)
        if response.status_code == 405:
            response = requests.get(url, stream=True, timeout=5)
        return 200 <= response.status_code < 400
    except Exception:
        return False
