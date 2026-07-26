"""Cash flow KPI wrappers for Sprint 2."""

from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import pandas as pd

from .cashflow import (
    free_cash_flow,
    cfo_quality_score,
    capex_intensity,
    capex_intensity_label,
    fcf_conversion_rate,
    capital_allocation_pattern,
    generate_capital_allocation_csv,
)

OUTPUT_DIR = Path(__file__).resolve().parents[2] / "output"

__all__ = [
    'free_cash_flow',
    'cfo_quality_score',
    'capex_intensity',
    'capex_intensity_label',
    'fcf_conversion_rate',
    'capital_allocation_pattern',
    'generate_capital_allocation_csv',
    'export_cashflow_intelligence_outputs',
    'export_cashflow_intelligence_outputs_from_engine',
]


def _safe_float(value) -> Optional[float]:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _build_cashflow_intelligence_df(profit_df: pd.DataFrame, cashflow_df: pd.DataFrame) -> pd.DataFrame:
    if profit_df is None:
        profit_df = pd.DataFrame(columns=['company_id', 'year', 'operating_profit'])
    if cashflow_df is None:
        cashflow_df = pd.DataFrame(columns=['company_id', 'year', 'net_cash_flow'])

    cashflow_df = cashflow_df.copy()
    profit_df = profit_df.copy()

    if 'net_cash_flow' not in cashflow_df.columns and 'net_cash' in cashflow_df.columns:
        cashflow_df = cashflow_df.rename(columns={'net_cash': 'net_cash_flow'})

    merged = cashflow_df.merge(
        profit_df[['company_id', 'year', 'operating_profit']],
        on=['company_id', 'year'],
        how='left',
    )
    merged['free_cash_flow'] = merged['net_cash_flow']
    merged['fcf_conversion_rate_pct'] = merged.apply(
        lambda row: fcf_conversion_rate(row['free_cash_flow'], row.get('operating_profit')),
        axis=1,
    )

    summaries: List[Dict[str, Optional[float]]] = []
    for company_id, group in merged.groupby('company_id', sort=False):
        score, label = cfo_quality_score(
            group['free_cash_flow'].tolist(),
            group['operating_profit'].tolist(),
        )
        summaries.append(
            {
                'company_id': company_id,
                'cfo_quality_score_5yr': score,
                'cfo_quality_label_5yr': label,
            }
        )

    summary_df = pd.DataFrame(summaries)
    merged = merged.merge(summary_df, on='company_id', how='left')

    def _distress_reasons(row):
        reasons = []
        if row.get('free_cash_flow') is not None and row['free_cash_flow'] < 0:
            reasons.append('Negative cash flow')
        if row.get('operating_profit') is not None and row['operating_profit'] < 0:
            reasons.append('Negative operating profit')
        if row.get('fcf_conversion_rate_pct') is not None and row['fcf_conversion_rate_pct'] < 0:
            reasons.append('Negative FCF conversion')
        if row.get('cfo_quality_label_5yr') == 'Accrual Risk':
            reasons.append('Accrual risk')
        if row.get('cfo_quality_label_5yr') == 'PAT_ZERO':
            reasons.append('PAT zero')
        return '; '.join(reasons)

    merged['distress_reasons'] = merged.apply(_distress_reasons, axis=1)
    merged['distress_alert'] = merged['distress_reasons'].astype(bool)

    cols = [
        'company_id',
        'year',
        'net_cash_flow',
        'operating_profit',
        'free_cash_flow',
        'fcf_conversion_rate_pct',
        'cfo_quality_score_5yr',
        'cfo_quality_label_5yr',
        'distress_alert',
        'distress_reasons',
    ]
    return merged[cols]


def export_cashflow_intelligence_outputs(
    profit_df: pd.DataFrame,
    cashflow_df: pd.DataFrame,
    output_excel: str = 'output/cashflow_intelligence.xlsx',
    output_csv: str = 'output/distress_alerts.csv',
) -> Dict[str, str]:
    result = _build_cashflow_intelligence_df(profit_df, cashflow_df)
    Path(output_excel).parent.mkdir(parents=True, exist_ok=True)
    result.to_excel(output_excel, index=False)
    result[result['distress_alert']].to_csv(output_csv, index=False)
    return {
        'xlsx': output_excel,
        'csv': output_csv,
    }


def export_cashflow_intelligence_outputs_from_engine(
    engine=None,
    output_excel: str = 'output/cashflow_intelligence.xlsx',
    output_csv: str = 'output/distress_alerts.csv',
) -> Dict[str, str]:
    import pandas as pd

    if engine is None:
        from src.etl.loader import get_engine

        engine = get_engine()

    profit_df = pd.read_sql_query('SELECT company_id, year, operating_profit FROM profitandloss', engine)
    cashflow_df = pd.read_sql_query('SELECT company_id, year, net_cash AS net_cash_flow FROM cashflow', engine)
    return export_cashflow_intelligence_outputs(
        profit_df=profit_df,
        cashflow_df=cashflow_df,
        output_excel=output_excel,
        output_csv=output_csv,
    )
