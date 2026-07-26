from sqlalchemy import create_engine
import pandas as pd
eng = create_engine('sqlite:///data/nifty100.db')
try:
    df = pd.read_sql_query('SELECT * FROM peer_groups LIMIT 5', eng)
    print('COLUMNS:', list(df.columns))
    print(df.head())
except Exception as e:
    print('ERROR:', e)
