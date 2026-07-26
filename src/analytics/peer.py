from typing import List, Optional

import pandas as pd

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


def _percent_rank(series: pd.Series, ascending: bool = True) -> pd.Series:
    numeric = pd.to_numeric(series, errors='coerce')
    valid = numeric.dropna()
    if valid.empty:
        return pd.Series([None] * len(series), index=series.index)
    rank = numeric.rank(pct=True, method='average', ascending=ascending)
    return rank


def compute_peer_percentiles(
    financial_ratios: pd.DataFrame,
    peer_groups: pd.DataFrame,
    metrics: Optional[List[str]] = None,
) -> pd.DataFrame:
    metrics = metrics or PEER_METRICS

    if financial_ratios.empty or peer_groups.empty:
        return pd.DataFrame(columns=['company_id', 'peer_group_name', 'metric', 'value', 'percentile_rank', 'year'])

    merged = peer_groups.merge(financial_ratios, on='company_id', how='left')
    if merged.empty:
        return pd.DataFrame(columns=['company_id', 'peer_group_name', 'metric', 'value', 'percentile_rank', 'year'])

    rows = []
    for group_name, group_df in merged.groupby('name', sort=True):
        for metric in metrics:
            if metric not in group_df.columns:
                continue
            environment = group_df[metric]
            ascending = metric == 'debt_to_equity'
            rank_series = _percent_rank(environment, ascending=ascending)
            for idx, row in group_df.iterrows():
                value = row.get(metric)
                percentile = rank_series.at[idx]
                if pd.isna(percentile):
                    percentile_rank = None
                else:
                    percentile_rank = round(float(percentile) * 100.0, 2)
                rows.append(
                    {
                        'company_id': int(row['company_id']) if pd.notna(row.get('company_id')) else None,
                        'peer_group_name': group_name,
                        'metric': metric,
                        'value': float(value) if pd.notna(value) else None,
                        'percentile_rank': percentile_rank,
                        'year': int(row['year']) if pd.notna(row.get('year')) else None,
                    }
                )
    return pd.DataFrame(rows)
