"""Excel loader and SQLite writer (stubs).

Key functions:
- get_engine(db_path)
- load_table_from_excel(path, sheet_name, table_name, engine)
- main entrypoints will be added during sprint
"""
from sqlalchemy import create_engine, text
import pandas as pd
import os
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    # dotenv optional for environments without it installed
    pass
import sqlite3

from src.analytics.financial_ratios import build_financial_ratios_df
from src.analytics.ratio_edge_cases import collect_ratio_edge_cases, write_ratio_edge_cases_log
from src.analytics.cashflow_kpis import generate_capital_allocation_csv

DB_PATH = os.getenv("NIFTY_DB", "nifty100.db")


def get_engine(db_path=None):
    db = db_path or DB_PATH
    engine = create_engine(f"sqlite:///{db}", connect_args={"check_same_thread": False})
    return engine


def initialize_db(schema_sql_path, db_path=None):
    """Create/initialize the SQLite DB using schema.sql."""
    db = db_path or DB_PATH
    # if the DB file exists, remove it to ensure a clean recreate
    if db != ':memory:' and os.path.exists(db):
        try:
            os.remove(db)
        except Exception:
            pass
    with open(schema_sql_path, "r", encoding="utf-8") as fh:
        schema = fh.read()
    conn = sqlite3.connect(db)
    conn.executescript(schema)
    conn.commit()
    conn.close()


def load_table_from_excel(excel_path, sheet_name, table_name, engine=None, if_exists="append"):
    """Read a sheet and write to SQLite using pandas.to_sql.

    Returns number of rows written.
    """
    eng = engine or get_engine()
    # support CSV as input as well as Excel
    path = excel_path
    if str(path).lower().endswith('.csv'):
        # if sheet_name provided, ignore it for CSV
        df = pd.read_csv(path)
    else:
        df = pd.read_excel(path, sheet_name=sheet_name)
    # Basic cleaning: drop fully-empty rows
    df = df.dropna(how="all")

    # Deduplicate time-series tables by (company_id, year)
    rejections = 0
    if 'company_id' in df.columns and 'year' in df.columns:
        before = len(df)
        df = df.drop_duplicates(subset=['company_id', 'year'], keep='first')
        rejections = before - len(df)

    df.to_sql(table_name, eng, if_exists=if_exists, index=False)
    return len(df), rejections


def load_from_mapping(mapping, engine=None, audit_path="output/load_audit.csv"):
    """Load multiple sheets as defined in mapping list of dicts:
    [{"excel_path":..., "sheet":..., "table":...}, ...]

    Writes `output/load_audit.csv` with columns: table, rows_written, rejections
    (rejections currently 0 for simple loads).
    Returns dict of results.
    """
    import csv

    eng = engine or get_engine()
    results = []
    for m in mapping:
        path = m["excel_path"]
        sheet = m.get("sheet") or 0
        table = m["table"]
        if not os.path.exists(path):
            results.append({"table": table, "rows_written": 0, "rejections": 1})
            continue
        try:
            rows, rejections = load_table_from_excel(path, sheet, table, engine=eng)
            results.append({"table": table, "rows_written": rows, "rejections": rejections})
        except Exception:
            # catch errors per-table and record as rejection
            results.append({"table": table, "rows_written": 0, "rejections": 1})

    os.makedirs(os.path.dirname(audit_path), exist_ok=True)
    with open(audit_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["table", "rows_written", "rejections"])
        writer.writeheader()
        for r in results:
            writer.writerow(r)

    return results


def populate_financial_ratios(engine=None):
    """Build and persist computed financial_ratios from loaded source tables."""
    eng = engine or get_engine()
    try:
        profit_df = pd.read_sql_query("SELECT * FROM profitandloss", eng)
        balancesheet_df = pd.read_sql_query("SELECT * FROM balancesheet", eng)
        cashflow_df = pd.read_sql_query("SELECT * FROM cashflow", eng)
        stock_prices_df = pd.read_sql_query("SELECT * FROM stock_prices", eng)
    except Exception as exc:
        raise RuntimeError("Unable to read source tables for financial_ratios population") from exc

    financial_ratios_df = build_financial_ratios_df(
        profit_df=profit_df,
        balancesheet_df=balancesheet_df,
        cashflow_df=cashflow_df,
        stock_prices_df=stock_prices_df,
    )
    if financial_ratios_df.empty:
        return 0
    financial_ratios_df.to_sql("financial_ratios", eng, if_exists="replace", index=False)
    return len(financial_ratios_df)


def export_capital_allocation_csv(engine=None, output_path='output/capital_allocation.csv'):
    eng = engine or get_engine()
    profit_df = pd.read_sql_query("SELECT company_id, year, dividend, operating_profit FROM profitandloss", eng)
    cashflow_df = pd.read_sql_query("SELECT company_id, year, net_cash FROM cashflow", eng)
    merged = profit_df.merge(cashflow_df, on=['company_id', 'year'], how='outer')
    records = []
    for _, row in merged.iterrows():
        cfo = None if pd.isna(row.get('net_cash')) else float(row.get('net_cash'))
        if cfo is None:
            continue
        dividend = None if pd.isna(row.get('dividend')) else float(row.get('dividend'))
        operating_profit = None if pd.isna(row.get('operating_profit')) else float(row.get('operating_profit'))
        cfi = -abs(cfo)
        cff = -abs(dividend) if dividend is not None else 0.0
        cfo_pat_ratio = None
        if cfo is not None and operating_profit not in (None, 0.0):
            cfo_pat_ratio = cfo / operating_profit
        records.append({
            'company_id': int(row['company_id']),
            'year': int(row['year']),
            'cfo': cfo,
            'cfi': cfi,
            'cff': cff,
            'cfo_pat_ratio': cfo_pat_ratio,
        })
    return generate_capital_allocation_csv(records, output_path=output_path)


def export_cashflow_intelligence_outputs(engine=None, output_excel='output/cashflow_intelligence.xlsx', output_csv='output/distress_alerts.csv'):
    from src.analytics.cashflow_kpis import export_cashflow_intelligence_outputs_from_engine

    return export_cashflow_intelligence_outputs_from_engine(engine=engine, output_excel=output_excel, output_csv=output_csv)


def generate_ratio_edge_case_log(engine=None, output_path='output/ratio_edge_cases.log', threshold_pct=5.0):
    eng = engine or get_engine()
    finance_df = pd.read_sql_query("SELECT * FROM financial_ratios", eng)
    companies_df = pd.read_sql_query("SELECT * FROM companies", eng)
    sectors_df = pd.read_sql_query("SELECT * FROM sectors", eng)

    # Convert rows to dictionaries for the edge case collector.
    financial_ratios = finance_df.to_dict(orient='records')
    companies = companies_df.to_dict(orient='records')
    sectors = sectors_df.to_dict(orient='records')

    records = collect_ratio_edge_cases(
        financial_ratios=financial_ratios,
        companies=companies,
        sectors=sectors,
        threshold_pct=threshold_pct,
    )
    if records:
        write_ratio_edge_cases_log(records, output_path=output_path)
    else:
        # still create log file for consistency
        write_ratio_edge_cases_log([], output_path=output_path)
    return len(records)


if __name__ == "__main__":
    print("loader module loaded; use initialize_db() and load_from_mapping()")
