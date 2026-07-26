import sys
import pytest

if __name__ == '__main__':
    args = ['-q', '--disable-warnings', '--maxfail=1', '--html=reports/pytest_report.html']
    rc = pytest.main(args)
    sys.exit(rc)
