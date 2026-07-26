"""Compute and write ratio edge case logs for ROCE/ROE anomalies."""

from typing import Dict, List, Optional

from .ratios import categorize_ratio_discrepancy

FINANCIALS_KEYWORDS = {'bank', 'nbfc', 'insurance', 'financial', 'finance'}


def _normalize_string(value) -> Optional[str]:
    if value is None:
        return None
    try:
        return str(value).strip().lower()
    except Exception:
        return None


def _company_broad_sector(company_row: Dict, sector_row: Optional[Dict]) -> Optional[str]:
    if company_row is None:
        return None
    if 'broad_sector' in company_row and company_row.get('broad_sector'):
        return company_row.get('broad_sector')
    if sector_row is None:
        return None
    return sector_row.get('name')


def collect_ratio_edge_cases(
    financial_ratios: List[Dict],
    companies: List[Dict],
    sectors: Optional[List[Dict]] = None,
    threshold_pct: float = 5.0,
) -> List[Dict]:
    """Collect edge case records for ROCE and ROE differences > threshold."""
    company_map = {int(c.get('company_id')): c for c in companies if c.get('company_id') is not None}
    sector_map = {int(s.get('sector_id')): s for s in sectors or [] if s.get('sector_id') is not None}
    records = []

    for row in financial_ratios:
        company_id = row.get('company_id')
        if company_id is None:
            continue
        company = company_map.get(int(company_id), {})
        sector = None
        if company and 'sector_id' in company and company.get('sector_id') is not None:
            sector = sector_map.get(int(company.get('sector_id')))

        company_name = company.get('name') if company else None
        ticker = company.get('ticker') if company else None
        broad_sector = _company_broad_sector(company, sector)

        for ratio_name, source_col in [
            ('ROCE', 'roce_percentage'),
            ('ROE', 'roe_percentage'),
        ]:
            computed_col = 'return_on_capital_employed_pct' if ratio_name == 'ROCE' else 'return_on_equity_pct'
            computed = row.get(computed_col)
            source = None
            if company and source_col in company:
                source = company.get(source_col)
            if computed is None or source is None:
                continue
            try:
                computed_val = float(computed)
                source_val = float(source)
            except (TypeError, ValueError):
                continue

            diff = abs(computed_val - source_val)
            if diff <= threshold_pct:
                continue

            category = categorize_ratio_discrepancy(computed_val, source_val)
            records.append({
                'company_id': int(company_id),
                'company_name': company_name,
                'ticker': ticker,
                'year': row.get('year'),
                'broad_sector': broad_sector,
                'ratio': ratio_name,
                'computed': computed_val,
                'source': source_val,
                'difference': diff,
                'category': category,
            })
    return records


def write_ratio_edge_cases_log(records: List[Dict], output_path='output/ratio_edge_cases.log') -> str:
    """Write ratio discrepancy records to a log file."""
    import os

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as fh:
        fh.write('ratio_edge_cases\n')
        for r in records:
            fh.write(
                f"company_id={r.get('company_id')} name={r.get('company_name')} ticker={r.get('ticker')} year={r.get('year')} "
                f"ratio={r.get('ratio')} computed={r.get('computed'):.4f}% source={r.get('source'):.4f}% "
                f"diff={r.get('difference'):.4f}% category={r.get('category')}\n"
            )
        fh.write(f"total_anomalies={len(records)}\n")
    return output_path
