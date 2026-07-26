import logging
import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import yaml
from openpyxl import Workbook, load_workbook
from openpyxl.styles import PatternFill
from openpyxl.utils import get_column_letter
from sqlalchemy import create_engine

from src.analytics.cagr import compute_cagr_for_series
from src.analytics.cashflow import cfo_quality_score
from src.analytics.peer import compute_peer_percentiles as analytics_compute_peer_percentiles
from src.analytics.radar import generate_radar_charts
from src.etl.loader import get_engine

FILTER_COLUMN_MAP = {
    'roe_min': 'return_on_equity_pct',
    'de_max': 'debt_to_equity',
    'de_eq': 'debt_to_equity',
    'fcf_min': 'free_cash_flow',
    'revenue_cagr_5yr_min': 'revenue_cagr_5yr',
    'revenue_cagr_3yr_min': 'revenue_cagr_3yr',
    'pat_cagr_5yr_min': 'pat_cagr_5yr',
    'opm_min': 'operating_profit_margin_pct',
    'pe_max': 'pe',
    'pb_max': 'price_to_book',
    'dividend_yield_min': 'dividend_yield_pct',
    'dividend_payout_max': 'dividend_payout_ratio_pct',
    'icr_min': 'interest_coverage',
    'market_cap_min': 'market_cap',
    'net_profit_min': 'net_profit',
    'eps_cagr_min': 'eps_cagr_5yr',
    'asset_turnover_min': 'asset_turnover',
    'sales_min': 'sales',
    'fcf_positive': 'fcf_positive_flag',
    'de_yoy_declining': 'de_yoy_declining',
    'latest_year': 'latest_year_flag',
}

HIGHER_IS_BETTER = {
    'return_on_equity_pct': True,
    'return_on_capital_employed_pct': True,
    'net_profit_margin_pct': True,
    'free_cash_flow': True,
    'revenue_cagr_5yr': True,
    'revenue_cagr_3yr': True,
    'pat_cagr_5yr': True,
    'operating_profit_margin_pct': True,
    'pe': False,
    'price_to_book': False,
    'dividend_yield_pct': True,
    'dividend_payout_ratio_pct': False,
    'interest_coverage': True,
    'market_cap': True,
    'net_profit': True,
    'eps_cagr_5yr': True,
    'asset_turnover': True,
    'sales': True,
    'debt_to_equity': False,
    'fcf_positive_flag': True,
    'de_yoy_declining': True,
    'latest_year_flag': True,
}

PEER_METRICS = [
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
]

PEER_COMPARISON_METRICS = [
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
    'composite_score',
    'pe',
    'price_to_book',
    'dividend_yield_pct',
    'dividend_payout_ratio_pct',
    'book_value_per_share',
    'sales',
    'operating_profit',
    'market_cap',
    'cfo_pat_ratio',
]

COMPOSITE_METRIC_WEIGHTS = {
    'return_on_equity_pct': 15,
    'return_on_capital_employed_pct': 10,
    'net_profit_margin_pct': 10,
    'fcf_cagr_5yr': 15,
    'cfo_pat_ratio': 10,
    'fcf_positive_flag': 5,
    'revenue_cagr_5yr': 10,
    'pat_cagr_5yr': 10,
    'debt_to_equity': 10,
    'interest_coverage': 5,
}

DEFAULT_PRESETS = {
    'quality_compounder': {
        'label': 'Quality Compounder',
        'filters': {
            'roe_min': 15,
            'de_max': 1.0,
            'fcf_min': 0,
            'revenue_cagr_5yr_min': 10,
        },
    },
    'value_pick': {
        'label': 'Value Pick',
        'filters': {
            'pe_max': 20,
            'pb_max': 3.0,
            'de_max': 2.0,
            'dividend_yield_min': 1.0,
        },
    },
    'growth_accelerator': {
        'label': 'Growth Accelerator',
        'filters': {
            'pat_cagr_5yr_min': 20,
            'revenue_cagr_5yr_min': 15,
            'de_max': 2.0,
        },
    },
    'dividend_champion': {
        'label': 'Dividend Champion',
        'filters': {
            'dividend_yield_min': 2.0,
            'dividend_payout_max': 80.0,
            'fcf_min': 0,
        },
    },
    'debt_free_blue_chip': {
        'label': 'Debt-Free Blue Chip',
        'filters': {
            'de_eq': 0.0,
            'roe_min': 12.0,
            'sales_min': 5000.0,
        },
    },
    'turnaround_watch': {
        'label': 'Turnaround Watch',
        'filters': {
            'revenue_cagr_3yr_min': 10.0,
            'fcf_positive': 1,
            'de_yoy_declining': True,
            'latest_year': 1,
        },
    },
    'balanced': {
        'label': 'Balanced',
        'filters': {
            'roe_min': 8,
            'de_max': 4,
            'fcf_min': 0,
            'revenue_cagr_5yr_min': 5,
            'pat_cagr_5yr_min': 5,
            'opm_min': 7,
            'pe_max': 25,
            'pb_max': 7,
            'dividend_yield_min': 1,
            'icr_min': 1.5,
            'market_cap_min': 0,
            'net_profit_min': 0,
            'eps_cagr_min': 5,
            'asset_turnover_min': 0,
            'sales_min': 0,
        },
    },
}


def _safe_numeric(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors='coerce')


def _winsorize_series(series: pd.Series, lower_pct: float = 0.05, upper_pct: float = 0.95) -> pd.Series:
    numeric = _safe_numeric(series)
    if numeric.dropna().empty:
        return numeric
    lower = numeric.quantile(lower_pct)
    upper = numeric.quantile(upper_pct)
    return numeric.clip(lower=lower, upper=upper)


def _sector_normalized_scores(
    df: pd.DataFrame,
    metric: str,
    ascending: bool = True,
    lower_pct: float = 0.05,
    upper_pct: float = 0.95,
) -> pd.Series:
    result = pd.Series(index=df.index, dtype=float)
    if metric not in df.columns:
        return result

    for _, group in df.groupby('sector_id', sort=False):
        series = _winsorize_series(group[metric], lower_pct=lower_pct, upper_pct=upper_pct)
        if series.dropna().empty:
            result.loc[group.index] = np.nan
            continue
        min_val = series.min()
        max_val = series.max()
        if pd.isna(min_val) or pd.isna(max_val) or min_val == max_val:
            result.loc[group.index] = np.where(group[metric].notna(), 0.5, np.nan)
            continue
        normalized = (series - min_val) / (max_val - min_val)
        if not ascending:
            normalized = 1.0 - normalized
        result.loc[group.index] = normalized
    return result


def _compute_composite_score(df: pd.DataFrame) -> pd.DataFrame:
    score_numer = pd.Series(0.0, index=df.index)
    score_denom = pd.Series(0.0, index=df.index)

    for metric, weight in COMPOSITE_METRIC_WEIGHTS.items():
        if metric not in df.columns:
            continue
        ascending = HIGHER_IS_BETTER.get(metric, True)
        normalized = _sector_normalized_scores(df, metric, ascending=ascending)
        valid = normalized.notna().astype(float)
        score_numer += normalized.fillna(0.0) * weight
        score_denom += valid * weight

    df['composite_score'] = np.where(score_denom > 0, score_numer / score_denom, np.nan)
    return df


def _sheet_name_for_preset(preset_name: str) -> str:
    safe_name = f'preset_{preset_name}'.replace(' ', '_').replace('/', '_')
    return safe_name[:31]


def _apply_composite_formatting(output_path: str, sheet_name: str, column_name: str = 'composite_score') -> None:
    try:
        workbook = load_workbook(output_path)
    except Exception:
        return
    if sheet_name not in workbook.sheetnames:
        return
    worksheet = workbook[sheet_name]
    header_row = next(worksheet.iter_rows(min_row=1, max_row=1, values_only=True))
    headers = list(header_row)
    if column_name not in headers:
        workbook.save(output_path)
        return
    col_idx = headers.index(column_name) + 1
    values = []
    for row in worksheet.iter_rows(min_row=2, min_col=col_idx, max_col=col_idx, values_only=True):
        if row and row[0] is not None:
            try:
                values.append(float(row[0]))
            except (TypeError, ValueError):
                pass
    if not values:
        workbook.save(output_path)
        return
    top_cutoff = np.percentile(values, 90)
    bottom_cutoff = np.percentile(values, 10)
    green_fill = PatternFill(start_color='C6EFCE', end_color='C6EFCE', fill_type='solid')
    red_fill = PatternFill(start_color='FFC7CE', end_color='FFC7CE', fill_type='solid')

    for row in worksheet.iter_rows(min_row=2, min_col=col_idx, max_col=col_idx):
        cell = row[0]
        if cell.value is None:
            continue
        try:
            value = float(cell.value)
        except (TypeError, ValueError):
            continue
        if value >= top_cutoff:
            cell.fill = green_fill
        elif value <= bottom_cutoff:
            cell.fill = red_fill

    workbook.save(output_path)


def load_screener_config(config_path: str = 'screener_config.yaml') -> Dict:
    config_path = Path(config_path)
    if not config_path.exists():
        raise FileNotFoundError(f"Screener config not found: {config_path}")
    with open(config_path, 'r', encoding='utf-8') as fh:
        config = yaml.safe_load(fh) or {}
    return config


def get_selected_thresholds(config: Dict) -> Dict[str, float]:
    presets = config.get('presets', {})
    selected = config.get('selected_preset') or config.get('preset') or 'balanced'
    preset = presets.get(selected) if presets else DEFAULT_PRESETS.get(selected)
    active = {}
    if preset is None:
        preset = DEFAULT_PRESETS.get('balanced', {})
    active.update(preset.get('filters', {}))
    active.update(config.get('custom_thresholds', {}) or {})
    return {k: v for k, v in active.items() if k in FILTER_COLUMN_MAP and v is not None}


def _parse_numeric_threshold(value) -> Optional[float]:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _load_dataframe(engine=None, query: str = '') -> pd.DataFrame:
    eng = engine or get_engine()
    return pd.read_sql_query(query, eng)


def build_screener_dataframe(engine=None) -> pd.DataFrame:
    eng = engine or get_engine()
    financial_ratios = pd.read_sql_query('SELECT * FROM financial_ratios', eng)
    if financial_ratios.empty:
        return financial_ratios

    profit_df = pd.read_sql_query(
        'SELECT company_id, year, sales, operating_profit, eps, dividend FROM profitandloss', eng
    )
    balancesheet_df = pd.read_sql_query('SELECT company_id, year, equity, assets FROM balancesheet', eng)
    cashflow_df = pd.read_sql_query('SELECT company_id, year, net_cash FROM cashflow', eng)
    stock_prices_df = pd.read_sql_query('SELECT company_id, date, close FROM stock_prices', eng)
    sectors_df = pd.read_sql_query('SELECT sector_id, name FROM sectors', eng)

    stock_prices_df['date'] = pd.to_datetime(stock_prices_df['date'], errors='coerce')
    stock_prices_df['year'] = stock_prices_df['date'].dt.year
    avg_price = (
        stock_prices_df.groupby(['company_id', 'year'])['close']
        .mean()
        .reset_index(name='avg_price')
    )

    try:
        companies_df = pd.read_sql_query('SELECT company_id, sector_id, name AS company_name FROM companies', eng)
    except Exception:
        companies_df = pd.read_sql_query('SELECT company_id, sector_id FROM companies', eng)
        companies_df['company_name'] = None

    df = financial_ratios.merge(profit_df, on=['company_id', 'year'], how='left')
    df = df.merge(balancesheet_df, on=['company_id', 'year'], how='left')
    df = df.merge(cashflow_df, on=['company_id', 'year'], how='left')
    df = df.merge(avg_price, on=['company_id', 'year'], how='left')
    df = df.merge(companies_df, on=['company_id'], how='left')
    df = df.merge(sectors_df, on=['sector_id'], how='left')

    df['net_profit'] = df['operating_profit']
    df['sales'] = df['sales']
    df['free_cash_flow'] = df['net_cash']
    if 'free_cash_flow' not in df.columns:
        df['free_cash_flow'] = np.nan
    df['interest_coverage'] = df.get('interest_coverage', np.inf)
    df['interest_coverage'] = df['interest_coverage'].replace({None: np.inf})

    df['shares_outstanding'] = None
    with np.errstate(divide='ignore', invalid='ignore'):
        shares = df['operating_profit'] / df['eps']
        shares = shares.where((shares > 0) & df['eps'].notna() & df['operating_profit'].notna())
        df['shares_outstanding'] = shares

    df['market_cap'] = None
    df.loc[df['avg_price'].notna() & df['shares_outstanding'].notna(), 'market_cap'] = (
        df.loc[df['avg_price'].notna() & df['shares_outstanding'].notna(), 'avg_price']
        * df.loc[df['avg_price'].notna() & df['shares_outstanding'].notna(), 'shares_outstanding']
    )

    df['book_value_per_share'] = None
    valid_book = df['equity'].notna() & df['shares_outstanding'].notna() & (df['shares_outstanding'] != 0)
    df.loc[valid_book, 'book_value_per_share'] = df.loc[valid_book, 'equity'] / df.loc[valid_book, 'shares_outstanding']

    df['price_to_book'] = None
    valid_pb = df['avg_price'].notna() & df['book_value_per_share'].notna() & (df['book_value_per_share'] != 0)
    df.loc[valid_pb, 'price_to_book'] = df.loc[valid_pb, 'avg_price'] / df.loc[valid_pb, 'book_value_per_share']

    df['dividend_yield_pct'] = None
    valid_yield = (
        df['dividend'].notna()
        & df['shares_outstanding'].notna()
        & df['avg_price'].notna()
        & (df['avg_price'] != 0)
    )
    df.loc[valid_yield, 'dividend_yield_pct'] = (
        df.loc[valid_yield, 'dividend']
        / df.loc[valid_yield, 'shares_outstanding']
        / df.loc[valid_yield, 'avg_price']
        * 100.0
    )

    if 'return_on_capital_employed_pct' not in df.columns:
        df['return_on_capital_employed_pct'] = df.get('return_on_capital_employed_pct', None)

    df = df.sort_values(['company_id', 'year'], ascending=[True, True]).copy()
    df['fcf_positive_flag'] = np.where(df['free_cash_flow'].notna() & (df['free_cash_flow'] >= 0), 1, 0)
    df['latest_year_flag'] = df.groupby('company_id')['year'].transform(lambda grp: np.where(grp == grp.max(), 1, 0))
    df['de_yoy_declining'] = df.groupby('company_id')['debt_to_equity'].diff().lt(0).fillna(False).astype(int)

    fcf_values = []
    revenue_cagr_3yr = []
    fcf_cagr_5yr = []
    for company_id, group in df.groupby('company_id', sort=False):
        sales_history = []
        fcf_history = []
        for _, row in group.iterrows():
            sales_history.append(row.get('sales'))
            fcf_history.append(row.get('free_cash_flow'))
            revenue_cagr_3yr.append(
                compute_cagr_for_series(sales_history, 3)[0] if len(sales_history) >= 4 else None
            )
            fcf_cagr_5yr.append(
                compute_cagr_for_series(fcf_history, 5)[0] if len(fcf_history) >= 6 else None
            )
    df['revenue_cagr_3yr'] = revenue_cagr_3yr
    df['fcf_cagr_5yr'] = fcf_cagr_5yr

    cfo_pat_values = []
    for _, row in df.iterrows():
        cfo = row.get('free_cash_flow')
        pat = row.get('operating_profit')
        if pd.notna(cfo) and pd.notna(pat) and pat != 0:
            cfo_pat_values.append(cfo / pat)
        else:
            cfo_pat_values.append(None)
    df['cfo_pat_ratio'] = cfo_pat_values

    return df


def apply_threshold_filters(
    financial_ratios: pd.DataFrame,
    thresholds: Dict[str, float],
    engine=None,
) -> pd.DataFrame:
    if financial_ratios.empty:
        return financial_ratios
    df = financial_ratios.copy()
    eng = engine or get_engine()
    companies = pd.read_sql_query('SELECT company_id, sector_id FROM companies', eng)
    sectors = pd.read_sql_query('SELECT sector_id, name FROM sectors', eng)
    companies = companies.merge(sectors, on='sector_id', how='left')

    for name, threshold in thresholds.items():
        if threshold is None:
            continue
        if name not in FILTER_COLUMN_MAP:
            continue
        metric = FILTER_COLUMN_MAP[name]
        if metric not in df.columns:
            df = df.copy()
            df[metric] = np.nan
        threshold_value = _parse_numeric_threshold(threshold)
        if threshold_value is None:
            continue

        if name == 'de_max':
            merged = df.merge(companies, on='company_id', how='left')
            if 'name' in merged.columns:
                sector_name = merged['name']
            elif 'name_y' in merged.columns:
                sector_name = merged['name_y']
            elif 'name_x' in merged.columns:
                sector_name = merged['name_x']
            else:
                sector_name = pd.Series([''] * len(merged), index=merged.index)
            sector_name = sector_name.fillna('').astype(str).str.strip().str.lower()
            is_financials = sector_name == 'financials'
            valid_de = merged['debt_to_equity'].notna() & (merged['debt_to_equity'] <= threshold_value)
            keep = is_financials | valid_de
            df = merged.loc[keep, df.columns.intersection(merged.columns)].copy()
            continue

        if name == 'icr_min':
            values = pd.to_numeric(df[metric], errors='coerce')
            positive_inf = np.isinf(values) & (values > 0)
            keep = values.notna() & (positive_inf | (values >= threshold_value))
            df = df.loc[keep].copy()
            continue

        if name.endswith('_min'):
            values = pd.to_numeric(df[metric], errors='coerce')
            df = df.loc[values.notna() & (values >= threshold_value)].copy()
            continue

        if name.endswith('_max'):
            values = pd.to_numeric(df[metric], errors='coerce')
            df = df.loc[values.notna() & (values <= threshold_value)].copy()
            continue

    sort_cols = ['composite_score', 'composite_quality_score', 'return_on_equity_pct', 'company_id']
    for col in sort_cols:
        if col not in df.columns:
            df[col] = np.nan
    df = df.sort_values(by=sort_cols, ascending=[False, False, False, True]).reset_index(drop=True)
    return df


def compute_peer_percentiles(
    financial_ratios: pd.DataFrame,
    peer_groups: pd.DataFrame,
    metrics: Optional[List[str]] = None,
) -> pd.DataFrame:
    return analytics_compute_peer_percentiles(
        financial_ratios=financial_ratios,
        peer_groups=peer_groups,
        metrics=metrics,
    )


def persist_peer_percentiles(
    peer_percentiles: pd.DataFrame,
    engine=None,
    table_name: str = 'peer_percentiles',
) -> int:
    if peer_percentiles is None or peer_percentiles.empty:
        return 0
    eng = engine or get_engine()
    peer_percentiles.to_sql(table_name, eng, if_exists='replace', index=False)
    return len(peer_percentiles)


def export_screener_output(
    filtered_df: pd.DataFrame,
    thresholds: Dict[str, float],
    output_path: str = 'output/screener_output.xlsx',
    selected_preset: Optional[str] = None,
    preset_results: Optional[Dict[str, pd.DataFrame]] = None,
) -> str:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    thresholds_rows = [
        {'filter': k, 'threshold': v} for k, v in thresholds.items()
    ]
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        filtered_df.to_excel(writer, sheet_name='filtered', index=False)
        pd.DataFrame(thresholds_rows).to_excel(writer, sheet_name='active_thresholds', index=False)
        if preset_results:
            preset_summary_rows = []
            for preset_name, preset_df in preset_results.items():
                sheet_name = _sheet_name_for_preset(preset_name)
                preset_df.to_excel(writer, sheet_name=sheet_name, index=False)
                preset_summary_rows.append(
                    {
                        'preset': preset_name,
                        'label': preset_name,
                        'selected': int(preset_name == selected_preset),
                        'filtered_rows': len(preset_df),
                    }
                )
            pd.DataFrame(preset_summary_rows).to_excel(writer, sheet_name='preset_summary', index=False)
        summary = pd.DataFrame([
            {'name': 'filtered_rows', 'value': len(filtered_df)},
            {'name': 'metric_count', 'value': len(filtered_df.columns)},
            {'name': 'preset_count', 'value': len(preset_results) if preset_results else 0},
        ])
        summary.to_excel(writer, sheet_name='summary', index=False)
    if selected_preset:
        _apply_composite_formatting(output_path, _sheet_name_for_preset(selected_preset), column_name='composite_score')
    else:
        _apply_composite_formatting(output_path, 'filtered', column_name='composite_score')
    if preset_results:
        for preset_name in preset_results:
            _apply_composite_formatting(output_path, _sheet_name_for_preset(preset_name), column_name='composite_score')
    return output_path


def _sanitize_sheet_name(value: str) -> str:
    safe = str(value).replace('/', '_').replace('\\', '_').replace('*', '_').replace('?', '_').replace('[', '_').replace(']', '_')
    return safe[:31]


def _colour_cell(value):
    if value is None:
        return None
    try:
        pct = float(value)
    except (TypeError, ValueError):
        return None
    if pct >= 75.0:
        return PatternFill(start_color='C6EFCE', end_color='C6EFCE', fill_type='solid')
    if pct <= 25.0:
        return PatternFill(start_color='FFC7CE', end_color='FFC7CE', fill_type='solid')
    return PatternFill(start_color='FFEB9C', end_color='FFEB9C', fill_type='solid')


def _style_peer_comparison_workbook(
    output_path: str,
    sheet_names: List[str],
    metric_columns: List[str],
    percentile_columns: List[str],
    benchmark_map: Dict[str, int],
) -> None:
    workbook = load_workbook(output_path)
    gold_fill = PatternFill(start_color='FFD700', end_color='FFD700', fill_type='solid')
    median_fill = PatternFill(start_color='D9D9D9', end_color='D9D9D9', fill_type='solid')
    for sheet_name in sheet_names:
        if sheet_name not in workbook.sheetnames:
            continue
        ws = workbook[sheet_name]
        header_values = next(ws.iter_rows(min_row=1, max_row=1, values_only=True))
        headers = [value for value in header_values]
        percent_idx = [headers.index(col) + 1 for col in percentile_columns if col in headers]
        benchmark_id = benchmark_map.get(sheet_name)
        benchmark_row_idx = None
        id_idx = headers.index('company_id') + 1 if 'company_id' in headers else None
        for row in ws.iter_rows(min_row=2, max_row=ws.max_row, values_only=False):
            if id_idx is None:
                continue
            cell = row[id_idx - 1]
            if benchmark_id is not None and cell.value == benchmark_id:
                benchmark_row_idx = cell.row
                for c in row:
                    c.fill = gold_fill
            for col_idx in percent_idx:
                pct_cell = ws.cell(row=cell.row, column=col_idx)
                fill = _colour_cell(pct_cell.value)
                if fill is not None:
                    pct_cell.fill = fill
        if benchmark_row_idx is not None:
            bottom_row = ws.max_row
            if bottom_row > benchmark_row_idx:
                pass
        if ws.max_row >= 2:
            summary_row = ws.max_row
            for header, col_idx in zip(headers, range(1, len(headers) + 1)):
                if header in metric_columns:
                    values = []
                    for row in ws.iter_rows(min_row=2, max_row=ws.max_row - 1, min_col=col_idx, max_col=col_idx, values_only=True):
                        v = row[0]
                        if isinstance(v, (int, float)):
                            values.append(v)
                    median_val = np.median(values) if values else None
                    cell = ws.cell(row=summary_row, column=col_idx)
                    cell.value = float(median_val) if median_val is not None else None
                    cell.fill = median_fill
                elif header == 'company_name':
                    ws.cell(row=summary_row, column=col_idx).value = 'median'
                    ws.cell(row=summary_row, column=col_idx).fill = median_fill
                elif header == 'company_id':
                    ws.cell(row=summary_row, column=col_idx).value = 'median'
                    ws.cell(row=summary_row, column=col_idx).fill = median_fill
    workbook.save(output_path)


def _build_peer_comparison_sheets(
    peer_percentiles: pd.DataFrame,
    screener_df: pd.DataFrame,
    peer_groups: pd.DataFrame,
) -> Dict[str, pd.DataFrame]:
    if 'year' in screener_df.columns:
        latest = screener_df.sort_values(['company_id', 'year']).groupby('company_id', sort=False).last().reset_index()
    else:
        latest = screener_df.groupby('company_id', sort=False).last().reset_index()
    metric_cols = [m for m in PEER_COMPARISON_METRICS if m in latest.columns]
    key_cols = ['company_id'] + (['company_name'] if 'company_name' in latest.columns else [])
    latest = latest[key_cols + metric_cols].copy()
    group_names = sorted(peer_groups['name'].dropna().unique())
    result = {}
    for group_name in group_names:
        group_ids = peer_groups.loc[peer_groups['name'] == group_name, 'company_id'].unique().tolist()
        group_df = latest[latest['company_id'].isin(group_ids)].copy()
        if group_df.empty:
            continue
        metrics = [m for m in PEER_COMPARISON_METRICS if m in group_df.columns]
        pct_col = 'percentile_rank' if 'percentile_rank' in peer_percentiles.columns else 'percentile'
        group_key = 'peer_group_name' if 'peer_group_name' in peer_percentiles.columns else 'group_name'
        pivot = (
            peer_percentiles.loc[peer_percentiles[group_key] == group_name]
            .pivot(index='company_id', columns='metric', values=pct_col)
        )
        pivot = pivot.reindex(group_df['company_id']).reset_index()
        pivot.columns.name = None
        pivot = pivot.rename(columns={metric: f'{metric}_percentile' for metric in pivot.columns if metric != 'company_id'})
        sheet_df = group_df.merge(pivot, on='company_id', how='left')
        benchmark_company_id = group_df.sort_values('return_on_equity_pct', ascending=False).iloc[0]['company_id']
        sheet_df['benchmark_highlight'] = sheet_df['company_id'] == benchmark_company_id
        summary = {'company_id': 'median', 'company_name': 'median'}
        for metric in metrics:
            summary[metric] = float(group_df[metric].median(skipna=True)) if pd.notna(group_df[metric].median(skipna=True)) else None
        for col in sheet_df.columns:
            if col.endswith('_percentile'):
                summary[col] = float(sheet_df[col].median(skipna=True)) if pd.notna(sheet_df[col].median(skipna=True)) else None
        summary_row = pd.DataFrame([summary], columns=sheet_df.columns)
        sheet_df = pd.concat([sheet_df, summary_row], ignore_index=True)
        sheet_name = _sanitize_sheet_name(group_name)
        result[sheet_name] = sheet_df
    return result


def export_peer_comparison(
    peer_percentiles: pd.DataFrame,
    screener_df: pd.DataFrame,
    peer_groups: Optional[pd.DataFrame] = None,
    output_path: str = 'output/peer_comparison.xlsx',
) -> str:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    if peer_groups is None:
        if peer_percentiles is None or peer_percentiles.empty:
            peer_groups = pd.DataFrame(columns=['name', 'company_id'])
        else:
            group_col = 'peer_group_name' if 'peer_group_name' in peer_percentiles.columns else 'group_name'
            peer_groups = (
                peer_percentiles[[group_col, 'company_id']]
                .drop_duplicates()
                .rename(columns={group_col: 'name'})
            )
    sheet_frames = _build_peer_comparison_sheets(peer_percentiles, screener_df, peer_groups)
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        for sheet_name, df in sheet_frames.items():
            df.to_excel(writer, sheet_name=sheet_name, index=False)
    metric_columns = [m for m in PEER_COMPARISON_METRICS if m in screener_df.columns]
    percentile_columns = [f'{m}_percentile' for m in metric_columns]
    benchmark_map = {sheet_name: int(df.loc[df['benchmark_highlight'] == True, 'company_id'].iloc[0]) if 'benchmark_highlight' in df.columns and df['benchmark_highlight'].any() else None for sheet_name, df in sheet_frames.items()}
    _style_peer_comparison_workbook(output_path, list(sheet_frames.keys()), metric_columns, percentile_columns, benchmark_map)
    return output_path


def generate_screener_reports(
    engine=None,
    config_path: str = 'screener_config.yaml',
    screener_output_path: str = 'output/screener_output.xlsx',
    peer_output_path: str = 'output/peer_comparison.xlsx',
) -> Dict[str, str]:
    eng = engine or get_engine()
    config = load_screener_config(config_path)
    thresholds = get_selected_thresholds(config)
    screener_df = build_screener_dataframe(engine=eng)
    screener_df = _compute_composite_score(screener_df)
    filtered_df = apply_threshold_filters(screener_df, thresholds, engine=eng)

    preset_results = {}
    presets = config.get('presets') or DEFAULT_PRESETS
    for preset_name, preset_config in presets.items():
        preset_thresholds = {
            k: v for k, v in preset_config.get('filters', {}).items()
            if k in FILTER_COLUMN_MAP and v is not None
        }
        preset_results[preset_name] = apply_threshold_filters(screener_df, preset_thresholds, engine=eng)

    screener_file = export_screener_output(
        filtered_df,
        thresholds,
        output_path=screener_output_path,
        selected_preset=config.get('selected_preset') or config.get('preset'),
        preset_results=preset_results,
    )
    peer_groups = pd.read_sql_query('SELECT * FROM peer_groups', eng)
    peer_percentiles = compute_peer_percentiles(screener_df, peer_groups)
    persist_peer_percentiles(peer_percentiles, engine=eng)
    peer_file = export_peer_comparison(peer_percentiles, screener_df, output_path=peer_output_path)
    return {
        'screener_output': screener_file,
        'peer_comparison': peer_file,
        'filtered_rows': len(filtered_df),
        'peer_rows': len(peer_percentiles),
        'preset_counts': {name: len(df) for name, df in preset_results.items()},
    }
