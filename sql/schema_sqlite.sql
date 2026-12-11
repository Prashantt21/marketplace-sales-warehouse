-- Local (SQLite) version of the warehouse. sql/azure_sql_schema.sql is the T-SQL equivalent.
CREATE TABLE IF NOT EXISTS dim_product (
    master_sku TEXT PRIMARY KEY,
    product_name TEXT NOT NULL,
    mrp REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS map_product_id (      -- ASIN / FSN / EAN / SKU -> master SKU
    external_id TEXT NOT NULL,
    id_type TEXT NOT NULL,
    master_sku TEXT NOT NULL REFERENCES dim_product(master_sku),
    PRIMARY KEY (external_id, id_type)
);
CREATE TABLE IF NOT EXISTS fact_sales (
    marketplace TEXT NOT NULL,
    order_id TEXT NOT NULL,
    order_date TEXT NOT NULL,
    master_sku TEXT NOT NULL REFERENCES dim_product(master_sku),
    quantity INTEGER NOT NULL,
    amount REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_sales_mkt_date ON fact_sales(marketplace, order_date);
CREATE TABLE IF NOT EXISTS etl_audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    loaded_at TEXT DEFAULT CURRENT_TIMESTAMP,
    file_name TEXT, marketplace TEXT,
    rows_loaded INTEGER, rows_unmapped INTEGER, seconds REAL
);
CREATE VIEW IF NOT EXISTS v_daily_sales AS
SELECT order_date, marketplace, SUM(quantity) AS units, ROUND(SUM(amount), 2) AS revenue
FROM fact_sales GROUP BY order_date, marketplace;
