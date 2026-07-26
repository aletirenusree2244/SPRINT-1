# Project Deliverables Tracker

All 23 deliverables must be completed for project sign-off on Day 45.

| ID | Sprint | Deliverable | Location | Status |
|---|---:|---|---|---|
| D-01 | Sprint 1 | nifty100.db | data/nifty100.db | Done |
| D-02 | Sprint 1 | load_audit.csv | output/load_audit.csv | Done |
| D-03 | Sprint 1 | validation_failures.csv | output/validation_failures.csv | Done |
| D-04 | Sprint 1 | exploratory_queries.sql | notebooks/exploratory_queries.sql | Done |
| D-05 | Sprint 2 | financial_ratios table | data/nifty100.db → financial_ratios | Done |
| D-06 | Sprint 2 | capital_allocation.csv | output/capital_allocation.csv | Done |
| D-07 | Sprint 3 | screener_output.xlsx | output/screener_output.xlsx | Done |
| D-08 | Sprint 3 | screener_config.yaml | config/screener_config.yaml | Done |
| D-09 | Sprint 3 | peer_comparison.xlsx | output/peer_comparison.xlsx | Done |
| D-10 | Sprint 3 | 92 Radar Charts | reports/radar_charts/ | Done |
| D-11 | Sprint 4 | Streamlit Dashboard (8 Screens) | src/dashboard/app.py | Done |
| D-12 | Sprint 4 | valuation_summary.xlsx | output/valuation_summary.xlsx | Done |
| D-13 | Sprint 5 | cashflow_intelligence.xlsx | output/cashflow_intelligence.xlsx | Done |
| D-14 | Sprint 5 | pros_cons_generated.csv | output/pros_cons_generated.csv | Done |
| D-15 | Sprint 5 | analysis_parsed.csv | output/analysis_parsed.csv | Done |
| D-16 | Sprint 5 | 92 Company Tearsheets | reports/tearsheets/ | Done |
| D-17 | Sprint 5 | 11 Sector Reports | reports/sector/ | Done |
| D-18 | Sprint 5 | Portfolio Summary PDF | reports/portfolio/ | Done |
| D-19 | Sprint 6 | cluster_labels.csv | output/cluster_labels.csv | Done |
| D-20 | Sprint 6 | FastAPI Server (16 Endpoints) | src/api/main.py | Done |
| D-21 | Sprint 6 | pytest_report.html | reports/pytest_report.html | Done |
| D-22 | Sprint 6 | analyst_guide.pdf | docs/analyst_guide.pdf | Done |
| D-23 | Sprint 6 | acceptance_checklist.pdf | docs/acceptance_checklist.pdf | Done |

## Quick Reference — Key Commands

- `make load`  Load all Excel files into **nifty100.db** (Day 05).
- `make ratios`  Generate and populate the **financial_ratios** table.
- `make test`  Run all pytest tests and generate **reports/pytest_report.html**.
- `make report`  Generate all company tearsheets, sector reports, and portfolio report.
- `make dashboard`  Launch Streamlit Dashboard on **localhost:8501**.
- `make api`  Launch FastAPI server on **localhost:8000**.
- `make clean`  Remove cache (.pyc) and test artifacts. Database remains untouched.

## Important Rules

- Use `pd.read_excel(path, header=1)` for all core Excel files.
- Always normalize `company_id` (trim spaces and convert to uppercase) before joins.
- All monetary values are stored in **INR Crore**.
- Skip **Financials** sector while applying the D/E screener filter.
- If CAGR has a negative base year, return TURNAROUND instead of calculating CAGR.
- If Interest Expense = 0, display Debt Free instead of dividing by zero.
- Clearly label simulated datasets (stock_prices, market_cap) as **SIMULATED** in dashboards and reports.
- Run `make test` before every Git commit. **Zero test failures are mandatory.**
