"""Financial ratios engine for Sprint 2 DB population."""

from typing import Optional, Sequence, Tuple

import pandas as pd

from .cagr import eps_cagr, pat_cagr, revenue_cagr
from .cashflow import fcf_conversion_rate
from .ratios import (
    asset_turnover,
    debt_to_equity,
    net_profit_margin,
    operating_profit_margin,
    return_on_capital_employed,
    return_on_equity,
)


def compute_pe_price_eps(avg_price, eps) -> Optional[float]:
    if avg_price is None or eps is None:
        return None
    try:
        eps_f = float(eps)
        if eps_f == 0:
            return None
        return float(avg_price) / eps_f
    except (TypeError, ValueError):
        return None


def dividend_payout_ratio(dividend, net_profit) -> Optional[float]:
    if dividend is None or net_profit is None:
        return None
    try:
        div_f = float(dividend)
        profit_f = float(net_profit)
    except (TypeError, ValueError):
        return None
    if profit_f == 0:
        return None
    return (div_f / profit_f) * 100.0


def total_debt_cr(liabilities, assets) -> Optional[float]:
    if liabilities is None or assets is None:
        return None
    try:
        liab = float(liabilities)
        asset_val = float(assets)
    except (TypeError, ValueError):
        return None
    if asset_val == 0:
        return None
    return (liab / asset_val) * 100.0


def cash_from_operations_cr(net_cash, operating_profit) -> Optional[float]:
    if net_cash is None or operating_profit is None:
        return None
    try:
        cash = float(net_cash)
        op = float(operating_profit)
    except (TypeError, ValueError):
        return None
    if op == 0:
        return None
    return (cash / op) * 100.0


def book_value_per_share(equity, shares_outstanding=None) -> Optional[float]:
    if equity is None or shares_outstanding in (None, 0):
        return None
    try:
        return float(equity) / float(shares_outstanding)
    except (TypeError, ValueError):
        return None


def composite_quality_score(
    net_profit_margin_pct: Optional[float],
    return_on_equity_pct: Optional[float],
    asset_turnover_value: Optional[float],
    capex_intensity_pct: Optional[float] = None,
) -> Optional[float]:
    metrics = []
    if net_profit_margin_pct is not None:
        metrics.append(net_profit_margin_pct / 100.0)
    if return_on_equity_pct is not None:
        metrics.append(return_on_equity_pct / 100.0)
    if asset_turnover_value is not None:
        metrics.append(asset_turnover_value)
    if capex_intensity_pct is not None:
        metrics.append(max(0.0, 1.0 - float(capex_intensity_pct) / 10.0))
    if not metrics:
        return None
    return sum(metrics) / len(metrics)


def build_financial_ratios_df(
    profit_df: pd.DataFrame,
    balancesheet_df: pd.DataFrame,
    cashflow_df: pd.DataFrame,
    stock_prices_df: pd.DataFrame,
) -> pd.DataFrame:
    """Build the financial_ratios table from source data."""
    cashflow_df = cashflow_df.copy()
    profit_df = profit_df.copy()
    balancesheet_df = balancesheet_df.copy()
    stock_prices_df = stock_prices_df.copy()

    # derive annual average stock price by company and year
    stock_prices_df['date'] = pd.to_datetime(stock_prices_df['date'], errors='coerce')
    stock_prices_df['year'] = stock_prices_df['date'].dt.year
    avg_price = (
        stock_prices_df.groupby(['company_id', 'year'])['close']
        .mean()
        .reset_index(name='avg_price')
    )

    merged = profit_df.merge(
        balancesheet_df,
        on=['company_id', 'year'],
        how='left',
        suffixes=('', '_bs'),
    ).merge(
        cashflow_df,
        on=['company_id', 'year'],
        how='left',
    ).merge(
        avg_price,
        on=['company_id', 'year'],
        how='left',
    )

    merged = merged.sort_values(['company_id', 'year'], ascending=[True, True])

    rows = []
    for company_id, group in merged.groupby('company_id', sort=True):
        group = group.sort_values('year')
        sales_history = []
        profit_history = []
        eps_history = []

        for _, row in group.iterrows():
            sales = row.get('sales')
            op_profit = row.get('operating_profit')
            equity = row.get('equity')
            liabilities = row.get('liabilities')
            assets = row.get('assets')
            eps = row.get('eps')
            dividend = row.get('dividend')
            net_cash = row.get('net_cash')
            avg_price_value = row.get('avg_price')

            sales_history.append(sales)
            profit_history.append(op_profit)
            eps_history.append(eps)

            net_profit_margin_pct = net_profit_margin(op_profit, sales)
            operating_profit_margin_pct = operating_profit_margin(op_profit, sales)
            roe_pct = return_on_equity(op_profit, equity, 0)
            roce_pct = return_on_capital_employed(op_profit, equity, 0, liabilities)
            debt_eq = debt_to_equity(liabilities, equity, 0)
            asset_turnover_value = asset_turnover(sales, assets)
            free_cash_flow_cr = net_cash if net_cash is not None else None
            capex_cr = None
            earnings_per_share = eps
            book_value = None
            dividend_payout_ratio_pct = dividend_payout_ratio(dividend, op_profit)
            total_debt_conversion = total_debt_cr(liabilities, assets)
            cash_from_operations_conversion = cash_from_operations_cr(net_cash, op_profit)
            pe_value = compute_pe_price_eps(avg_price_value, eps)
            # Use roe percent converted to decimal for consistency with original roe field.
            roe_value = roe_pct / 100.0 if roe_pct is not None else None

            revenue_cagr_5yr, revenue_cagr_5yr_flag = revenue_cagr(sales_history, 5)
            pat_cagr_5yr, pat_cagr_5yr_flag = pat_cagr(profit_history, 5)
            eps_cagr_5yr, eps_cagr_5yr_flag = eps_cagr(eps_history, 5)

            composite_quality = composite_quality_score(
                net_profit_margin_pct,
                roe_pct,
                asset_turnover_value,
                capex_intensity_pct=None,
            )

            rows.append(
                {
                    'company_id': int(company_id),
                    'year': int(row['year']) if row['year'] is not None else None,
                    'pe': pe_value,
                    'roe': roe_value,
                    'net_profit_margin_pct': net_profit_margin_pct,
                    'operating_profit_margin_pct': operating_profit_margin_pct,
                    'return_on_equity_pct': roe_pct,
                    'debt_to_equity': debt_eq,
                    'interest_coverage': None,
                    'asset_turnover': asset_turnover_value,
                    'free_cash_flow_cr': free_cash_flow_cr,
                    'capex_cr': capex_cr,
                    'earnings_per_share': earnings_per_share,
                    'book_value_per_share': book_value,
                    'dividend_payout_ratio_pct': dividend_payout_ratio_pct,
                    'total_debt_cr': total_debt_conversion,
                    'cash_from_operations_cr': cash_from_operations_conversion,
                    'revenue_cagr_5yr': revenue_cagr_5yr,
                    'revenue_cagr_5yr_flag': revenue_cagr_5yr_flag,
                    'pat_cagr_5yr': pat_cagr_5yr,
                    'pat_cagr_5yr_flag': pat_cagr_5yr_flag,
                    'eps_cagr_5yr': eps_cagr_5yr,
                    'eps_cagr_5yr_flag': eps_cagr_5yr_flag,
                    'composite_quality_score': composite_quality,
                }
            )

    df = pd.DataFrame(rows)
    if not df.empty:
        df.insert(0, 'id', range(1, len(df) + 1))
    return df
