import pandas as pd
import pytest
from src.etl.loader import get_engine, populate_financial_ratios


def test_build_financial_ratios_df_and_persistence(tmp_path):
    db_path = tmp_path / 'test.db'
    engine = get_engine(str(db_path))

    profit_df = pd.DataFrame([
        {'company_id': 1, 'year': 2019, 'sales': 90.0, 'operating_profit': 18.0, 'eps': 1.8, 'dividend': 3.6},
        {'company_id': 1, 'year': 2020, 'sales': 100.0, 'operating_profit': 20.0, 'eps': 2.0, 'dividend': 4.0},
        {'company_id': 1, 'year': 2021, 'sales': 110.0, 'operating_profit': 22.0, 'eps': 2.2, 'dividend': 4.4},
        {'company_id': 1, 'year': 2022, 'sales': 121.0, 'operating_profit': 24.2, 'eps': 2.42, 'dividend': 4.84},
        {'company_id': 1, 'year': 2023, 'sales': 133.1, 'operating_profit': 26.62, 'eps': 2.662, 'dividend': 5.324},
        {'company_id': 1, 'year': 2024, 'sales': 146.41, 'operating_profit': 29.282, 'eps': 2.9282, 'dividend': 5.8564},
    ])
    balancesheet_df = pd.DataFrame([
        {'company_id': 1, 'year': 2020, 'assets': 200.0, 'liabilities': 80.0, 'equity': 120.0},
        {'company_id': 1, 'year': 2021, 'assets': 220.0, 'liabilities': 88.0, 'equity': 132.0},
        {'company_id': 1, 'year': 2022, 'assets': 242.0, 'liabilities': 96.8, 'equity': 145.2},
        {'company_id': 1, 'year': 2023, 'assets': 266.2, 'liabilities': 106.48, 'equity': 159.72},
        {'company_id': 1, 'year': 2024, 'assets': 292.82, 'liabilities': 117.128, 'equity': 175.692},
    ])
    cashflow_df = pd.DataFrame([
        {'company_id': 1, 'year': 2020, 'net_cash': 15.0},
        {'company_id': 1, 'year': 2021, 'net_cash': 16.0},
        {'company_id': 1, 'year': 2022, 'net_cash': 17.0},
        {'company_id': 1, 'year': 2023, 'net_cash': 18.0},
        {'company_id': 1, 'year': 2024, 'net_cash': 19.0},
    ])
    stock_prices_df = pd.DataFrame([
        {'company_id': 1, 'date': '2020-06-30', 'close': 100.0},
        {'company_id': 1, 'date': '2021-06-30', 'close': 110.0},
        {'company_id': 1, 'date': '2022-06-30', 'close': 121.0},
        {'company_id': 1, 'date': '2023-06-30', 'close': 133.1},
        {'company_id': 1, 'date': '2024-06-30', 'close': 146.41},
    ])

    profit_df.to_sql('profitandloss', engine, if_exists='replace', index=False)
    balancesheet_df.to_sql('balancesheet', engine, if_exists='replace', index=False)
    cashflow_df.to_sql('cashflow', engine, if_exists='replace', index=False)
    stock_prices_df.to_sql('stock_prices', engine, if_exists='replace', index=False)

    rows_written = populate_financial_ratios(engine=engine)
    assert rows_written == 6

    stored = pd.read_sql_query('SELECT * FROM financial_ratios ORDER BY year', engine)
    assert len(stored) == 6
    assert stored.loc[0, 'company_id'] == 1
    assert stored.loc[0, 'year'] == 2019
    assert stored.loc[1, 'year'] == 2020
    assert stored.loc[1, 'pe'] == 50.0
    assert stored.loc[1, 'roe'] == pytest.approx(16.666666666666668 / 100)
    assert stored['revenue_cagr_5yr'][:-1].isnull().all()
    assert stored['eps_cagr_5yr'][:-1].isnull().all()
    assert stored.loc[5, 'revenue_cagr_5yr'] == pytest.approx(10.221329758096175)
