import os
import yaml
import click
from src.etl.loader import initialize_db, load_from_mapping, get_engine
from src.etl.validator import run_all_validations


@click.command()
@click.option('--schema', default='db/schema.sql', help='Path to schema.sql')
@click.option('--mapping', default='data/mapping_example.yaml', help='YAML mapping file')
@click.option('--db', default=None, help='SQLite DB path')
def cli(schema, mapping, db):
    db_path = db or os.getenv('NIFTY_DB', 'nifty100.db')
    click.echo(f'Initializing DB: {db_path} using schema {schema}')
    initialize_db(schema, db_path=db_path)

    if os.path.exists(mapping):
        with open(mapping, 'r', encoding='utf-8') as fh:
            mp = yaml.safe_load(fh)
        click.echo(f'Loading {len(mp)} mappings')
        load_from_mapping(mp, engine=get_engine(db_path))
    else:
        click.echo(f'Mapping file {mapping} not found — skipping loads')

    click.echo('Running validations...')
    run_all_validations(db_path=db_path)
    click.echo('Done. Results in output/load_audit.csv and output/validation_failures.csv')


if __name__ == '__main__':
    cli()
