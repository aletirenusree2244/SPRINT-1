from src.etl.loader import get_engine
import pandas as pd
eng = get_engine('data/nifty100.db')
try:
    df = pd.read_sql_query('SELECT * FROM peer_groups LIMIT 5', eng)
    print('COLUMNS:', list(df.columns))
    print(df.head().to_dict())
except Exception as e:
    print('ERROR:', e)
