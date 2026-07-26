import csv
import os
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd

from src.analytics.cagr import compute_cagr_for_series

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
OUTPUT_DIR = Path(__file__).resolve().parents[2] / "output"
ANALYSIS_FILE = DATA_DIR / "analysis.xlsx"

PATTERN = re.compile(r"(\d+)\s*Years?:?\s*([\d.]+)%", flags=re.IGNORECASE)
METRIC_FIELDS = [
    "compounded_sales_growth",
    "compounded_profit_growth",
    "stock_price_cagr",
    "roe",
]

FIELD_TO_RATIO = {
    "compounded_sales_growth": "revenue_cagr_5yr",
    "compounded_profit_growth": "pat_cagr_5yr",
    "stock_price_cagr": "eps_cagr_5yr",
    "roe": "return_on_equity_pct",
}


def _load_analysis_sheet() -> pd.DataFrame:
    if not ANALYSIS_FILE.exists():
        return pd.DataFrame()
    df = pd.read_excel(ANALYSIS_FILE, sheet_name="Analysis", header=1)
    df = df.rename(columns={
        "id": "id",
        "company_id": "company_id",
        "compounded_sales_growth": "compounded_sales_growth",
        "compounded_profit_growth": "compounded_profit_growth",
        "stock_price_cagr": "stock_price_cagr",
        "roe": "roe",
    })
    return df[["company_id"] + METRIC_FIELDS].copy()


def _parse_text(value: Optional[str]) -> Optional[Tuple[int, float]]:
    if value is None:
        return None
    text = str(value).strip()
    match = PATTERN.search(text)
    if not match:
        return None
    try:
        period = int(match.group(1))
        value_pct = float(match.group(2))
        return period, value_pct
    except (TypeError, ValueError):
        return None


def _write_csv(path: Path, rows: List[Dict[str, object]], fieldnames: List[str]) -> None:
    os.makedirs(path.parent, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def _load_financial_ratios() -> pd.DataFrame:
    import sqlite3

    db_path = Path(__file__).resolve().parents[2] / "nifty100.db"
    conn = sqlite3.connect(db_path)
    df = pd.read_sql_query("SELECT company_id, year, revenue_cagr_5yr, pat_cagr_5yr, eps_cagr_5yr, return_on_equity_pct FROM financial_ratios", conn)
    conn.close()
    return df


def _compute_cagr_cross_validation(
    company_id: object,
    metric_type: str,
    period_years: int,
    parsed_value: float,
    ratios: pd.DataFrame,
) -> Optional[float]:
    if metric_type not in FIELD_TO_RATIO:
        return None
    target_col = FIELD_TO_RATIO[metric_type]
    series = ratios.loc[ratios["company_id"] == company_id, ["year", target_col]].dropna().sort_values("year")
    if series.empty:
        return None
    values = series[target_col].tolist()
    if len(values) < period_years + 1:
        return None
    computed, _ = compute_cagr_for_series(values[-(period_years + 1):], period_years)
    return computed


def run_parser() -> None:
    analysis = _load_analysis_sheet()
    if analysis.empty:
        raise FileNotFoundError(f"Could not read analysis sheet from {ANALYSIS_FILE}")

    parsed_rows = []
    failures = []
    ratios = _load_financial_ratios()

    for _, row in analysis.iterrows():
        company_id = row["company_id"]
        for metric in METRIC_FIELDS:
            value = row.get(metric)
            parsed = _parse_text(value)
            if parsed is None:
                failures.append({
                    "company_id": company_id,
                    "metric_type": metric,
                    "text": value,
                })
                continue
            period_years, value_pct = parsed
            parsed_rows.append({
                "company_id": company_id,
                "metric_type": metric,
                "period_years": period_years,
                "value_pct": value_pct,
            })

            computed = _compute_cagr_cross_validation(company_id, metric, period_years, value_pct, ratios)
            if computed is not None and abs(computed - value_pct) > 5.0:
                failures.append({
                    "company_id": company_id,
                    "metric_type": metric,
                    "text": value,
                    "parsed_pct": value_pct,
                    "computed_pct": computed,
                    "difference_pct": abs(computed - value_pct),
                })

    _write_csv(
        OUTPUT_DIR / "analysis_parsed.csv",
        parsed_rows,
        ["company_id", "metric_type", "period_years", "value_pct"],
    )
    _write_csv(
        OUTPUT_DIR / "parse_failures.csv",
        failures,
        ["company_id", "metric_type", "text", "parsed_pct", "computed_pct", "difference_pct"],
    )


if __name__ == "__main__":
    run_parser()
