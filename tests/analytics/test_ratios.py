import logging

import pandas as pd
import pytest
from src.analytics import (
    cross_check_opm,
    net_profit_margin,
    operating_profit_margin,
    return_on_assets,
    return_on_capital_employed,
    return_on_equity,
    roce_benchmark,
    debt_to_equity,
    high_leverage_flag,
    interest_coverage_ratio,
    icr_label,
    icr_warning_flag,
    net_debt,
    asset_turnover,
    compute_cagr,
    compute_cagr_for_series,
    revenue_cagr,
    pat_cagr,
    eps_cagr,
    free_cash_flow,
    cfo_quality_score,
    capex_intensity,
    capex_intensity_label,
    fcf_conversion_rate,
    capital_allocation_pattern,
    generate_capital_allocation_csv,
)


def test_net_profit_margin_normal():
    assert net_profit_margin(20, 100) == 20.0


def test_net_profit_margin_sales_zero_returns_none():
    assert net_profit_margin(50, 0) is None
    assert net_profit_margin(50, None) is None


def test_operating_profit_margin_normal():
    assert operating_profit_margin(10, 200) == 5.0


def test_cross_check_opm_mismatch_logs_warning(caplog):
    caplog.set_level(logging.WARNING)
    result = cross_check_opm(10, 150, 0.0, threshold=1.0)
    assert result == pytest.approx(6.666666666666667)
    assert any('OPM cross-check mismatch' in rec.message for rec in caplog.records)


def test_return_on_equity_normal():
    assert return_on_equity(30, 100, 50) == 20.0


def test_return_on_equity_negative_equity_returns_none():
    assert return_on_equity(30, -50, 0) is None
    assert return_on_equity(30, 0, -10) is None


def test_return_on_capital_employed_normal():
    assert return_on_capital_employed(50, 100, 50, 50) == pytest.approx(25.0)


def test_return_on_assets_zero_total_assets_returns_none():
    assert return_on_assets(25, 0) is None
    assert return_on_assets(25, None) is None


def test_debt_to_equity_debt_free_returns_zero():
    assert debt_to_equity(0, 100, 50) == 0.0


def test_high_leverage_flag_non_financials():
    assert high_leverage_flag(6.0, 'Industrials') is True
    assert high_leverage_flag(6.0, 'Financials') is False


def test_high_leverage_flag_financials_suppressed_for_banks():
    assert high_leverage_flag(10.0, 'Banks') is False
    assert high_leverage_flag(8.0, 'NBFC') is False
    assert high_leverage_flag(7.0, 'Insurance') is False


def test_interest_coverage_ratio_interest_zero_returns_none():
    assert interest_coverage_ratio(50, 10, 0) is None


def test_icr_label_debt_free_when_interest_zero():
    assert icr_label(None, interest=0) == 'Debt Free'


def test_icr_warning_flag_below_threshold():
    assert icr_warning_flag(1.4) is True
    assert icr_warning_flag(1.6) is False


def test_net_debt_calculation():
    assert net_debt(200, 50) == 150


def test_asset_turnover_zero_total_assets_returns_none():
    assert asset_turnover(100, 0) is None
    assert asset_turnover(100, None) is None


def test_compute_cagr_normal():
    cagr, flag = compute_cagr(100, 121, 2)
    assert flag is None
    assert cagr == pytest.approx(10.0)


def test_compute_cagr_turnaround_flag():
    cagr, flag = compute_cagr(-100, 50, 3)
    assert cagr is None
    assert flag == 'TURNAROUND'


def test_compute_cagr_decline_to_loss_flag():
    cagr, flag = compute_cagr(100, -20, 3)
    assert cagr is None
    assert flag == 'DECLINE_TO_LOSS'


def test_compute_cagr_both_negative_flag():
    cagr, flag = compute_cagr(-100, -50, 3)
    assert cagr is None
    assert flag == 'BOTH_NEGATIVE'


def test_compute_cagr_zero_base_flag():
    cagr, flag = compute_cagr(0, 50, 3)
    assert cagr is None
    assert flag == 'ZERO_BASE'


def test_compute_cagr_insufficient_data_flag():
    cagr, flag = compute_cagr_for_series([100, 110], 3)
    assert cagr is None
    assert flag == 'INSUFFICIENT'


def test_revenue_pat_eps_cagr_series():
    values = [100, 110, 121, 133.1]
    cagr, flag = revenue_cagr(values, 3)
    assert flag is None
    assert cagr == pytest.approx(10.0)
    cagr, flag = pat_cagr(values, 3)
    assert flag is None
    assert cagr == pytest.approx(10.0)
    cagr, flag = eps_cagr(values, 3)
    assert flag is None
    assert cagr == pytest.approx(10.0)


def test_compute_cagr_for_series_insufficient_for_5_year_window():
    values = [100, 110, 121, 133.1]
    cagr, flag = revenue_cagr(values, 5)
    assert cagr is None
    assert flag == 'INSUFFICIENT'


def test_free_cash_flow_computation():
    assert free_cash_flow(100, -30) == 70
    assert free_cash_flow(-100, -50) == -150


def test_cfo_quality_score_high_quality():
    cfo = [120, 130, 125, 140, 150]
    pat = [100, 100, 100, 100, 100]
    score, label = cfo_quality_score(cfo, pat)
    assert score == pytest.approx(1.33)
    assert label == 'High Quality'


def test_cfo_quality_score_pat_zero_returns_none():
    cfo = [100, 100, 100, 100, 100]
    pat = [50, 0, 50, 50, 50]
    score, label = cfo_quality_score(cfo, pat)
    assert score is None
    assert label == 'PAT_ZERO'


def test_capex_intensity_labels():
    assert capex_intensity_label(capex_intensity(-2, 100)) == 'Asset Light'
    assert capex_intensity_label(capex_intensity(-5, 100)) == 'Moderate'
    assert capex_intensity_label(capex_intensity(-10, 100)) == 'Capital Intensive'


def test_fcf_conversion_rate_returns_none_when_op_zero():
    assert fcf_conversion_rate(100, 0) is None
    assert fcf_conversion_rate(100, None) is None


def test_capital_allocation_pattern_labels():
    assert capital_allocation_pattern(100, -50, -20) == 'Reinvestor'
    assert capital_allocation_pattern(200, -50, -20, cfo_pat_ratio=1.1) == 'Shareholder Returns'
    assert capital_allocation_pattern(100, 50, -20) == 'Liquidating Assets'
    assert capital_allocation_pattern(-100, 50, 30) == 'Distress Signal'
    assert capital_allocation_pattern(-100, -50, 20) == 'Growth Funded by Debt'
    assert capital_allocation_pattern(100, 50, 20) == 'Cash Accumulator'
    assert capital_allocation_pattern(-100, -50, -20) == 'Pre-Revenue'
    assert capital_allocation_pattern(100, -50, 20) == 'Mixed'


def test_generate_capital_allocation_csv(tmp_path):
    records = [
        {'company_id': 1, 'year': 2024, 'cfo': 100, 'cfi': -50, 'cff': -20, 'cfo_pat_ratio': None},
        {'company_id': 2, 'year': 2024, 'cfo': 200, 'cfi': -50, 'cff': -20, 'cfo_pat_ratio': 1.2},
    ]
    path = tmp_path / 'capital_allocation.csv'
    output = generate_capital_allocation_csv(records, output_path=str(path))
    assert output == str(path)
    with open(output, 'r', encoding='utf-8') as fh:
        lines = [line.strip() for line in fh.readlines()]
    assert lines[0] == 'company_id,year,cfo_sign,cfi_sign,cff_sign,pattern_label'
    assert lines[1] == '1,2024,+,-,-,Reinvestor'
    assert lines[2] == '2,2024,+,-,-,Shareholder Returns'


def test_export_cashflow_intelligence_outputs(tmp_path):
    from src.analytics.cashflow_kpis import export_cashflow_intelligence_outputs

    profit_df = pd.DataFrame([
        {'company_id': 1, 'year': 2022, 'operating_profit': 100.0},
        {'company_id': 1, 'year': 2023, 'operating_profit': 120.0},
    ])
    cashflow_df = pd.DataFrame([
        {'company_id': 1, 'year': 2022, 'net_cash_flow': 90.0},
        {'company_id': 1, 'year': 2023, 'net_cash_flow': -50.0},
    ])
    output_xlsx = tmp_path / 'cashflow_intelligence.xlsx'
    output_csv = tmp_path / 'distress_alerts.csv'
    paths = export_cashflow_intelligence_outputs(
        profit_df=profit_df,
        cashflow_df=cashflow_df,
        output_excel=str(output_xlsx),
        output_csv=str(output_csv),
    )

    assert paths['xlsx'] == str(output_xlsx)
    assert paths['csv'] == str(output_csv)

    df_out = pd.read_excel(paths['xlsx'])
    assert 'cfo_quality_score_5yr' in df_out.columns
    assert 'distress_alert' in df_out.columns
    assert bool(df_out.loc[df_out['year'] == 2023, 'distress_alert'].iloc[0]) is True

    distress_df = pd.read_csv(paths['csv'])
    assert len(distress_df) == 1
    assert distress_df.loc[0, 'year'] == 2023


def test_roce_benchmark_financials_uses_sector_relative():
    assert roce_benchmark('Financials', 12.5, absolute_threshold=8.0) == 12.5
    assert roce_benchmark('Industrials', 12.5, absolute_threshold=8.0) == 8.0
