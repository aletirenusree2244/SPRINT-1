import sqlite3
s=open('db/schema.sql','r',encoding='utf-8').read()
# split by 'CREATE' boundaries to locate problematic statement
parts=[]
current=''
for line in s.splitlines():
    current += line + '\n'
    if line.strip().endswith(');'):
        parts.append(current)
        current=''
if current.strip():
    parts.append(current)

conn=sqlite3.connect(':memory:')
for i,p in enumerate(parts,1):
    try:
        conn.executescript(p)
    except Exception as e:
        print('FAILED PART',i)
        print(p)
        print(e)
        break
else:
    print('all parts ok')
