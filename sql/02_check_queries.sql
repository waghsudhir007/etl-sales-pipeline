-- Check queries to run against output/warehouse.db after the pipeline.
-- Example:  sqlite3 output/warehouse.db < sql/02_check_queries.sql

-- 1. How many clean rows were loaded?
SELECT 'customers' AS table_name, COUNT(*) AS rows_loaded FROM customers
UNION ALL SELECT 'products', COUNT(*) FROM products
UNION ALL SELECT 'orders', COUNT(*) FROM orders
UNION ALL SELECT 'rejected_rows', COUNT(*) FROM rejected_rows;

-- 2. Total revenue from loaded orders
SELECT COUNT(*) AS total_orders, SUM(total_amount) AS total_revenue_inr
FROM orders;

-- 3. Why were rows rejected?
SELECT source, reason, COUNT(*) AS rows_rejected
FROM rejected_rows
GROUP BY source, reason
ORDER BY source, rows_rejected DESC;

-- 4. Revenue by category (orders joined to products)
SELECT p.category, SUM(o.total_amount) AS revenue_inr
FROM orders o
JOIN products p ON p.product_id = o.product_id
GROUP BY p.category
ORDER BY revenue_inr DESC;

-- 5. Pipeline run log
SELECT * FROM pipeline_run_log;
