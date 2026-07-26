"""Data quality validator for Sprint 1.

Implements key DQ rules and a runner that emits
`output/validation_failures.csv` with columns: rule, severity, table, row_id, message
"""
import csv
import os
import sqlite3
import pandas as pd
from collections import namedtuple

RuleResult = namedtuple("RuleResult", ["rule", "severity", "table", "row_id", "message"])


def _write_results(results, output_path):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["rule", "severity", "table", "row_id", "message"])
        for r in results:
            writer.writerow([r.rule, r.severity, r.table, r.row_id, r.message])


def dq_01_companies_pk(conn):
    """DQ-01: companies.company_id must be unique and non-null (CRITICAL)"""
    df = pd.read_sql_query("SELECT rowid AS rowid, * FROM companies", conn)
    results = []
    if df['company_id'].isnull().any():
        for idx, row in df[df['company_id'].isnull()].iterrows():
            results.append(RuleResult("DQ-01", "CRITICAL", "companies", int(row['rowid']), "company_id is NULL"))
    dup = df.duplicated(subset=['company_id'], keep=False)
    for idx, row in df[dup].iterrows():
        results.append(RuleResult("DQ-01", "CRITICAL", "companies", int(row['rowid']), "duplicate company_id"))
    return results


def dq_02_company_year_pk(conn):
    """DQ-02: (company_id, year) unique across time-series tables (CRITICAL)"""
    tables = ['profitandloss', 'balancesheet', 'cashflow', 'financial_ratios']
    results = []
    for t in tables:
        try:
            df = pd.read_sql_query(f"SELECT rowid AS rowid, * FROM {t}", conn)
        except Exception:
            continue
        if 'company_id' in df.columns and 'year' in df.columns:
            dup = df.duplicated(subset=['company_id', 'year'], keep=False)
            for idx, row in df[dup].iterrows():
                results.append(RuleResult("DQ-02", "CRITICAL", t, int(row['rowid']), "duplicate (company_id, year)"))
    return results


def dq_03_fk_integrity(conn):
    """DQ-03: foreign key integrity (CRITICAL) using SQLite PRAGMA foreign_key_check"""
    cur = conn.cursor()
    try:
        cur.execute("PRAGMA foreign_key_check;")
        rows = cur.fetchall()
    except Exception:
        rows = []
    results = []
    for row in rows:
        # row format: (table, rowid, parent, foreign_key)
        table, rowid = row[0], row[1]
        results.append(RuleResult("DQ-03", "CRITICAL", table, rowid, "foreign key check failed"))
    return results


def dq_04_bs_balance(conn, tol=0.01):
    """DQ-04: balancesheet assets ~= liabilities + equity within tolerance (WARNING/CRITICAL)

    We'll mark as WARNING if within 5% and CRITICAL if >5%.
    """
    try:
        df = pd.read_sql_query("SELECT rowid AS rowid, * FROM balancesheet", conn)
    except Exception:
        return []
    results = []
    for idx, row in df.iterrows():
        try:
            assets = float(row.get('assets') or 0)
            liabilities = float(row.get('liabilities') or 0)
            equity = float(row.get('equity') or 0)
            denom = assets if assets != 0 else 1
            diff = abs(assets - (liabilities + equity)) / denom
            if diff > 0.05:
                results.append(RuleResult("DQ-04", "CRITICAL", "balancesheet", int(row['rowid']), f"balance difference {diff:.3f}"))
            elif diff > tol:
                results.append(RuleResult("DQ-04", "WARNING", "balancesheet", int(row['rowid']), f"balance difference {diff:.3f}"))
        except Exception:
            results.append(RuleResult("DQ-04", "WARNING", "balancesheet", int(row['rowid']), "invalid numeric values"))
    return results


def dq_05_opm_crosscheck(conn, tol=0.02):
    """DQ-05: operating_profit approx equals sales - opex within tol. WARNING/CRITICAL"""
    try:
        df = pd.read_sql_query("SELECT rowid AS rowid, * FROM profitandloss", conn)
    except Exception:
        return []
    results = []
    for idx, row in df.iterrows():
        try:
            sales = float(row.get('sales') or 0)
            opex = float(row.get('opex') or 0)
            op = float(row.get('operating_profit') or 0)
            expected = sales - opex
            denom = sales if sales != 0 else 1
            diff = abs(op - expected) / denom
            if diff > 0.10:
                results.append(RuleResult("DQ-05", "CRITICAL", "profitandloss", int(row['rowid']), f"op mismatch {diff:.3f}"))
            elif diff > tol:
                results.append(RuleResult("DQ-05", "WARNING", "profitandloss", int(row['rowid']), f"op mismatch {diff:.3f}"))
        except Exception:
            results.append(RuleResult("DQ-05", "WARNING", "profitandloss", int(row['rowid']), "invalid numeric values"))
    return results


def dq_06_positive_sales(conn):
    """DQ-06: sales should be positive (CRITICAL)"""
    try:
        df = pd.read_sql_query("SELECT rowid AS rowid, * FROM profitandloss", conn)
    except Exception:
        return []
    results = []
    for idx, row in df.iterrows():
        try:
            sales = float(row.get('sales') or 0)
            if sales <= 0:
                results.append(RuleResult("DQ-06", "CRITICAL", "profitandloss", int(row['rowid']), f"non-positive sales {sales}"))
        except Exception:
            results.append(RuleResult("DQ-06", "WARNING", "profitandloss", int(row['rowid']), "invalid sales value"))
    return results


def dq_stub_rule(rule_id, table):
    """Placeholder for other DQ rules (DQ-07 .. DQ-16) — returns empty list."""
    return []


def run_all_validations(db_path=None, output_path="output/validation_failures.csv"):
    db = db_path or os.getenv('NIFTY_DB', 'nifty100.db')
    conn = sqlite3.connect(db)
    results = []
    # Run implemented rules
    results.extend(dq_01_companies_pk(conn))
    results.extend(dq_02_company_year_pk(conn))
    results.extend(dq_03_fk_integrity(conn))
    results.extend(dq_04_bs_balance(conn))
    results.extend(dq_05_opm_crosscheck(conn))
    results.extend(dq_06_positive_sales(conn))
    # Stubs for remaining rules
    for i in range(7, 17):
        # try to run more concrete checks for some rules
        rule = f"DQ-{i:02d}"
        if i == 7:
            # DQ-07: net_cash present and numeric in cashflow
            try:
                df = pd.read_sql_query("SELECT rowid AS rowid, * FROM cashflow", conn)
                for idx, row in df.iterrows():
                    try:
                        float(row.get('net_cash') if row.get('net_cash') is not None else 0)
                    except Exception:
                        results.append(RuleResult(rule, "WARNING", "cashflow", int(row['rowid']), "invalid net_cash"))
            except Exception:
                pass
        elif i == 8:
            # DQ-08: tax_rate between 0 and 1 if present
            for t in ['profitandloss', 'financial_ratios', 'analysis']:
                try:
                    df = pd.read_sql_query(f"SELECT rowid AS rowid, * FROM {t}", conn)
                except Exception:
                    continue
                if 'tax_rate' in df.columns:
                    for idx, row in df.iterrows():
                        try:
                            tr = float(row.get('tax_rate'))
                            if tr < 0 or tr > 1:
                                results.append(RuleResult(rule, "CRITICAL", t, int(row['rowid']), f"tax_rate out of range: {tr}"))
                        except Exception:
                            results.append(RuleResult(rule, "WARNING", t, int(row['rowid']), "invalid tax_rate"))
        elif i == 9:
            # DQ-09: dividend cap — if dividend and equity present, dividend should not exceed 50% of equity
            try:
                pl = pd.read_sql_query("SELECT rowid AS rowid, * FROM profitandloss", conn)
                bs = pd.read_sql_query("SELECT * FROM balancesheet", conn)
            except Exception:
                pl = bs = None
            if pl is not None and bs is not None and 'dividend' in pl.columns and 'equity' in bs.columns:
                bs_map = {(int(r['company_id']), int(r['year'])): float(r.get('equity') or 0) for _, r in bs.iterrows()}
                for _, r in pl.iterrows():
                    if r.get('dividend') is None:
                        continue
                    try:
                        div = float(r.get('dividend') or 0)
                        key = (int(r['company_id']), int(r['year']))
                        eq = bs_map.get(key)
                        if eq is not None and eq > 0 and div > 0.5 * eq:
                            results.append(RuleResult(rule, "WARNING", "profitandloss", int(r['rowid']), f"dividend {div} > 50% equity {eq}"))
                    except Exception:
                        results.append(RuleResult(rule, "WARNING", "profitandloss", int(r['rowid']), "invalid dividend value"))
        elif i == 10:
            # DQ-10: company URL basic validation
            try:
                df = pd.read_sql_query("SELECT rowid AS rowid, * FROM companies", conn)
                for idx, row in df.iterrows():
                    url = row.get('url')
                    if url and isinstance(url, str):
                        if not (url.startswith('http://') or url.startswith('https://')) or '.' not in url:
                            results.append(RuleResult(rule, "WARNING", "companies", int(row['rowid']), f"suspicious url: {url}"))
            except Exception:
                pass
        elif i == 11:
            # DQ-11: EPS sign vs operating_profit if eps column exists
            try:
                pl = pd.read_sql_query("SELECT rowid AS rowid, * FROM profitandloss", conn)
            except Exception:
                pl = None
            if pl is not None and 'eps' in pl.columns and 'operating_profit' in pl.columns:
                for _, r in pl.iterrows():
                    try:
                        eps = float(r.get('eps') or 0)
                        op = float(r.get('operating_profit') or 0)
                        if op > 0 and eps < 0:
                            results.append(RuleResult(rule, "WARNING", "profitandloss", int(r['rowid']), "positive profit but negative EPS"))
                        if op < 0 and eps > 0:
                            results.append(RuleResult(rule, "WARNING", "profitandloss", int(r['rowid']), "negative profit but positive EPS"))
                    except Exception:
                        results.append(RuleResult(rule, "WARNING", "profitandloss", int(r['rowid']), "invalid eps/op values"))
        elif i == 12:
            # DQ-12: BSE balance placeholder — skip if no column
            pass
        elif i == 13:
            # DQ-13: coverage — companies with <5 years in profitandloss
            try:
                df = pd.read_sql_query("SELECT company_id, COUNT(DISTINCT year) AS years FROM profitandloss GROUP BY company_id", conn)
                for _, r in df.iterrows():
                    if int(r['years']) < 5:
                        results.append(RuleResult(rule, "WARNING", "profitandloss", int(r['company_id']), f"coverage years={int(r['years'])}"))
            except Exception:
                pass
        elif i == 14:
            # DQ-14: EPS non-null for listed companies (best-effort)
            try:
                df = pd.read_sql_query("SELECT rowid AS rowid, * FROM profitandloss", conn)
                if 'eps' in df.columns:
                    for _, r in df.iterrows():
                        if r.get('eps') is None:
                            results.append(RuleResult(rule, "WARNING", "profitandloss", int(r['rowid']), "missing eps"))
            except Exception:
                pass
        elif i == 15:
            # DQ-15: documents paths should not be empty if document row exists
            try:
                df = pd.read_sql_query("SELECT rowid AS rowid, * FROM documents", conn)
                for _, r in df.iterrows():
                    if not r.get('path'):
                        results.append(RuleResult(rule, "WARNING", "documents", int(r['rowid']), "missing path"))
            except Exception:
                pass
        elif i == 16:
            # DQ-16: peer_groups basic check — no empty group names
            try:
                df = pd.read_sql_query("SELECT rowid AS rowid, * FROM peer_groups", conn)
                for _, r in df.iterrows():
                    if 'name' in r and (r.get('name') is None or str(r.get('name')).strip() == ''):
                        results.append(RuleResult(rule, "WARNING", "peer_groups", int(r['rowid']), "empty group name"))
            except Exception:
                pass

    _write_results(results, output_path)
    conn.close()
    return results
