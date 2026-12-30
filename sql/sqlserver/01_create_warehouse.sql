-- Warehouse tables for the ETL sales pipeline (SQL Server / T-SQL version).
--
-- For SSMS practice on my laptop: open this file in SQL Server Management
-- Studio (SSMS), select a practice database, and run it there.
-- Honest note: this script was NOT executed in the build environment
-- (no SQL Server there). The tested default is the SQLite version in
-- sql/01_create_warehouse.sql, which run_pipeline.py uses.
--
-- Full-refresh load: tables are dropped and rebuilt on every run,
-- so re-running never creates duplicate rows.
-- DROP TABLE IF EXISTS needs SQL Server 2016 or later. On older versions
-- the equivalent pattern is:
--     IF OBJECT_ID(N'dbo.orders', N'U') IS NOT NULL DROP TABLE dbo.orders;

DROP TABLE IF EXISTS dbo.orders;
DROP TABLE IF EXISTS dbo.customers;
DROP TABLE IF EXISTS dbo.products;
DROP TABLE IF EXISTS dbo.rejected_rows;
DROP TABLE IF EXISTS dbo.pipeline_run_log;
GO

CREATE TABLE dbo.customers (
    customer_id   INT           NOT NULL CONSTRAINT PK_customers PRIMARY KEY,
    customer_name NVARCHAR(100) NOT NULL,
    city          NVARCHAR(100) NOT NULL
);
GO

CREATE TABLE dbo.products (
    product_id   INT            NOT NULL CONSTRAINT PK_products PRIMARY KEY,
    product_name NVARCHAR(200)  NOT NULL,
    category     NVARCHAR(100)  NOT NULL,
    unit_price   DECIMAL(12, 2) NOT NULL
        CONSTRAINT CK_products_unit_price CHECK (unit_price > 0)
);
GO

CREATE TABLE dbo.orders (
    order_id     INT            NOT NULL CONSTRAINT PK_orders PRIMARY KEY,
    order_date   DATE           NOT NULL,   -- YYYY-MM-DD
    customer_id  INT            NOT NULL
        CONSTRAINT FK_orders_customers
        REFERENCES dbo.customers (customer_id),
    product_id   INT            NOT NULL
        CONSTRAINT FK_orders_products
        REFERENCES dbo.products (product_id),
    quantity     INT            NOT NULL
        CONSTRAINT CK_orders_quantity CHECK (quantity > 0),
    unit_price   DECIMAL(12, 2) NOT NULL
        CONSTRAINT CK_orders_unit_price CHECK (unit_price > 0),
    total_amount DECIMAL(12, 2) NOT NULL
);
GO

-- Every bad source row lands here with the reason it was rejected.
-- IDENTITY gives each rejected row its own auto-numbered id.
CREATE TABLE dbo.rejected_rows (
    rejected_id INT IDENTITY(1, 1) NOT NULL
        CONSTRAINT PK_rejected_rows PRIMARY KEY,
    source      NVARCHAR(50)  NOT NULL,
    raw_row     NVARCHAR(MAX) NOT NULL,
    reason      NVARCHAR(500) NOT NULL,
    rejected_at DATETIME2     NOT NULL
        CONSTRAINT DF_rejected_rows_rejected_at DEFAULT SYSDATETIME()
);
GO

-- One row per source per run: what the pipeline read / loaded / rejected.
CREATE TABLE dbo.pipeline_run_log (
    log_id             INT IDENTITY(1, 1) NOT NULL
        CONSTRAINT PK_pipeline_run_log PRIMARY KEY,
    run_time           DATETIME2    NOT NULL
        CONSTRAINT DF_pipeline_run_log_run_time DEFAULT SYSDATETIME(),
    source             NVARCHAR(50) NOT NULL,
    rows_read          INT          NOT NULL,
    rows_loaded        INT          NOT NULL,
    rows_rejected      INT          NOT NULL,
    duplicates_removed INT          NOT NULL
);
GO

-- ---------------------------------------------------------------------------
-- Example only (commented out): upsert one customer with MERGE.
-- In the SQLite pipeline, duplicates are resolved in Python by keeping the
-- row with the latest updated_at. In SQL Server, MERGE does the same job
-- inside the database: update the row if the key exists, insert if not.
-- Uncomment and change the values to practise in SSMS.
--
-- MERGE INTO dbo.customers AS target
-- USING (SELECT 1 AS customer_id, N'Customer 1' AS customer_name,
--               N'Mumbai' AS city) AS src
--     ON target.customer_id = src.customer_id
-- WHEN MATCHED THEN
--     UPDATE SET target.customer_name = src.customer_name,
--                target.city          = src.city
-- WHEN NOT MATCHED BY TARGET THEN
--     INSERT (customer_id, customer_name, city)
--     VALUES (src.customer_id, src.customer_name, src.city);
-- ---------------------------------------------------------------------------
