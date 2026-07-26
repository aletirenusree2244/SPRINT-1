import os
import sqlite3
import csv
from src.etl.loader import initialize_db
from src.etl.validator import run_all_validations


def test_validator_detects_issues(tmp_path):
    # Create temp DB
    db_path = tmp_path / "test.db"
    schema_path = os.path.join(os.getcwd(), "db", "schema.sql")
    initialize_db(schema_path, db_path=str(db_path))

    # Insert duplicate companies and bad profitandloss
    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()
    # Insert companies with duplicate company_id
    cur.execute("INSERT INTO companies(company_id, name) VALUES (?,?)", (1, 'A'))
    cur.execute("INSERT INTO companies(company_id, name) VALUES (?,?)", (1, 'A-dup'))
    # Insert profitandloss with non-positive sales and op mismatch
    cur.execute("INSERT INTO profitandloss(company_id, year, sales, opex, operating_profit) VALUES (?,?,?,?,?)", (1, 2020, 0, 10, -5))
    conn.commit()
    conn.close()

    out_dir = tmp_path / "out"
    out_dir.mkdir()
    out_csv = str(out_dir / "validation_failures.csv")

    results = run_all_validations(db_path=str(db_path), output_path=out_csv)
    # results should contain at least one CRITICAL for duplicate company and for non-positive sales
    assert any(r.rule == 'DQ-01' for r in results)
    assert any(r.rule == 'DQ-06' for r in results)
    # output file exists and has header
    assert os.path.exists(out_csv)
    with open(out_csv, newline='', encoding='utf-8') as fh:
        reader = csv.reader(fh)
        rows = list(reader)
        assert len(rows) >= 2
