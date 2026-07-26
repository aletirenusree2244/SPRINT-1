import pytest
from src.etl.normaliser import normalize_year, normalize_ticker


@pytest.mark.parametrize("inp,exp", [
    (2020, 2020),
    ("2020", 2020),
    ("FY20", 2020),
    ("20-21", 2020),
    ("1999", 1999),
    ("FY99", 1999),
    ("2005-06", 2005),
    ("05-06", 2005),
    ("2021-03-31", 2021),
    (" 2022 ", 2022),
    ("FY90", 1990),
    ("90-91", 1990),
    ("FY00", 2000),
    ("00-01", 2000),
    ("2010", 2010),
    ("2015", 2015),
    ("FY15", 2015),
    ("15/16", 2015),
    ("2019-20", 2019),
    ("21-22", 2021),
])
def test_normalize_year_various(inp, exp):
    assert normalize_year(inp) == exp


@pytest.mark.parametrize("inp", [None])
def test_normalize_year_invalid(inp):
    with pytest.raises(ValueError):
        normalize_year(inp)


@pytest.mark.parametrize("inp,exp", [
    ("reliance", "RELIANCE"),
    ("TCS.NS", "TCS"),
    ("tata-consultancy", "TATA-CONSULTANCY"),
    (" HDFC ", "HDFC"),
    ("abc.bo", "ABC"),
    ("xyz_eq", "XYZ"),
    ("INFY", "INFY"),
    ("infy.ns", "INFY"),
    ("bse-123", "BSE-123"),
    ("nse/xyz", "NSE/XYZ"),
    ("abc.def-NS", "ABC.DEF"),
    ("my ticker", "MYTICKER"),
    ("rIL", "RIL"),
    ("reliance industries", "RELIANCEINDUSTRIES"),
    ("a.b-c", "A.B-C"),
])
def test_normalize_ticker_various(inp, exp):
    assert normalize_ticker(inp) == exp


@pytest.mark.parametrize("inp", ["@@@!!!", "", 123.456])
def test_normalize_ticker_invalid(inp):
    with pytest.raises(ValueError):
        normalize_ticker(inp)
