"""Perform a full deterministic load using the mapping, replacing tables.
"""
import yaml
from src.etl.loader import get_engine, load_table_from_excel, populate_financial_ratios, generate_ratio_edge_case_log, export_capital_allocation_csv
from src.screener.engine import generate_screener_reports
import os


def run(mapping_path='data/mapping_example.yaml', db_path=None):
    mp = yaml.safe_load(open(mapping_path, 'r', encoding='utf-8'))
    eng = get_engine(db_path)
    results = []
    for m in mp:
        path = m['excel_path']
        table = m['table']
        try:
            rows, rej = load_table_from_excel(path, None, table, engine=eng, if_exists='replace')
            results.append({'table': table, 'rows_written': rows, 'rejections': rej})
        except Exception as e:
            results.append({'table': table, 'rows_written': 0, 'rejections': 1, 'error': str(e)})

    # Always populate computed financial ratios after source tables are loaded.
    populated_rows = populate_financial_ratios(engine=eng)
    replaced = False
    for r in results:
        if r['table'] == 'financial_ratios':
            r['rows_written'] = populated_rows
            r['rejections'] = 0
            replaced = True
            break
    if not replaced:
        results.append({'table': 'financial_ratios', 'rows_written': populated_rows, 'rejections': 0})

    edge_cases = generate_ratio_edge_case_log(engine=eng)
    results.append({'table': 'ratio_edge_cases', 'rows_written': edge_cases, 'rejections': 0})

    capalloc_path = export_capital_allocation_csv(engine=eng)
    results.append({'table': 'capital_allocation', 'rows_written': '-', 'rejections': 0})

    cashflow_intel = export_cashflow_intelligence_outputs(engine=eng)
    results.append({'table': 'cashflow_intelligence', 'rows_written': '-', 'rejections': 0})
    results.append({'table': 'distress_alerts', 'rows_written': '-', 'rejections': 0})

    screener_results = generate_screener_reports(engine=eng)
    results.append({'table': 'screener_output', 'rows_written': '-', 'rejections': 0})
    results.append({'table': 'peer_comparison', 'rows_written': '-', 'rejections': 0})

    # write audit
    import csv
    os.makedirs('output', exist_ok=True)
    with open('output/load_audit_full.csv', 'w', newline='', encoding='utf-8') as fh:
        writer = csv.DictWriter(fh, fieldnames=['table','rows_written','rejections'])
        writer.writeheader()
        for r in results:
            writer.writerow({k: r.get(k, '') for k in ['table','rows_written','rejections']})
    return results


if __name__ == '__main__':
    print(run())
