import os
import sqlite3
from pathlib import Path
from typing import Dict, Optional

import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
OUTPUT_DIR = Path(__file__).resolve().parents[2] / "output"
DB_PATH = Path(__file__).resolve().parents[2] / "nifty100.db"
MARKET_CAP_FILE = DATA_DIR / "market_cap.xlsx"
COMPANY_FILE = DATA_DIR / "companies.xlsx"


def _safe_float(value) -> Optional[float]:
    try:
        if value is None:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _normalize_company_sheet(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    rename_map = {}
    if "company_id" in df.columns:
        rename_map["company_id"] = "ticker"
    elif "id" in df.columns:
        rename_map["id"] = "ticker"
    df = df.rename(columns=rename_map)
    if "ticker" in df.columns:
        if df["ticker"].ndim == 1:
            df["ticker"] = df["ticker"].astype(str).str.strip().str.upper()
        else:
            df["ticker"] = df["ticker"].iloc[:, 0].astype(str).str.strip().str.upper()
    return df


def build_valuation_summary() -> pd.DataFrame:
    if not MARKET_CAP_FILE.exists():
        raise FileNotFoundError(f"Market cap file not found: {MARKET_CAP_FILE}")

    market_cap_df = pd.read_excel(MARKET_CAP_FILE, sheet_name="Sheet1", header=0)
    market_cap_df = _normalize_company_sheet(market_cap_df)
    market_cap_df["market_cap_crore"] = market_cap_df.get("market_cap_crore").apply(_safe_float)
    market_cap_df["pe_ratio"] = market_cap_df.get("pe_ratio").apply(_safe_float)
    market_cap_df["pb_ratio"] = market_cap_df.get("pb_ratio").apply(_safe_float)
    market_cap_df["ev_ebitda"] = market_cap_df.get("ev_ebitda").apply(_safe_float)

    latest_year = market_cap_df["year"].max()
    latest = market_cap_df[market_cap_df["year"] == latest_year].copy()
    if latest.empty:
        raise ValueError("No latest-year market cap data found.")

    company_meta = pd.read_excel(COMPANY_FILE, sheet_name="Companies", header=1)
    company_meta = _normalize_company_sheet(company_meta)
    if "company_name" not in company_meta.columns:
        company_meta["company_name"] = company_meta["ticker"]

    # Load DB company and cashflow metadata
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database file not found: {DB_PATH}")

    with sqlite3.connect(DB_PATH) as conn:
        companies = pd.read_sql_query(
            "SELECT company_id, ticker, name AS company_name, sector_id FROM companies",
            conn,
        )
        sectors = pd.read_sql_query("SELECT sector_id, name AS sector FROM sectors", conn)
        cashflow = pd.read_sql_query(
            "SELECT company_id, year, net_cash FROM cashflow ORDER BY company_id, year",
            conn,
        )

    companies["ticker"] = companies["ticker"].astype(str).str.strip().str.upper()
    latest_cashflow = cashflow.sort_values(["company_id", "year"]).groupby("company_id", sort=False).last().reset_index()
    latest = latest.merge(companies[["company_id", "ticker", "company_name", "sector_id"]], on="ticker", how="left")
    latest = latest.merge(sectors, on="sector_id", how="left")
    latest = latest.merge(latest_cashflow[["company_id", "net_cash"]], on="company_id", how="left")

    latest["fcf_yield_pct"] = latest.apply(
        lambda row: None
        if row["market_cap_crore"] in (None, 0) or row.get("net_cash") is None
        else (row["net_cash"] / row["market_cap_crore"]) * 100,
        axis=1,
    )

    sector_medians = (
        latest.groupby("sector")["pe_ratio"].median().reset_index().rename(columns={"pe_ratio": "sector_median_pe"})
        if "sector" in latest.columns and not latest["sector"].isna().all()
        else pd.DataFrame({"sector": [None], "sector_median_pe": [None]})
    )

    df = latest.merge(sector_medians, on="sector", how="left")
    df["pe_vs_sector_median_pct"] = df.apply(
        lambda row: None
        if row["pe_ratio"] in (None,) or row["sector_median_pe"] in (None, 0)
        else (row["pe_ratio"] / row["sector_median_pe"] - 1) * 100,
        axis=1,
    )

    def _flag(row):
        if row["pe_ratio"] is None or row["sector_median_pe"] is None:
            return "Fair"
        if row["pe_ratio"] > row["sector_median_pe"] * 1.5:
            return "Caution"
        if row["pe_ratio"] < row["sector_median_pe"] * 0.7:
            return "Discount"
        return "Fair"

    df["flag"] = df.apply(_flag, axis=1)

    out_cols = [
        "ticker",
        "company_name",
        "sector",
        "pe_ratio",
        "pb_ratio",
        "ev_ebitda",
        "fcf_yield_pct",
        "sector_median_pe",
        "pe_vs_sector_median_pct",
        "flag",
    ]

    df = df[out_cols].rename(
        columns={
            "ticker": "company_id",
            "company_name": "company_name",
            "pe_ratio": "P/E",
            "pb_ratio": "P/B",
            "ev_ebitda": "EV/EBITDA",
            "fcf_yield_pct": "FCF_yield_pct",
            "sector_median_pe": "5yr_median_PE",
            "pe_vs_sector_median_pct": "PE_vs_sector_median_pct",
        }
    )
    return df


def export_valuation_outputs(
    output_xlsx: Optional[Path] = None,
    output_csv: Optional[Path] = None,
) -> Dict[str, Path]:
    OUTPUT_DIR.mkdir(exist_ok=True)
    output_xlsx = output_xlsx or OUTPUT_DIR / "valuation_summary.xlsx"
    output_csv = output_csv or OUTPUT_DIR / "valuation_flags.csv"

    summary = build_valuation_summary()
    summary.to_excel(output_xlsx, index=False)
    flags = summary[summary["flag"].isin(["Caution", "Discount"])].copy()
    flags.to_csv(output_csv, index=False)
    return {"xlsx": output_xlsx, "csv": output_csv}


if __name__ == "__main__":
    paths = export_valuation_outputs()
    print(f"Written valuation summary to {paths['xlsx']}")
    print(f"Written valuation flags to {paths['csv']}")
