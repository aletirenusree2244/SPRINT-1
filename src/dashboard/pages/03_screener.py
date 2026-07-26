import streamlit as st
import pandas as pd

from src.dashboard.utils.db import get_companies
from src.screener.engine import (
    apply_threshold_filters,
    build_screener_dataframe,
    load_screener_config,
    get_selected_thresholds,
)

PRESET_COLUMNS = [
    ["quality", "value", "growth"],
    ["income", "balanced", "conservative"],
]


def _ensure_state():
    if "screener_preset" not in st.session_state:
        st.session_state["screener_preset"] = None


def _normalize_filter_defaults(config):
    presets = config.get("presets", {})
    selected = config.get("selected_preset", "balanced")
    return presets.get(selected, {}).get("filters", {})


def render() -> None:
    st.title("Screener")
    config = load_screener_config("screener_config.yaml")
    preset_filters = config.get("presets", {})
    _ensure_state()
    selected_preset = st.session_state["screener_preset"] or config.get("selected_preset", "balanced")

    st.sidebar.subheader("Screener Presets")
    for row in PRESET_COLUMNS:
        cols = st.sidebar.columns(len(row))
        for index, key in enumerate(row):
            preset = preset_filters.get(key, {})
            label = preset.get("label", key.title())
            if cols[index].button(label):
                st.session_state["screener_preset"] = key
                selected_preset = key

    st.sidebar.markdown("---")
    thresholds = get_selected_thresholds(config)
    if st.session_state["screener_preset"]:
        thresholds = preset_filters.get(st.session_state["screener_preset"], {}).get("filters", thresholds)

    st.sidebar.subheader("Filters")
    roe_min = st.sidebar.slider("ROE min", 0, 50, int(thresholds.get("roe_min", 8)))
    de_max = st.sidebar.slider("D/E max", 0.0, 10.0, float(thresholds.get("de_max", 4.0)), step=0.1)
    fcf_min = st.sidebar.number_input("FCF min", value=float(thresholds.get("fcf_min", 0)))
    revenue_cagr_min = st.sidebar.slider("Revenue CAGR min", -20, 40, int(thresholds.get("revenue_cagr_5yr_min", 5)))
    pat_cagr_min = st.sidebar.slider("PAT CAGR min", -20, 40, int(thresholds.get("pat_cagr_5yr_min", 5)))
    opm_min = st.sidebar.slider("OPM min", 0, 50, int(thresholds.get("opm_min", 7)))
    pe_max = st.sidebar.slider("P/E max", 0, 100, int(thresholds.get("pe_max", 25)))
    pb_max = st.sidebar.slider("P/B max", 0.0, 20.0, float(thresholds.get("pb_max", 7.0)), step=0.1)
    dividend_yield_min = st.sidebar.slider("Dividend Yield min", 0.0, 10.0, float(thresholds.get("dividend_yield_min", 1.0)), step=0.1)
    icr_min = st.sidebar.slider("ICR min", 0.0, 50.0, float(thresholds.get("icr_min", 1.5)), step=0.1)

    active_thresholds = {
        "roe_min": roe_min,
        "de_max": de_max,
        "fcf_min": fcf_min,
        "revenue_cagr_5yr_min": revenue_cagr_min,
        "pat_cagr_5yr_min": pat_cagr_min,
        "opm_min": opm_min,
        "pe_max": pe_max,
        "pb_max": pb_max,
        "dividend_yield_min": dividend_yield_min,
        "icr_min": icr_min,
    }

    st.write(f"### Active preset: {selected_preset.title() if selected_preset else 'Custom'}")
    st.write("Use the filters and preset buttons to update screen results live.")
    df = build_screener_dataframe()
    if df.empty:
        st.warning("Screener data is not available.")
        return

    latest = df.sort_values(["company_id", "year"]).groupby("company_id", sort=False).last().reset_index()
    filtered = apply_threshold_filters(latest, active_thresholds)
    visible_columns = [
        "company_id",
        "company_name",
        "sector",
        "composite_score",
        "return_on_equity_pct",
        "debt_to_equity",
        "free_cash_flow",
        "revenue_cagr_5yr",
        "pat_cagr_5yr",
        "operating_profit_margin_pct",
        "pe",
        "price_to_book",
        "dividend_yield_pct",
        "interest_coverage",
    ]
    visible = [col for col in visible_columns if col in filtered.columns]

    st.markdown(f"**{len(filtered)} companies match your filters**")
    if filtered.empty:
        st.info("No companies match the current filter combination.")
        return

    filtered_view = filtered[visible].copy()
    filtered_view = filtered_view.rename(columns={
        "company_id": "Company ID",
        "company_name": "Company",
        "sector": "Sector",
        "composite_score": "Composite Score",
        "return_on_equity_pct": "ROE",
        "debt_to_equity": "D/E",
        "free_cash_flow": "FCF",
        "revenue_cagr_5yr": "Revenue CAGR 5yr",
        "pat_cagr_5yr": "PAT CAGR 5yr",
        "operating_profit_margin_pct": "OPM",
        "pe": "P/E",
        "price_to_book": "P/B",
        "dividend_yield_pct": "Dividend Yield",
        "interest_coverage": "ICR",
    })

    csv = filtered_view.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Download CSV",
        data=csv,
        file_name="screener_results.csv",
        mime="text/csv",
    )
    st.dataframe(filtered_view, use_container_width=True)
