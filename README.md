<<<<<<< HEAD
# Equity Dashboard

## Run the dashboard

From the repository root:

```bash
python -m streamlit run src/dashboard/app.py
```

## Navigation

- `Home`: key portfolio metrics and sector breakdown.
- `Profile`: company profile, financial summaries, and valuation charts.
- `Screener`: preset filters, live table, and CSV export.
- `Peers`: compare companies inside peer groups with radar and KPI tables.
- `Trends`: time-series company metric trends.
- `Sectors`: sector-level bubble charts and median KPI bars.
- `Capital Allocation`: treemap of capital allocation patterns.
- `Reports`: annual report links and availability checks.

## Valuation outputs

The analytics module exports valuation files to `output/`:

```bash
python -m src.analytics.valuation
```

This creates:

- `output/valuation_summary.xlsx`
- `output/valuation_flags.csv`

## Notes

- Data is sourced from `nifty100.db` and Excel files in the `data/` folder.
- The screener uses live filters from `screener_config.yaml`.
=======
# SPRINT-1
>>>>>>> 1179338c91d6997b0a948e7bc0ac0415e3bbd3fb
