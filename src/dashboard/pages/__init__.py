import importlib.util
from pathlib import Path
from typing import Callable

BASE_DIR = Path(__file__).resolve().parent


def _load_render(file_name: str) -> Callable:
    path = BASE_DIR / file_name
    spec = importlib.util.spec_from_file_location(f"src.dashboard.pages.{file_name}", path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return getattr(module, "render")

home = _load_render("01_home.py")
profile = _load_render("02_profile.py")
screener = _load_render("03_screener.py")
peers = _load_render("04_peers.py")
trends = _load_render("05_trends.py")
sectors = _load_render("06_sectors.py")
capital = _load_render("07_capital.py")
cashflow_intelligence = _load_render("09_cashflow_intelligence.py")
reports = _load_render("08_reports.py")

__all__ = [
    "home",
    "profile",
    "screener",
    "peers",
    "trends",
    "sectors",
    "capital",
    "cashflow_intelligence",
    "reports",
]
