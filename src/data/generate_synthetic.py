"""Generate synthetic CSV data_sources for Sprint 1 demo."""
import csv
import os
import random
from datetime import date, timedelta

OUT = 'data_sources'
os.makedirs(OUT, exist_ok=True)

# companies=92
companies = []
for i in range(1, 93):
    companies.append({'company_id': i, 'name': f'Company {i}', 'ticker': f'TICK{i}', 'sector_id': (i % 10) + 1, 'url': f'https://example.com/company/{i}'})
with open(os.path.join(OUT, 'companies.csv'), 'w', newline='', encoding='utf-8') as fh:
    writer = csv.DictWriter(fh, fieldnames=['company_id','name','ticker','sector_id','url'])
    writer.writeheader()
    writer.writerows(companies)

# sectors (10)
sectors = [{'sector_id': i, 'name': f'Sector {i}'} for i in range(1,11)]
with open(os.path.join(OUT, 'sectors.csv'), 'w', newline='', encoding='utf-8') as fh:
    writer = csv.DictWriter(fh, fieldnames=['sector_id','name'])
    writer.writeheader()
    writer.writerows(sectors)

# profitandloss ~1276 rows (~14 years avg per company)
pl_rows = []
for c in companies:
    years = list(range(2008, 2023))
    for y in years[:14]:
        sales = round(random.uniform(50, 1000),2)
        opex = round(sales * random.uniform(0.2, 0.7),2)
        op = round(sales - opex,2)
        eps = round(op / random.uniform(10,50),2)
        dividend = round(max(0, op * random.uniform(0,0.3)),2)
        pl_rows.append({'company_id': c['company_id'], 'year': y, 'sales': sales, 'opex': opex, 'operating_profit': op, 'eps': eps, 'dividend': dividend})
# trim or expand to ~1276
while len(pl_rows) > 1276:
    pl_rows.pop()
while len(pl_rows) < 1276:
    pl_rows.append(random.choice(pl_rows))
with open(os.path.join(OUT, 'profitandloss.csv'), 'w', newline='', encoding='utf-8') as fh:
    writer = csv.DictWriter(fh, fieldnames=['company_id','year','sales','opex','operating_profit','eps','dividend'])
    writer.writeheader()
    writer.writerows(pl_rows)

# balancesheet ~1312
bs_rows = []
for c in companies:
    years = list(range(2008, 2024))
    for y in years[:14]:
        equity = round(random.uniform(20, 500),2)
        liabilities = round(random.uniform(10, 400),2)
        base = equity + liabilities
        # ensure small relative noise so balance differences are within a few percent
        assets = round(base * (1 + random.uniform(-0.01, 0.01)),2)
        bs_rows.append({'company_id': c['company_id'], 'year': y, 'assets': assets, 'liabilities': liabilities, 'equity': equity})
while len(bs_rows) > 1312:
    bs_rows.pop()
while len(bs_rows) < 1312:
    bs_rows.append(random.choice(bs_rows))
with open(os.path.join(OUT, 'balancesheet.csv'), 'w', newline='', encoding='utf-8') as fh:
    writer = csv.DictWriter(fh, fieldnames=['company_id','year','assets','liabilities','equity'])
    writer.writeheader()
    writer.writerows(bs_rows)

# cashflow ~1187
cf_rows = []
for c in companies:
    years = list(range(2009, 2024))
    for y in years[:13]:
        net_cash = round(random.uniform(-50, 200),2)
        cf_rows.append({'company_id': c['company_id'], 'year': y, 'net_cash': net_cash})
while len(cf_rows) > 1187:
    cf_rows.pop()
while len(cf_rows) < 1187:
    cf_rows.append(random.choice(cf_rows))
with open(os.path.join(OUT, 'cashflow.csv'), 'w', newline='', encoding='utf-8') as fh:
    writer = csv.DictWriter(fh, fieldnames=['company_id','year','net_cash'])
    writer.writeheader()
    writer.writerows(cf_rows)

# stock_prices ~5520 rows across dates
prices = []
start = date(2020,1,1)
for i in range(5520):
    cid = random.randint(1,92)
    d = start + timedelta(days=i//92)
    close = round(random.uniform(10,2000),2)
    prices.append({'company_id': cid, 'date': d.isoformat(), 'close': close})
with open(os.path.join(OUT, 'stock_prices.csv'), 'w', newline='', encoding='utf-8') as fh:
    writer = csv.DictWriter(fh, fieldnames=['company_id','date','close'])
    writer.writeheader()
    writer.writerows(prices)

# analysis (small)
with open(os.path.join(OUT, 'analysis.csv'), 'w', newline='', encoding='utf-8') as fh:
    writer = csv.DictWriter(fh, fieldnames=['company_id','year','note'])
    writer.writeheader()
    for i in range(1,21):
        writer.writerow({'company_id': random.randint(1,92), 'year': 2020+i%3, 'note': f'Note {i}'})

# documents
with open(os.path.join(OUT, 'documents.csv'), 'w', newline='', encoding='utf-8') as fh:
    writer = csv.DictWriter(fh, fieldnames=['company_id','doc_type','path'])
    writer.writeheader()
    for i in range(1,93):
        writer.writerow({'company_id': i, 'doc_type': 'annual_report', 'path': f'/docs/{i}.pdf'})

# prosandcons
with open(os.path.join(OUT, 'prosandcons.csv'), 'w', newline='', encoding='utf-8') as fh:
    writer = csv.DictWriter(fh, fieldnames=['company_id','text'])
    writer.writeheader()
    for i in range(1,93):
        writer.writerow({'company_id': i, 'text': f'Pros and cons for company {i}'})

# financial_ratios
with open(os.path.join(OUT, 'financial_ratios.csv'), 'w', newline='', encoding='utf-8') as fh:
    writer = csv.DictWriter(fh, fieldnames=['company_id','year','pe','roe'])
    writer.writeheader()
    for r in pl_rows[:200]:
        writer.writerow({'company_id': r['company_id'], 'year': r['year'], 'pe': round(random.uniform(5,50),2), 'roe': round(random.uniform(0,0.3),2)})

# peer_groups
with open(os.path.join(OUT, 'peer_groups.csv'), 'w', newline='', encoding='utf-8') as fh:
    writer = csv.DictWriter(fh, fieldnames=['name','company_id'])
    writer.writeheader()
    for i in range(1,11):
        for j in range(1,10):
            writer.writerow({'name': f'Group {i}', 'company_id': ((i-1)*9)+j})

print('synthetic files written to', OUT)
