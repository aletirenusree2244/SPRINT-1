"""Ratio engine for Sprint 2 analytics.

Implements profitability and capital efficiency ratio formulas for the financial ratios table.
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


def _to_float(value):
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def net_profit_margin(net_profit, sales) -> Optional[float]:
    """Compute Net Profit Margin as net_profit / sales * 100."""
    net_profit_f = _to_float(net_profit)
    sales_f = _to_float(sales)
    if sales_f is None or sales_f == 0:
        return None
    if net_profit_f is None:
        return None
    return (net_profit_f / sales_f) * 100


def operating_profit_margin(operating_profit, sales) -> Optional[float]:
    """Compute Operating Profit Margin as operating_profit / sales * 100."""
    op_f = _to_float(operating_profit)
    sales_f = _to_float(sales)
    if sales_f is None or sales_f == 0:
        return None
    if op_f is None:
        return None
    return (op_f / sales_f) * 100


def cross_check_opm(operating_profit, sales, opm_percentage, threshold: float = 1.0) -> Optional[float]:
    """Compute OPM and log if the provided opm_percentage differs by more than threshold."""
    computed = operating_profit_margin(operating_profit, sales)
    provided = _to_float(opm_percentage)
    if computed is None or provided is None:
        return computed

    diff = abs(computed - provided)
    if diff > threshold:
        logger.warning(
            "OPM cross-check mismatch: computed=%s%% provided=%s%% diff=%s%%",
            round(computed, 4),
            round(provided, 4),
            round(diff, 4),
        )
    return computed


def return_on_equity(net_profit, equity_capital, reserves) -> Optional[float]:
    """Compute ROE as net_profit / (equity_capital + reserves) * 100."""
    net_profit_f = _to_float(net_profit)
    equity_f = _to_float(equity_capital)
    reserves_f = _to_float(reserves)
    denom = 0.0
    if equity_f is not None:
        denom += equity_f
    if reserves_f is not None:
        denom += reserves_f
    if denom <= 0 or net_profit_f is None:
        return None
    return (net_profit_f / denom) * 100


def return_on_capital_employed(ebit, equity_capital, reserves, borrowings) -> Optional[float]:
    """Compute ROCE as EBIT / (equity + reserves + borrowings) * 100."""
    ebit_f = _to_float(ebit)
    equity_f = _to_float(equity_capital)
    reserves_f = _to_float(reserves)
    borrowings_f = _to_float(borrowings)
    denom = 0.0
    if equity_f is not None:
        denom += equity_f
    if reserves_f is not None:
        denom += reserves_f
    if borrowings_f is not None:
        denom += borrowings_f
    if denom <= 0 or ebit_f is None:
        return None
    return (ebit_f / denom) * 100


def debt_to_equity(borrowings, equity_capital, reserves) -> Optional[float]:
    """Compute Debt-to-Equity as borrowings / (equity_capital + reserves)."""
    borrowings_f = _to_float(borrowings)
    equity_f = _to_float(equity_capital)
    reserves_f = _to_float(reserves)
    if borrowings_f is None:
        return None
    if borrowings_f == 0:
        return 0.0
    denom = 0.0
    if equity_f is not None:
        denom += equity_f
    if reserves_f is not None:
        denom += reserves_f
    if denom == 0:
        return None
    return borrowings_f / denom


def _is_financials_broad_sector(broad_sector: Optional[str]) -> bool:
    if broad_sector is None:
        return False
    text = str(broad_sector).strip().lower()
    return any(keyword in text for keyword in ('financials', 'financial', 'bank', 'nbfc', 'insurance'))


def high_leverage_flag(debt_to_equity_value, broad_sector: str) -> bool:
    """Flag high leverage when D/E > 5, suppressing alerts for Financials-related sectors."""
    if debt_to_equity_value is None:
        return False
    try:
        ratio = float(debt_to_equity_value)
    except (TypeError, ValueError):
        return False
    if ratio <= 5:
        return False
    return not _is_financials_broad_sector(broad_sector)


def categorize_ratio_discrepancy(computed: float, source: float) -> str:
    """Categorize a ROE/ROCE anomaly into source, version, or formula issues."""
    if computed is None or source is None:
        return 'data source issue'
    try:
        computed_val = float(computed)
        source_val = float(source)
    except (TypeError, ValueError):
        return 'data source issue'

    if computed_val * source_val < 0:
        return 'formula discrepancy'
    if abs(source_val) > 1000 or abs(computed_val) > 1000:
        return 'data source issue'
    if abs(computed_val - source_val) <= 15:
        return 'version difference'
    return 'formula discrepancy'


def interest_coverage_ratio(operating_profit, other_income, interest) -> Optional[float]:
    """Compute ICR as (operating_profit + other_income) / interest."""
    op_f = _to_float(operating_profit) or 0.0
    other_income_f = _to_float(other_income) or 0.0
    interest_f = _to_float(interest)
    if interest_f is None or interest_f == 0:
        return None
    return (op_f + other_income_f) / interest_f


def icr_label(icr_value, interest=None) -> Optional[str]:
    """Return a debt-free label when ICR is None due to zero interest."""
    interest_f = _to_float(interest)
    if icr_value is None and interest_f == 0:
        return 'Debt Free'
    return None


def icr_warning_flag(icr_value) -> bool:
    """Flag companies with ICR below the risk threshold."""
    if icr_value is None:
        return False
    try:
        return float(icr_value) < 1.5
    except (TypeError, ValueError):
        return False


def net_debt(borrowings, investments) -> Optional[float]:
    """Compute Net Debt as borrowings - investments."""
    borrowings_f = _to_float(borrowings)
    investments_f = _to_float(investments)
    if borrowings_f is None or investments_f is None:
        return None
    return borrowings_f - investments_f


def asset_turnover(sales, total_assets) -> Optional[float]:
    """Compute Asset Turnover as sales / total_assets."""
    sales_f = _to_float(sales)
    assets_f = _to_float(total_assets)
    if assets_f is None or assets_f == 0 or sales_f is None:
        return None
    return sales_f / assets_f


def roce_benchmark(broad_sector: str, sector_relative_benchmark: Optional[float], absolute_threshold: Optional[float] = None) -> Optional[float]:
    """Return the appropriate ROCE benchmark.

    For companies in the Financials broad_sector, use a sector-relative benchmark.
    Otherwise use an absolute threshold where provided.
    """
    if broad_sector is None:
        return absolute_threshold
    normalized = str(broad_sector).strip().lower()
    if normalized == 'financials':
        return _to_float(sector_relative_benchmark)
    return _to_float(absolute_threshold)


def return_on_assets(net_profit, total_assets) -> Optional[float]:
    """Compute ROA as net_profit / total_assets * 100."""
    net_profit_f = _to_float(net_profit)
    total_assets_f = _to_float(total_assets)
    if total_assets_f is None or total_assets_f == 0 or net_profit_f is None:
        return None
    return (net_profit_f / total_assets_f) * 100
