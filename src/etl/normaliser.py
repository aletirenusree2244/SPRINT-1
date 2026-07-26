"""Normalization helpers for Sprint 1 ETL.

Functions:
- normalize_year(value) -> int
- normalize_ticker(value) -> str
"""
from datetime import datetime
import re

def normalize_year(value):
    """Normalize various year formats to an integer year.

    Accepts integers, strings like 'FY20', '2020', '20-21', '2020-21'.
    Returns four-digit int year (calendar year at period end).
    Raises ValueError for unrecognized formats.
    """
    if value is None:
        raise ValueError("year is None")

    # already integer
    if isinstance(value, int):
        return value

    s = str(value).strip()
    # full year like 2020 or 1999
    m2 = re.match(r"^(\d{4})$", s)
    if m2:
        return int(m2.group(1))

    # patterns like 2005-06 or 2019-2020 -> take first 4-digit year
    m4 = re.match(r"^(\d{4})[-/](\d{2,4})$", s)
    if m4:
        return int(m4.group(1))

    # common FY formats: FY20 or 20-21 or 05/06 -> map to 2005
    m = re.match(r"^(?:FY)?(\d{2})(?:[-/](\d{2}|\d{4}))?$", s, re.IGNORECASE)
    if m:
        yy = int(m.group(1))
        if yy >= 90:
            return 1900 + yy
        return 2000 + yy

    # ISO date -> take year
    try:
        dt = datetime.fromisoformat(s)
        return dt.year
    except Exception:
        pass

    raise ValueError(f"cannot normalize year: {value}")


def normalize_ticker(value):
    """Normalize stock ticker strings.

    - Strip whitespace
    - Upper-case
    - Remove exchange suffixes like .BO, .NS, -EQ
    - Validate basic pattern
    """
    if value is None or not isinstance(value, str):
        raise ValueError("ticker is None or not a string")
    s = value.strip().upper()
    # remove common suffixes
    s = re.sub(r"[.\-_/](NS|BO|EQ)$", "", s)
    # remove underscores but preserve slashes
    s = s.replace("_", "")
    s = re.sub(r"\s+", "", s)
    if not re.match(r"^[A-Z0-9./\-]+$", s):
        raise ValueError(f"invalid ticker: {value}")
    return s
