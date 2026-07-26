"""Cash flow KPI engine for Sprint 2 analytics."""

from typing import List, Optional, Sequence, Tuple


def _to_float(value) -> Optional[float]:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def free_cash_flow(operating_activity, investing_activity) -> Optional[float]:
    """Compute Free Cash Flow as operating_activity + investing_activity."""
    op = _to_float(operating_activity)
    inv = _to_float(investing_activity)
    if op is None or inv is None:
        return None
    return op + inv


def cfo_quality_score(cfo_values: Sequence, pat_values: Sequence, window: int = 5) -> Tuple[Optional[float], Optional[str]]:
    """Compute average CFO/PAT ratio over a window and return quality classification."""
    if cfo_values is None or pat_values is None:
        return None, 'INSUFFICIENT'
    if len(cfo_values) != len(pat_values) or len(cfo_values) < window:
        return None, 'INSUFFICIENT'

    ratios: List[float] = []
    for cfo, pat in zip(cfo_values[-window:], pat_values[-window:]):
        cfo_f = _to_float(cfo)
        pat_f = _to_float(pat)
        if cfo_f is None or pat_f is None:
            return None, 'INSUFFICIENT'
        if pat_f == 0:
            return None, 'PAT_ZERO'
        ratios.append(cfo_f / pat_f)

    if len(ratios) < window:
        return None, 'INSUFFICIENT'

    average = sum(ratios) / window
    if average > 1.0:
        label = 'High Quality'
    elif average >= 0.5:
        label = 'Moderate'
    else:
        label = 'Accrual Risk'
    return average, label


def capex_intensity(investing_activity, sales) -> Optional[float]:
    """Compute CapEx Intensity as abs(investing_activity) / sales * 100."""
    invest_f = _to_float(investing_activity)
    sales_f = _to_float(sales)
    if invest_f is None or sales_f is None or sales_f == 0:
        return None
    return abs(invest_f) / sales_f * 100


def capex_intensity_label(capex_intensity_value) -> Optional[str]:
    """Return CapEx intensity classification based on percentage."""
    if capex_intensity_value is None:
        return None
    if capex_intensity_value < 3.0:
        return 'Asset Light'
    if capex_intensity_value <= 8.0:
        return 'Moderate'
    return 'Capital Intensive'


def fcf_conversion_rate(fcf, operating_profit) -> Optional[float]:
    """Compute FCF Conversion Rate as FCF / operating_profit * 100."""
    fcf_f = _to_float(fcf)
    op_f = _to_float(operating_profit)
    if fcf_f is None or op_f is None or op_f == 0:
        return None
    return fcf_f / op_f * 100


def _sign_label(value) -> str:
    num = _to_float(value)
    if num is None:
        return '+'
    return '+' if num >= 0 else '-'


def capital_allocation_pattern(cfo, cfi, cff, cfo_pat_ratio=None) -> str:
    """Classify capital allocation pattern based on CFO, CFI and CFF signs."""
    cfo_sign = _sign_label(cfo)
    cfi_sign = _sign_label(cfi)
    cff_sign = _sign_label(cff)

    if cfo_sign == '+' and cfi_sign == '-' and cff_sign == '-':
        ratio = _to_float(cfo_pat_ratio)
        if ratio is not None and ratio > 1.0:
            return 'Shareholder Returns'
        return 'Reinvestor'
    if cfo_sign == '+' and cfi_sign == '+' and cff_sign == '-':
        return 'Liquidating Assets'
    if cfo_sign == '-' and cfi_sign == '+' and cff_sign == '+':
        return 'Distress Signal'
    if cfo_sign == '-' and cfi_sign == '-' and cff_sign == '+':
        return 'Growth Funded by Debt'
    if cfo_sign == '+' and cfi_sign == '+' and cff_sign == '+':
        return 'Cash Accumulator'
    if cfo_sign == '-' and cfi_sign == '-' and cff_sign == '-':
        return 'Pre-Revenue'
    if cfo_sign == '+' and cfi_sign == '-' and cff_sign == '+':
        return 'Mixed'
    return 'Mixed'


def generate_capital_allocation_csv(records, output_path='output/capital_allocation.csv') -> str:
    """Write capital allocation records to a CSV file."""
    import csv
    import os

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    fieldnames = ['company_id', 'year', 'cfo_sign', 'cfi_sign', 'cff_sign', 'pattern_label']
    with open(output_path, 'w', newline='', encoding='utf-8') as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for record in records:
            cfo = record.get('cfo')
            cfi = record.get('cfi')
            cff = record.get('cff')
            row = {
                'company_id': record.get('company_id'),
                'year': record.get('year'),
                'cfo_sign': _sign_label(cfo),
                'cfi_sign': _sign_label(cfi),
                'cff_sign': _sign_label(cff),
                'pattern_label': capital_allocation_pattern(cfo, cfi, cff, record.get('cfo_pat_ratio')),
            }
            writer.writerow(row)
    return output_path
