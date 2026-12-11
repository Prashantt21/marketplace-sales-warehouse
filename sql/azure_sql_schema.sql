-- Azure SQL / SQL Server version of the warehouse model.
CREATE TABLE dbo.dim_product (
    master_sku   VARCHAR(30)  NOT NULL PRIMARY KEY,
    product_name NVARCHAR(200) NOT NULL,
    mrp          DECIMAL(10,2) NOT NULL
);
CREATE TABLE dbo.map_product_id (
    external_id VARCHAR(40) NOT NULL,
    id_type     VARCHAR(10) NOT NULL CHECK (id_type IN ('ASIN','FSN','EAN','SKU')),
    master_sku  VARCHAR(30) NOT NULL REFERENCES dbo.dim_product(master_sku),
    CONSTRAINT pk_map_product_id PRIMARY KEY (external_id, id_type)
);
CREATE TABLE dbo.fact_sales (
    marketplace VARCHAR(20)  NOT NULL,
    order_id    VARCHAR(50)  NOT NULL,
    order_date  DATE         NOT NULL,
    master_sku  VARCHAR(30)  NOT NULL REFERENCES dbo.dim_product(master_sku),
    quantity    INT          NOT NULL,
    amount      DECIMAL(12,2) NOT NULL
);
CREATE CLUSTERED INDEX cx_fact_sales ON dbo.fact_sales(order_date, marketplace);
CREATE TABLE dbo.etl_audit_log (
    id            INT IDENTITY PRIMARY KEY,
    loaded_at     DATETIME2 DEFAULT SYSUTCDATETIME(),
    file_name     NVARCHAR(260), marketplace VARCHAR(20),
    rows_loaded   INT, rows_unmapped INT, seconds DECIMAL(9,3)
);
GO
-- Replace-by-date load from a staging table, inside one transaction.
CREATE OR ALTER PROCEDURE dbo.usp_load_sales @marketplace VARCHAR(20)
AS
BEGIN
    SET NOCOUNT ON;
    BEGIN TRANSACTION;
        DELETE f FROM dbo.fact_sales f
        WHERE f.marketplace = @marketplace
          AND f.order_date IN (SELECT DISTINCT order_date FROM stg.sales WHERE marketplace = @marketplace);
        INSERT INTO dbo.fact_sales (marketplace, order_id, order_date, master_sku, quantity, amount)
        SELECT s.marketplace, s.order_id, s.order_date, m.master_sku, s.quantity, s.amount
        FROM stg.sales s
        JOIN dbo.map_product_id m ON m.external_id = s.product_id
        WHERE s.marketplace = @marketplace;
    COMMIT;
END;
GO
CREATE OR ALTER VIEW dbo.v_daily_sales AS
SELECT order_date, marketplace, SUM(quantity) AS units, SUM(amount) AS revenue
FROM dbo.fact_sales GROUP BY order_date, marketplace;
