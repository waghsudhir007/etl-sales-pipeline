-- Warehouse tables for the ETL sales pipeline (SQLite).
-- Full-refresh load: tables are dropped and rebuilt on every run,
-- so re-running the pipeline never creates duplicate rows.

DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS rejected_rows;
DROP TABLE IF EXISTS pipeline_run_log;

CREATE TABLE customers (
    customer_id   INTEGER PRIMARY KEY,
    customer_name TEXT NOT NULL,
    city          TEXT NOT NULL
);

CREATE TABLE products (
    product_id   INTEGER PRIMARY KEY,
    product_name TEXT NOT NULL,
    category     TEXT NOT NULL,
    unit_price   INTEGER NOT NULL CHECK (unit_price > 0)
);

CREATE TABLE orders (
    order_id     INTEGER PRIMARY KEY,
    order_date   TEXT NOT NULL,             -- YYYY-MM-DD
    customer_id  INTEGER NOT NULL REFERENCES customers (customer_id),
    product_id   INTEGER NOT NULL REFERENCES products (product_id),
    quantity     INTEGER NOT NULL CHECK (quantity > 0),
    unit_price   INTEGER NOT NULL CHECK (unit_price > 0),
    total_amount INTEGER NOT NULL
);

-- Every bad source row lands here with the reason it was rejected.
CREATE TABLE rejected_rows (
    source  TEXT NOT NULL,
    raw_row TEXT NOT NULL,
    reason  TEXT NOT NULL
);

-- One row per source per run: what the pipeline read / loaded / rejected.
CREATE TABLE pipeline_run_log (
    run_time           TEXT NOT NULL,
    source             TEXT NOT NULL,
    rows_read          INTEGER NOT NULL,
    rows_loaded        INTEGER NOT NULL,
    rows_rejected      INTEGER NOT NULL,
    duplicates_removed INTEGER NOT NULL
);
