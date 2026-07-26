"""Small runner to initialize DB, load sample mapping and run validations."""
import os
from src.etl.loader import initialize_db, load_from_mapping, get_engine
from src.etl.validator import run_all_validations


def main(schema_path='db/schema.sql', mapping=None, db_path=None):
    db = db_path or os.getenv('NIFTY_DB', 'nifty100.db')
    initialize_db(schema_path, db_path=db)
    if mapping:
        load_from_mapping(mapping, engine=get_engine(db))
    run_all_validations(db_path=db)


if __name__ == '__main__':
    print('runner: initialize DB and run validations (no mapping provided)')