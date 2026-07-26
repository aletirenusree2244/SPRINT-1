-- 10 exploratory queries for nifty100.db

-- 1. Count companies
SELECT COUNT(*) FROM companies;

-- 2. Years coverage per company
SELECT company_id, MIN(year) AS min_year, MAX(year) AS max_year, COUNT(DISTINCT year) AS years
FROM profitandloss
GROUP BY company_id;

-- 3. Companies with <5 years of data
SELECT c.company_id, c.name
FROM companies c
JOIN (
  SELECT company_id, COUNT(DISTINCT year) AS years FROM profitandloss GROUP BY company_id
) p ON c.company_id = p.company_id
WHERE p.years < 5;

-- 4. Total sales by year
SELECT year, SUM(sales) FROM profitandloss GROUP BY year ORDER BY year;

-- 5. FK check (SQLite)
PRAGMA foreign_key_check;

-- 6. Sample P&L for a company
SELECT * FROM profitandloss WHERE company_id = 1 ORDER BY year;

-- 7. Price history count
SELECT COUNT(*) FROM stock_prices;

-- 8. Companies missing URL
SELECT company_id, name FROM companies WHERE url IS NULL OR url = '';

-- 9. Compute simple ROE from balancesheet + profit
SELECT p.company_id, p.year, p.operating_profit / NULLIF(b.equity,0) AS approx_roe
FROM profitandloss p JOIN balancesheet b ON p.company_id=b.company_id AND p.year=b.year;

-- 10. Top 10 companies by latest market price (requires price table populated)
SELECT company_id, close FROM stock_prices WHERE date = (SELECT MAX(date) FROM stock_prices) ORDER BY close DESC LIMIT 10;
