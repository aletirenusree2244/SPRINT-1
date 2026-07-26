import pytest
from src.analytics import (
    net_profit_margin,
    operating_profit_margin,
    return_on_equity,
    return_on_capital_employed,
    debt_to_equity,
    interest_coverage_ratio,
    asset_turnover,
    compute_cagr,
    revenue_cagr,
    pat_cagr,
    eps_cagr,
    free_cash_flow,
    cfo_quality_score,
    capex_intensity,
    capex_intensity_label,
    fcf_conversion_rate,
    capital_allocation_pattern,
)


def test_net_profit_margin():
    assert net_profit_margin(20, 100) == 20.0


def test_operating_profit_margin():
    assert operating_profit_margin(20, 100) == 20.0


def test_return_on_equity():
    assert return_on_equity(20, 100, 0) == 20.0


def test_return_on_capital_employed():
    assert return_on_capital_employed(20, 100, 0, 0) == 20.0


def test_debt_to_equity():
    assert debt_to_equity(50, 100, 0) == 0.5


def test_interest_coverage_ratio():
    assert interest_coverage_ratio(20, 0, 5) == 4.0


def test_asset_turnover():
    assert asset_turnover(100, 50) == 2.0


def test_compute_cagr():
    cagr, flag = compute_cagr(100, 121, 2)
    assert cagr == pytest.approx(10.0)
    assert flag is None


def test_revenue_cagr():
    cagr, flag = revenue_cagr([100, 110, 121], 2)
    assert cagr == pytest.approx(10.0)
    assert flag is None


def test_pat_cagr():
    cagr, flag = pat_cagr([100, 110, 121], 2)
    assert cagr == pytest.approx(10.0)
    assert flag is None


def test_eps_cagr():
    cagr, flag = eps_cagr([100, 110, 121], 2)
    assert cagr == pytest.approx(10.0)
    assert flag is None


def test_free_cash_flow():
    assert free_cash_flow(100, -30) == 70


def test_cfo_quality_score_high_quality():
    score, label = cfo_quality_score([100, 110, 120, 130, 140], [80, 90, 100, 110, 120])
    assert score == pytest.approx(1.2041414141414142, rel=1e-6)
    assert label == 'High Quality'


def test_capex_intensity():
    assert capex_intensity(-10, 100) == 10.0


def test_capex_intensity_label_asset_light():
    assert capex_intensity_label(2.0) == 'Asset Light'


def test_capex_intensity_label_moderate():
    assert capex_intensity_label(5.0) == 'Moderate'


def test_capex_intensity_label_capital_intensive():
    assert capex_intensity_label(10.0) == 'Capital Intensive'


def test_fcf_conversion_rate():
    assert fcf_conversion_rate(50, 100) == 50.0


def test_capital_allocation_pattern_reinvestor():
    assert capital_allocation_pattern(100, -50, -20) == 'Reinvestor'


def test_capital_allocation_pattern_shareholder_returns():
    assert capital_allocation_pattern(100, -50, -20, cfo_pat_ratio=1.1) == 'Shareholder Returns'


def test_capital_allocation_pattern_mixed():
    assert capital_allocation_pattern(100, -50, 20) == 'Mixed'
