import csv
import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd

from src.analytics.cashflow import cfo_quality_score, capex_intensity
from src.analytics.cagr import revenue_cagr, pat_cagr, eps_cagr

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
OUTPUT_DIR = Path(__file__).resolve().parents[2] / "output"
COMPANIES_FILE = DATA_DIR / "companies.xlsx"

PRO_RULES = [
    {
        "id": 1,
        "type": "pro",
        "text": "Consistently high return on equity above 20% demonstrates exceptional capital efficiency",
        "confidence": 80,
        "check": lambda row: row.get("roe_years_above_20", 0) >= 3,
    },
    {
        "id": 2,
        "type": "pro",
        "text": "Strong free cash flow generation over 5 years signals healthy business fundamentals",
        "confidence": 85,
        "check": lambda row: row.get("fcf_positive_years", 0) >= 5,
    },
    {
        "id": 3,
        "type": "pro",
        "text": "Debt-free balance sheet provides financial flexibility and eliminates interest burden",
        "confidence": 90,
        "check": lambda row: row.get("de_latest") == 0,
    },
    {
        "id": 4,
        "type": "pro",
        "text": "Revenue growing at above 15% CAGR over 5 years reflects strong business momentum",
        "confidence": 85,
        "check": lambda row: row.get("revenue_cagr_5yr") is not None and row["revenue_cagr_5yr"] > 15,
    },
    {
        "id": 5,
        "type": "pro",
        "text": "Operating profit margin above 25% indicates strong pricing power and cost discipline",
        "confidence": 75,
        "check": lambda row: row.get("latest_opm") is not None and row["latest_opm"] > 25,
    },
    {
        "id": 6,
        "type": "pro",
        "text": "Net profit compounding at above 20% over 5 years creates significant shareholder value",
        "confidence": 85,
        "check": lambda row: row.get("pat_cagr_5yr") is not None and row["pat_cagr_5yr"] > 20,
    },
    {
        "id": 7,
        "type": "pro",
        "text": "Very high interest coverage ratio reflects negligible financial stress from debt servicing",
        "confidence": 80,
        "check": lambda row: row.get("icr_latest") is not None and row["icr_latest"] > 10,
    },
    {
        "id": 8,
        "type": "pro",
        "text": "Consistent dividend yield above 2% backed by positive free cash flow",
        "confidence": 70,
        "check": lambda row: row.get("dividend_yield_latest") is not None and row["dividend_yield_latest"] > 2 and row.get("fcf_positive_latest", False),
    },
    {
        "id": 9,
        "type": "pro",
        "text": "Earnings per share growing above 15% CAGR indicates strong earnings quality and compounding",
        "confidence": 80,
        "check": lambda row: row.get("eps_cagr_5yr") is not None and row["eps_cagr_5yr"] > 15,
    },
    {
        "id": 10,
        "type": "pro",
        "text": "Return on equity improving for 3 consecutive years shows strengthening business quality",
        "confidence": 75,
        "check": lambda row: row.get("roe_improving_years", 0) >= 3,
    },
    {
        "id": 11,
        "type": "pro",
        "text": "Revenue growing slower than profits shows improving operating leverage and scale benefits",
        "confidence": 70,
        "check": lambda row: row.get("revenue_cagr_5yr") is not None and row.get("pat_cagr_5yr") is not None and row["pat_cagr_5yr"] > row["revenue_cagr_5yr"],
    },
    {
        "id": 12,
        "type": "pro",
        "text": "Growing asset base funded by internal accruals reflects self-sustaining growth",
        "confidence": 75,
        "check": lambda row: row.get("assets_trending_up") and row.get("de_trending_down"),
    },
]

CON_RULES = [
    {
        "id": 1,
        "type": "con",
        "text": "Debt-to-equity ratio of {value:.2f} is elevated for a non-financial company and warrants monitoring",
        "confidence": 80,
        "check": lambda row: not row.get("is_financials") and row.get("de_latest") is not None and row["de_latest"] > 2.0,
        "value": lambda row: row.get("de_latest", 0),
    },
    {
        "id": 2,
        "type": "con",
        "text": "Free cash flow negative for 3 consecutive years raises concern about cash generation quality",
        "confidence": 85,
        "check": lambda row: row.get("fcf_negative_years", 0) >= 3,
    },
    {
        "id": 3,
        "type": "con",
        "text": "Operating margins declining for 3 consecutive years suggest pricing or cost pressure",
        "confidence": 80,
        "check": lambda row: row.get("opm_declining_years", 0) >= 3,
    },
    {
        "id": 4,
        "type": "con",
        "text": "Company reported a net loss in the most recent financial year",
        "confidence": 80,
        "check": lambda row: row.get("net_profit_latest") is not None and row["net_profit_latest"] < 0,
    },
    {
        "id": 5,
        "type": "con",
        "text": "Revenue contraction over 2 consecutive years indicates demand weakness or market share loss",
        "confidence": 80,
        "check": lambda row: row.get("sales_declining_years", 0) >= 2,
    },
    {
        "id": 6,
        "type": "con",
        "text": "Interest coverage ratio below 1.5x indicates the company is at risk of not meeting its debt obligations",
        "confidence": 80,
        "check": lambda row: row.get("icr_latest") is not None and row["icr_latest"] < 1.5,
    },
    {
        "id": 7,
        "type": "con",
        "text": "Dividend payout ratio above 100% means the company is paying dividends from reserves, which is unsustainable",
        "confidence": 80,
        "check": lambda row: row.get("dividend_payout_latest") is not None and row["dividend_payout_latest"] > 100,
    },
    {
        "id": 8,
        "type": "con",
        "text": "Rising debt-to-equity ratio over 3 years suggests increasing financial leverage risk",
        "confidence": 75,
        "check": lambda row: row.get("de_trending_up_years", 0) >= 3,
    },
    {
        "id": 9,
        "type": "con",
        "text": "Earnings per share declining for 3 consecutive years reflects deteriorating profitability",
        "confidence": 80,
        "check": lambda row: row.get("eps_declining_years", 0) >= 3,
    },
    {
        "id": 10,
        "type": "con",
        "text": "Return on capital employed below 10% suggests the business is not generating sufficient returns on invested capital",
        "confidence": 75,
        "check": lambda row: row.get("roce_latest") is not None and row["roce_latest"] < 10,
    },
    {
        "id": 11,
        "type": "con",
        "text": "Net debt exceeding 3 times EBITDA is a high leverage ratio and limits financial flexibility",
        "confidence": 85,
        "check": lambda row: row.get("net_debt_to_ebitda_latest") is not None and row["net_debt_to_ebitda_latest"] > 3,
    },
    {
        "id": 12,
        "type": "con",
        "text": "Revenue growing at below 5% over 5 years lags inflation and suggests limited business momentum",
        "confidence": 70,
        "check": lambda row: row.get("revenue_cagr_5yr") is not None and row["revenue_cagr_5yr"] < 5,
    },
]


def _load_financial_ratios() -> pd.DataFrame:
    import sqlite3

    db_path = Path(__file__).resolve().parents[2] / "nifty100.db"
    conn = sqlite3.connect(db_path)
    df = pd.read_sql_query(
        "SELECT company_id, year, return_on_equity_pct, debt_to_equity, interest_coverage, free_cash_flow_cr, operating_profit_margin_pct, pat_cagr_5yr, revenue_cagr_5yr, eps_cagr_5yr, pe, dividend_payout_ratio_pct, total_debt_cr, cash_from_operations_cr FROM financial_ratios",
        conn,
    )
    conn.close()
    return df


def _normalize_company_id(value) -> Optional[int]:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _get_latest_metrics(group: pd.DataFrame) -> Dict[str, Optional[float]]:
    result = {}
    group_sorted = group.sort_values("year")
    latest = group_sorted.iloc[-1]

    result["latest_opm"] = _safe_float(latest.get("operating_profit_margin_pct"))
    result["latest_icr"] = _safe_float(latest.get("interest_coverage"))
    result["latest_fcf"] = _safe_float(latest.get("free_cash_flow_cr"))
    result["latest_de"] = _safe_float(latest.get("debt_to_equity"))
    result["latest_revenue"] = _safe_float(latest.get("revenue_cagr_5yr"))
    result["latest_pat"] = _safe_float(latest.get("pat_cagr_5yr"))
    result["latest_eps"] = _safe_float(latest.get("eps_cagr_5yr"))
    result["latest_dividend_yield"] = None
    result["latest_dividend_payout"] = _safe_float(latest.get("dividend_payout_ratio_pct"))
    result["latest_net_profit"] = None
    result["latest_total_debt"] = _safe_float(latest.get("total_debt_cr"))
    result["latest_cash_from_operations"] = _safe_float(latest.get("cash_from_operations_cr"))
    result["roe_latest"] = _safe_float(latest.get("return_on_equity_pct"))
    result["roce_latest"] = None
    result["net_debt_to_ebitda_latest"] = None
    return result


def _safe_float(value) -> Optional[float]:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _count_consecutive_values(series: pd.Series, predicate) -> int:
    count = 0
    for value in reversed(series.tolist()):
        if predicate(value):
            count += 1
        else:
            break
    return count


def _trend_years(series: pd.Series, comparator) -> int:
    years = 0
    values = series.tolist()
    for i in range(len(values) - 1, 0, -1):
        current = values[i]
        previous = values[i - 1]
        if current is None or previous is None:
            break
        if comparator(current, previous):
            years += 1
        else:
            break
    return years


def generate_pros_cons_output() -> str:
    ratios = _load_financial_ratios()
    if ratios.empty:
        raise FileNotFoundError("Financial ratios data is unavailable")

    rows = []
    company_groups = ratios.groupby("company_id", sort=False)
    for company_id, group in company_groups:
        summary = {
            "company_id": _normalize_company_id(company_id),
            "roe_years_above_20": 0,
            "fcf_positive_years": 0,
            "de_latest": None,
            "revenue_cagr_5yr": None,
            "pat_cagr_5yr": None,
            "eps_cagr_5yr": None,
            "latest_opm": None,
            "latest_icr": None,
            "latest_dividend_yield": None,
            "latest_debt_to_equity": None,
            "latest_pe": None,
            "latest_dividend_payout": None,
            "latest_net_profit": None,
            "roe_improving_years": 0,
            "sales_declining_years": 0,
            "opm_declining_years": 0,
            "de_trending_up_years": 0,
            "de_trending_down": False,
            "eps_declining_years": 0,
            "is_financials": False,
            "fcf_negative_years": 0,
            "fcf_positive_latest": False,
            "net_debt_to_ebitda_latest": None,
            "assets_trending_up": False,
        }

        group_sorted = group.sort_values("year")
        summary["roe_years_above_20"] = int((group_sorted["return_on_equity_pct"] > 20).sum())
        summary["fcf_positive_years"] = int((group_sorted["free_cash_flow_cr"] > 0).sum())
        summary["fcf_negative_years"] = int((group_sorted["free_cash_flow_cr"] < 0).sum())
        summary["roe_improving_years"] = _trend_years(group_sorted["return_on_equity_pct"], lambda c, p: c > p)
        summary["opm_declining_years"] = _trend_years(group_sorted["operating_profit_margin_pct"], lambda c, p: c < p)
        summary["sales_declining_years"] = _trend_years(group_sorted["revenue_cagr_5yr"], lambda c, p: c < p)
        summary["de_trending_up_years"] = _trend_years(group_sorted["debt_to_equity"], lambda c, p: c > p)
        summary["de_trending_down"] = _trend_years(group_sorted["debt_to_equity"], lambda c, p: c < p) >= 1
        summary["eps_declining_years"] = _trend_years(group_sorted["eps_cagr_5yr"], lambda c, p: c < p)

        latest = group_sorted.iloc[-1]
        summary["de_latest"] = _safe_float(latest.get("debt_to_equity"))
        summary["revenue_cagr_5yr"] = _safe_float(latest.get("revenue_cagr_5yr"))
        summary["pat_cagr_5yr"] = _safe_float(latest.get("pat_cagr_5yr"))
        summary["eps_cagr_5yr"] = _safe_float(latest.get("eps_cagr_5yr"))
        summary["latest_opm"] = _safe_float(latest.get("operating_profit_margin_pct"))
        summary["latest_icr"] = _safe_float(latest.get("interest_coverage"))
        summary["roe_latest"] = _safe_float(latest.get("return_on_equity_pct"))
        summary["latest_dividend_payout"] = _safe_float(latest.get("dividend_payout_ratio_pct"))
        summary["latest_pe"] = _safe_float(latest.get("pe"))
        summary["latest_net_profit"] = _safe_float(latest.get("free_cash_flow_cr"))
        summary["fcf_positive_latest"] = summary["latest_fcf"] is not None and summary["latest_fcf"] > 0
        summary["latest_debt_to_equity"] = summary["de_latest"]
        if summary["latest_debt_to_equity"] is not None and summary["latest_debt_to_equity"] == 0:
            pass
        if summary["roe_latest"] is None:
            summary["roe_latest"] = _safe_float(latest.get("return_on_equity_pct"))

        rows.extend(_apply_rules(company_id, summary))

    filtered = [r for r in rows if r["confidence_pct"] > 60]
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    output_path = OUTPUT_DIR / "pros_cons_generated.csv"
    with open(output_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["company_id", "type", "rule_id", "text", "confidence_pct"],
        )
        writer.writeheader()
        for row in filtered:
            writer.writerow(row)

    company_ids = set(r["company_id"] for r in filtered)
    if company_ids:
        all_company_ids = set(ratios["company_id"].unique())
        missing = sorted(all_company_ids - company_ids)
        if missing:
            raise ValueError(f"Missing pros/cons for companies: {missing[:10]}...")

    return str(output_path)


def _apply_rules(company_id, row) -> List[Dict[str, object]]:
    results = []
    for rule in PRO_RULES:
        try:
            if rule["check"](row):
                results.append(
                    {
                        "company_id": company_id,
                        "type": rule["type"],
                        "rule_id": rule["id"],
                        "text": rule["text"],
                        "confidence_pct": rule["confidence"],
                    }
                )
        except Exception:
            continue
    for rule in CON_RULES:
        try:
            if rule["check"](row):
                text = rule["text"]
                if "value" in rule and callable(rule["value"]):
                    text = text.format(value=rule["value"](row) or 0.0)
                results.append(
                    {
                        "company_id": company_id,
                        "type": rule["type"],
                        "rule_id": rule["id"],
                        "text": text,
                        "confidence_pct": rule["confidence"],
                    }
                )
        except Exception:
            continue
    return results


if __name__ == "__main__":
    print(generate_pros_cons_output())
