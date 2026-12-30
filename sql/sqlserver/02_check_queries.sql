-- Check queries for the ETL sales pipeline warehouse (SQL Server / T-SQL).
--
-- For SSMS practice on my laptop: run these in SQL Server Management
-- Studio (SSMS) against the practice database where
-- sql/sqlserver/01_create_warehouse.sql was run and the cleaned data
-- was loaded. Honest note: these queries were NOT executed in the build
-- environment (no SQL Server there). The tested default is the SQLite
-- version in sql/02_check_queries.sql.
--
-- If the same cleaned data is loaded, expect the same results as the
-- verified SQLite run: 60 customers, 8 products, 300 orders,
-- 14 rejected rows, total revenue INR 9,800,244.

-- 1. How many clean rows were loaded?
SELECT N'customers' AS table_name, COUNT(*) AS rows_loaded FROM dbo.customers
UNION ALL SELECT N'products', COUNT(*) FROM dbo.products
UNION ALL SELECT N'orders', COUNT(*) FROM dbo.orders
UNION ALL SELECT N'rejected_rows', COUNT(*) FROM dbo.rejected_rows;

-- 2. Total revenue from loaded orders
SELECT COUNT(*) AS total_orders, SUM(total_amount) AS total_revenue_inr
FROM dbo.orders;

-- 3. Why were rows rejected?
SELECT source, reason, COUNT(*) AS rows_rejected
FROM dbo.rejected_rows
GROUP BY source, reason
ORDER BY source, rows_rejected DESC;

-- 4. Revenue by category (orders joined to products)
SELECT p.category, SUM(o.total_amount) AS revenue_inr
FROM dbo.orders AS o
JOIN dbo.products AS p ON p.product_id = o.product_id
GROUP BY p.category
ORDER BY revenue_inr DESC;

-- 5. Pipeline run log (most recent first)
SELECT log_id, run_time, source, rows_read, rows_loaded,
       rows_rejected, duplicates_removed
FROM dbo.pipeline_run_log
ORDER BY run_time DESC, log_id DESC;

-- 6. Extra SSMS practice: TOP is the T-SQL equivalent of LIMIT.
-- Top 10 orders by amount:
SELECT TOP (10) order_id, order_date, customer_id, product_id,
       quantity, unit_price, total_amount
FROM dbo.orders
ORDER BY total_amount DESC;

-- Top 5 customers by revenue:
SELECT TOP (5) c.customer_id, c.customer_name, c.city,
       SUM(o.total_amount) AS revenue_inr
FROM dbo.orders AS o
JOIN dbo.customers AS c ON c.customer_id = o.customer_id
GROUP BY c.customer_id, c.customer_name, c.city
ORDER BY revenue_inr DESC;
