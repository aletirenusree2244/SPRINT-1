import os
from typing import Dict, List, Optional, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RADAR_METRICS: List[Tuple[str, str, bool]] = [
    ('return_on_equity_pct', 'ROE', True),
    ('return_on_capital_employed_pct', 'ROCE', True),
    ('net_profit_margin_pct', 'NPM', True),
    ('debt_to_equity', 'D/E', False),
    ('cfo_pat_ratio', 'FCF score', True),
    ('pat_cagr_5yr', 'PAT CAGR 5yr', True),
    ('revenue_cagr_5yr', 'Revenue CAGR 5yr', True),
    ('composite_score', 'Composite Score', True),
]


def _normalize_metric(
    values: pd.Series,
    ascending: bool = True,
) -> pd.Series:
    numeric = pd.to_numeric(values, errors='coerce')
    if numeric.dropna().empty:
        return pd.Series(0.5, index=values.index)
    if not ascending:
        numeric = -numeric
    low = numeric.min()
    high = numeric.max()
    if pd.isna(low) or pd.isna(high) or low == high:
        return pd.Series(0.5, index=values.index)
    normalized = (numeric - low) / (high - low)
    return normalized.fillna(0.0)


def _build_radar_values(
    company_values: pd.Series,
    comparison_values: pd.Series,
    ascending: bool,
) -> Tuple[List[float], List[float]]:
    all_values = pd.concat([company_values, comparison_values], axis=0)
    normalized = _normalize_metric(all_values, ascending=ascending)
    company_norm = normalized.loc[company_values.index].tolist()
    comparison_norm = normalized.loc[comparison_values.index].tolist()
    return company_norm, comparison_norm


def _safe_label(name: str) -> str:
    return ''.join(ch if ch.isalnum() or ch in (' ', '_') else '_' for ch in name).strip()


def _plot_radar_chart(
    labels: List[str],
    company_values: List[float],
    average_values: List[float],
    title: str,
    output_path: str,
) -> str:
    angles = np.linspace(0, 2 * np.pi, len(labels), endpoint=False).tolist()
    company_values = company_values + [company_values[0]]
    average_values = average_values + [average_values[0]]
    angles = angles + [angles[0]]

    plt.figure(figsize=(7, 7))
    ax = plt.subplot(111, polar=True)
    ax.plot(angles, average_values, color='gray', linestyle='--', linewidth=1.5, label='Peer average')
    ax.plot(angles, company_values, color='tab:blue', linewidth=2, label='Company')
    ax.fill(angles, company_values, color='tab:blue', alpha=0.25)
    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)
    ax.set_thetagrids(np.degrees(angles[:-1]), labels)
    ax.set_ylim(0, 1)
    ax.set_title(title, fontsize=12, pad=20)
    ax.tick_params(axis='x', labelsize=10)
    ax.tick_params(axis='y', labelsize=8)
    ax.grid(alpha=0.6)
    ax.legend(loc='upper right', bbox_to_anchor=(1.2, 1.1), fontsize=9)
    plt.tight_layout()
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    plt.savefig(output_path, dpi=150)
    plt.close()
    return output_path


def _plot_single_metric_chart(
    label: str,
    company_value: float,
    reference_value: float,
    title: str,
    output_path: str,
) -> str:
    plt.figure(figsize=(6, 4))
    x = [0, 1]
    plt.bar(x, [company_value, reference_value], color=['tab:blue', 'gray'], alpha=0.8)
    plt.xticks(x, [label, 'Nifty avg'], fontsize=10)
    plt.ylim(0, 1)
    plt.ylabel('Normalized score', fontsize=10)
    plt.title(title, fontsize=12)
    plt.grid(axis='y', alpha=0.4)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    plt.tight_layout()
    plt.savefig(output_path, dpi=150)
    plt.close()
    return output_path


def generate_radar_charts(
    screener_df: pd.DataFrame,
    peer_groups: pd.DataFrame,
    output_dir: str = 'reports/radar_charts',
) -> List[str]:
    if screener_df.empty:
        return []

    latest = screener_df.sort_values(['company_id', 'year']).groupby('company_id', sort=False).last().reset_index()
    latest = latest.set_index('company_id')
    company_names = screener_df[['company_id', 'company_name']].drop_duplicates('company_id').set_index('company_id')['company_name']
    all_companies = latest.index.unique()
    peer_groups = peer_groups.copy()
    group_map = peer_groups.groupby('name')['company_id'].apply(list).to_dict()
    company_to_group = peer_groups.set_index('company_id')['name'].to_dict()
    output_paths = []

    overall_avg_rows = []
    for metric, _, _ in RADAR_METRICS:
        overall_avg_rows.append(latest.get(metric, pd.Series(dtype=float)).astype(float).mean(skipna=True))
    overall_avg = pd.Series(overall_avg_rows, index=[metric for metric, _, _ in RADAR_METRICS])

    for company_id in all_companies:
        company_name = company_names.get(company_id, f'company_{company_id}')
        group_name = company_to_group.get(company_id)

        if group_name and group_name in group_map:
            peer_ids = group_map[group_name]
            peer_data = latest.loc[latest.index.intersection(peer_ids)]
            title = f'{company_name} — {group_name}'
            is_standalone = False
        else:
            peer_data = latest
            title = f'{company_name} — Nifty 100 average'
            is_standalone = True

        if is_standalone:
            metric, label, ascending = 'composite_score', 'Composite Score', True
            company_val = latest.at[company_id, metric] if metric in latest.columns else None
            avg_val = float(latest[metric].astype(float).mean(skipna=True)) if metric in latest.columns else 0.0
            file_name = f'{company_id}_radar.png'
            output_path = os.path.join(output_dir, file_name)
            _plot_single_metric_chart(label, float(company_val) if pd.notna(company_val) else 0.0, avg_val, title, output_path)
            output_paths.append(output_path)
            continue

        company_vals = []
        peer_avg_vals = []
        for metric, label, ascending in RADAR_METRICS:
            company_val = latest.at[company_id, metric] if metric in latest.columns else None
            comparison_series = peer_data[metric] if metric in peer_data.columns else pd.Series(dtype=float)
            if comparison_series.empty:
                comparison_series = pd.Series([np.nan])
            company_series = pd.Series([company_val], index=['company'])
            comp_values = comparison_series.astype(float)
            combined = pd.concat([company_series, comp_values], axis=0)
            if combined.dropna().empty:
                company_norm = 0.0
                avg_norm = 0.0
            else:
                if not ascending:
                    combined = -combined
                low = combined.min()
                high = combined.max()
                if pd.isna(low) or pd.isna(high) or low == high:
                    company_norm = 0.5 if pd.notna(company_val) else 0.0
                    avg_norm = 0.5 if comp_values.dropna().any() else 0.0
                else:
                    company_norm = ((company_val - low) / (high - low)) if pd.notna(company_val) else 0.0
                    avg_norm = ((comp_values.mean(skipna=True) - low) / (high - low)) if pd.notna(comp_values.mean(skipna=True)) else 0.0
            company_vals.append(float(company_norm))
            peer_avg_vals.append(float(avg_norm))

        file_name = f'{company_id}_radar.png'
        output_path = os.path.join(output_dir, file_name)
        _plot_radar_chart([label for _, label, _ in RADAR_METRICS], company_vals, peer_avg_vals, title, output_path)
        output_paths.append(output_path)

    return output_paths
