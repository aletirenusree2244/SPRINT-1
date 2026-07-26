"""CAGR engine for Sprint 2 analytics.

Implements compound annual growth rate calculations and CAGR flagging for edge cases.
"""

from typing import List, Optional, Sequence, Tuple


def _to_float(value) -> Optional[float]:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def compute_cagr(start_value, end_value, n_years: int) -> Tuple[Optional[float], Optional[str]]:
    """Compute CAGR and return an optional flag for edge cases."""
    start = _to_float(start_value)
    end = _to_float(end_value)
    if n_years is None or n_years <= 0:
        return None, 'INSUFFICIENT'
    if start is None or end is None:
        return None, 'INSUFFICIENT'
    if start == 0:
        return None, 'ZERO_BASE'
    if start > 0 and end < 0:
        return None, 'DECLINE_TO_LOSS'
    if start < 0 and end > 0:
        return None, 'TURNAROUND'
    if start < 0 and end < 0:
        return None, 'BOTH_NEGATIVE'
    if start < 0 and end == 0:
        return None, 'TURNAROUND'

    try:
        cagr_value = ((end / start) ** (1.0 / n_years) - 1.0) * 100.0
    except Exception:
        return None, 'INSUFFICIENT'

    return cagr_value, None


def compute_cagr_for_series(values: Sequence, n_years: int) -> Tuple[Optional[float], Optional[str]]:
    """Compute CAGR from the last n_years window in a series of values ordered oldest to newest."""
    if values is None:
        return None, 'INSUFFICIENT'
    if len(values) < n_years + 1:
        return None, 'INSUFFICIENT'
    start_value = values[-(n_years + 1)]
    end_value = values[-1]
    return compute_cagr(start_value, end_value, n_years)


def revenue_cagr(values: Sequence, n_years: int) -> Tuple[Optional[float], Optional[str]]:
    return compute_cagr_for_series(values, n_years)


def pat_cagr(values: Sequence, n_years: int) -> Tuple[Optional[float], Optional[str]]:
    return compute_cagr_for_series(values, n_years)


def eps_cagr(values: Sequence, n_years: int) -> Tuple[Optional[float], Optional[str]]:
    return compute_cagr_for_series(values, n_years)
