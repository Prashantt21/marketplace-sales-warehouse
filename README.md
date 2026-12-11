# Multi-marketplace sales warehouse

A Python ETL pipeline that takes messy daily sales exports from 9 marketplaces and loads them into one clean sales warehouse, ready for Power BI.

This is a portfolio rebuild of a pipeline I designed as a Data Analyst in D2C beauty eCommerce. Everything here is written from scratch, and **all data is synthetic**, created by `generate_data.py`. No company data or code is included.

## The problem

Every marketplace (Amazon, Flipkart, Nykaa, Myntra, Meesho, Blinkit, Instamart, Zepto, Shopify) exports sales in its own format:

| Problem | Example |
|---|---|
| Different headers | `order-id`, `Order No`, `ORDER_ID`, `Sub Order No` |
| Different dates | `2026-01-05`, `05-01-2026`, Excel serial `46027`, `2026-01-05 13:20:00 +0530` |
| Different product IDs | ASIN, FSN, EAN, seller SKU |
| Excel damage | EAN `8901111000001` saved as `8.901111E+12` |
| Junk rows | Report titles above the header, duplicate lines from re-exports |

Done by hand in Excel, this meant 2–3 hours of preparation every day and reports that were two or three days old.

## What the pipeline does

```mermaid
flowchart LR
    A[9 marketplace CSV exports] --> B[Header auto-detect + alias mapping]
    B --> C[Parse dates, amounts, product IDs]
    C --> D[Map ASIN / FSN / EAN / SKU to master SKU]
    D --> E[(fact_sales: replace by date)]
    D --> F[(etl_audit_log)]
    E --> G[v_daily_sales: Power BI]
```

- **Header auto-detection:** finds the real header row even with report titles above it, and maps 30+ header variants to 5 standard columns.
- **Date normalisation:** ISO dates, day-month-year, timestamps with time zones and Excel serial numbers.
- **Product mapping:** a master SKU table plus an ID mapper, so ASINs, FSNs, EANs and seller SKUs all resolve to one product. EANs damaged into scientific notation are recovered by prefix matching.
- **Replace-by-date loads:** reloading a day replaces it instead of duplicating it, so the job is safe to rerun.
- **Audit log:** every file's row count, unmapped lines and load time are recorded.

## Results on the sample data

```
Loaded 279 files, 4111 sales lines, 0 unmapped lines into data/warehouse.db
```

In the production version, the same design loads 450–500 files a month into a 17-table Azure SQL warehouse, cut daily preparation from 2–3 hours to 15–30 minutes, and made sales available the same day instead of T+2.

## Run it

```bash
pip install -r requirements.txt
python generate_data.py      # 31 days x 9 marketplaces of messy sample files
python run_etl.py            # load into data/warehouse.db and print revenue by marketplace
python -m pytest -q          # tests: date formats, header aliases, Excel-damaged EANs, safe reloads
```

## Files

| Path | What it is |
|---|---|
| `generate_data.py` | Creates the synthetic messy exports |
| `etl/normalize.py` | Header detection, date, amount and product ID cleaning |
| `etl/load.py` | ID mapping, de-duplication, replace-by-date load, audit log |
| `sql/schema_sqlite.sql` | Local warehouse schema and reporting view |
| `sql/azure_sql_schema.sql` | The same model in T-SQL for Azure SQL, with a transactional load procedure |
| `tests/test_etl.py` | Unit tests |

## Tech

Python, SQL (SQLite locally, T-SQL for Azure SQL), pytest. In production the loader runs as a scheduled Azure Function, with a OneDrive file-watcher triggering loads.

---
Prashant Rajput · [LinkedIn](https://www.linkedin.com/in/prashantrajput21/) · [GitHub](https://github.com/Prashantt21)
