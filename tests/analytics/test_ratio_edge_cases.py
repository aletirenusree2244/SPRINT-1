import pytest
from src.analytics.ratio_edge_cases import collect_ratio_edge_cases, write_ratio_edge_cases_log


def test_collect_ratio_edge_cases_with_version_difference(tmp_path):
    financial_ratios = [
        {'company_id': 1, 'year': 2024, 'return_on_capital_employed_pct': 20.0, 'return_on_equity_pct': 15.0},
    ]
    companies = [
        {'company_id': 1, 'name': 'Bank A', 'ticker': 'BANKA', 'sector_id': 1, 'roce_percentage': 14.0, 'roe_percentage': 14.5},
    ]
    sectors = [
        {'sector_id': 1, 'name': 'Financials'}]

    records = collect_ratio_edge_cases(financial_ratios, companies, sectors, threshold_pct=5.0)
    assert len(records) == 1
    assert records[0]['ratio'] == 'ROCE'
    assert records[0]['category'] == 'version difference'


def test_write_ratio_edge_cases_log(tmp_path):
    records = [
        {
            'company_id': 1,
            'company_name': 'Bank A',
            'ticker': 'BANKA',
            'year': 2024,
            'broad_sector': 'Financials',
            'ratio': 'ROE',
            'computed': 20.0,
            'source': 10.0,
            'difference': 10.0,
            'category': 'formula discrepancy',
        }
    ]
    path = tmp_path / 'ratio_edge_cases.log'
    output = write_ratio_edge_cases_log(records, output_path=str(path))
    assert output == str(path)
    text = path.read_text(encoding='utf-8')
    assert 'company_id=1' in text
    assert 'ratio=ROE' in text
    assert 'formula discrepancy' in text
    assert 'total_anomalies=1' in text
