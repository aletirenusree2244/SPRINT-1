import os
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine

from src.screener.engine import (
    apply_threshold_filters,
    build_screener_dataframe,
    compute_peer_percentiles,
    export_peer_comparison,
    export_screener_output,
    get_selected_thresholds,
    load_screener_config,
)


def test_load_screener_config_and_presets(tmp_path):
    config_path = tmp_path / 'screener_config.yaml'
    config_path.write_text(
        """
selected_preset: value
presets:
  value:
    label: Value
    filters:
      roe_min: 8
      pe_max: 15
custom_thresholds:
  pe_max: 12
"""
    )
    config = load_screener_config(str(config_path))
    thresholds = get_selected_thresholds(config)

    assert thresholds['roe_min'] == 8
    assert thresholds['pe_max'] == 12


def test_apply_threshold_filters_skips_financials_sector(tmp_path):
    db_path = tmp_path / 'test.db'
    engine = create_engine(f'sqlite:///{db_path}')

    companies = pd.DataFrame(
        [
            {'company_id': 1, 'sector_id': 1},
            {'company_id': 2, 'sector_id': 2},
        ]
    )
    sectors = pd.DataFrame(
        [
            {'sector_id': 1, 'name': 'Financials'},
            {'sector_id': 2, 'name': 'Industrials'},
        ]
    )
    profit = pd.DataFrame(
        [
            {'company_id': 1, 'year': 2024, 'sales': 200, 'operating_profit': 20, 'eps': 2, 'dividend': 2},
            {'company_id': 2, 'year': 2024, 'sales': 200, 'operating_profit': 20, 'eps': 2, 'dividend': 2},
        ]
    )
    balancesheet = pd.DataFrame(
        [
            {'company_id': 1, 'year': 2024, 'assets': 100, 'liabilities': 80, 'equity': 20},
            {'company_id': 2, 'year': 2024, 'assets': 100, 'liabilities': 80, 'equity': 20},
        ]
    )
    stock_prices = pd.DataFrame(
        [
            {'company_id': 1, 'date': '2024-12-31', 'close': 100},
            {'company_id': 2, 'date': '2024-12-31', 'close': 100},
        ]
    )
    ratios = pd.DataFrame(
        [
            {'company_id': 1, 'year': 2024, 'return_on_equity_pct': 20.0, 'debt_to_equity': 10.0, 'operating_profit_margin_pct': 10.0, 'pe': 50.0},
            {'company_id': 2, 'year': 2024, 'return_on_equity_pct': 18.0, 'debt_to_equity': 10.0, 'operating_profit_margin_pct': 10.0, 'pe': 50.0},
        ]
    )
    companies.to_sql('companies', engine, index=False, if_exists='replace')
    sectors.to_sql('sectors', engine, index=False, if_exists='replace')
    profit.to_sql('profitandloss', engine, index=False, if_exists='replace')
    balancesheet.to_sql('balancesheet', engine, index=False, if_exists='replace')
    cashflow = pd.DataFrame(
        [
            {'company_id': 1, 'year': 2024, 'net_cash': 50},
            {'company_id': 2, 'year': 2024, 'net_cash': 50},
        ]
    )
    cashflow.to_sql('cashflow', engine, index=False, if_exists='replace')
    stock_prices.to_sql('stock_prices', engine, index=False, if_exists='replace')
    ratios.to_sql('financial_ratios', engine, index=False, if_exists='replace')

    df = build_screener_dataframe(engine=engine)
    filtered = apply_threshold_filters(df, {'de_max': 1.0}, engine=engine)

    assert 1 in filtered['company_id'].values
    assert 2 not in filtered['company_id'].values


def test_compute_peer_percentiles_returns_expected_shape():
    financial_ratios = pd.DataFrame(
        [
            {
                'company_id': 1,
                'return_on_equity_pct': 20.0,
                'return_on_capital_employed_pct': 18.0,
                'net_profit_margin_pct': 12.0,
                'debt_to_equity': 1.0,
                'free_cash_flow': 50.0,
                'pat_cagr_5yr': 9.0,
                'revenue_cagr_5yr': 10.0,
                'eps_cagr_5yr': 8.0,
                'operating_profit_margin_pct': 15.0,
                'pe': 12.0,
                'price_to_book': 2.0,
                'dividend_yield_pct': 2.5,
                'interest_coverage': 100.0,
                'asset_turnover': 0.9,
            },
            {
                'company_id': 2,
                'return_on_equity_pct': 10.0,
                'return_on_capital_employed_pct': 12.0,
                'net_profit_margin_pct': 8.0,
                'debt_to_equity': 3.0,
                'free_cash_flow': 20.0,
                'pat_cagr_5yr': 4.5,
                'revenue_cagr_5yr': 5.0,
                'eps_cagr_5yr': 3.5,
                'operating_profit_margin_pct': 10.0,
                'pe': 18.0,
                'price_to_book': 4.0,
                'dividend_yield_pct': 1.5,
                'interest_coverage': 100.0,
                'asset_turnover': 0.6,
            },
        ]
    )
    peer_groups = pd.DataFrame(
        [
            {'name': 'Group A', 'company_id': 1},
            {'name': 'Group A', 'company_id': 2},
        ]
    )
    percentile_df = compute_peer_percentiles(financial_ratios, peer_groups)

    assert set(percentile_df['metric'].unique()) == {
        'return_on_equity_pct',
        'return_on_capital_employed_pct',
        'net_profit_margin_pct',
        'debt_to_equity',
        'free_cash_flow',
        'pat_cagr_5yr',
        'revenue_cagr_5yr',
        'eps_cagr_5yr',
        'interest_coverage',
        'asset_turnover',
    }
    assert len(percentile_df) == 20


def test_export_files_create_workbooks(tmp_path):
    filtered = pd.DataFrame(
        [
            {'company_id': 1, 'return_on_equity_pct': 20.0, 'composite_quality_score': 0.5},
            {'company_id': 2, 'return_on_equity_pct': 10.0, 'composite_quality_score': 0.3},
        ]
    )
    thresholds = {'roe_min': 10, 'pe_max': 20}
    screener_path = tmp_path / 'screener_output.xlsx'
    peer_path = tmp_path / 'peer_comparison.xlsx'
    screener_file = export_screener_output(filtered, thresholds, output_path=str(screener_path))
    percentile = pd.DataFrame(
        [{'group_name': 'Group A', 'company_id': 1, 'metric': 'return_on_equity_pct', 'percentile': 100.0}]
    )
    peer_file = export_peer_comparison(percentile, filtered, output_path=str(peer_path))

    assert os.path.exists(screener_file)
    assert os.path.exists(peer_file)
    assert screener_path.stat().st_size > 0
    assert peer_path.stat().st_size > 0
