# ETL Sales Pipeline

A batch ETL (Extract, Transform, Load) pipeline in Python that takes three
dirty sales CSV files, cleans and validates them, and loads the good rows
into a SQLite warehouse. Bad rows are never silently dropped — they are
saved in a `rejected_rows` table with the reason they were rejected.

## The problem

Real source data is messy. In this project the source files contain:

- Duplicate rows (the same customer / product / order appearing twice)
- Missing values (empty name, empty city, empty category, missing IDs)
- Bad dates (`2026-13-40`, `01/05/2026`)
- Negative or zero quantity and price values
- Orders pointing to customers or products that do not exist
  (broken foreign keys)
- Inconsistent city text (`  mumbai `, `PUNE`)

Loading this directly into a warehouse would give wrong reports. The
pipeline cleans what it safely can (trimming spaces, fixing city casing,
keeping the latest duplicate) and rejects what it cannot, with a reason.

## Architecture

```text
 data/customers.csv ─┐
 data/products.csv  ─┼─► EXTRACT ─► TRANSFORM ─► LOAD ─► output/warehouse.db
 data/orders.csv    ─┘   (read      (clean,      (full    ├─ customers
                          CSVs)      dedupe,      refresh) ├─ products
                                     validate)             ├─ orders
                                                           ├─ rejected_rows
                                                           └─ pipeline_run_log

                                     results/pipeline_summary.json
                                     results/rejected_rows.csv
```

## About the data (honest note)

This is **sample / practice data**, not real company data. The 300 valid
orders were derived from an earlier sample sales dataset, and extra dirty
rows (duplicates, nulls, bad dates, invalid values, unknown foreign keys)
were added on purpose so the cleaning and validation steps can be seen
working. Customer names are placeholders like `Customer 1`. The pipeline
logic — cleaning, dedupe, validation, rejection reasons, reconciliation,
idempotent reload — is the real part of the project.

## How to run

Only Python 3 standard library is used. No packages to install.

```bash
python3 run_pipeline.py
```

Run the tests:

```bash
python3 -m unittest -v
```

## Database options

- **SQLite (default, tested):** `run_pipeline.py` loads into
  `output/warehouse.db` using `sql/01_create_warehouse.sql`. Zero install —
  it runs anywhere with Python 3, and all verified results below are from
  this version.
- **SQL Server (for SSMS practice):** T-SQL equivalents of the warehouse
  and check-query scripts are in `sql/sqlserver/`
  (`01_create_warehouse.sql`, `02_check_queries.sql`), written for
  practising in SQL Server Management Studio (SSMS) on my laptop.
  Honest note: these scripts were not executed in the build environment
  (no SQL Server there); the pipeline itself still runs on SQLite.

## What happens step by step

1. **Extract** — read `data/customers.csv`, `data/products.csv` and
   `data/orders.csv` with Python's `csv` module.
2. **Dedupe** — for duplicate primary keys, keep the row with the latest
   `updated_at` and count the duplicates removed.
3. **Transform / validate**
   - Trim spaces; fix city casing (`  mumbai ` → `Mumbai`, `PUNE` → `Pune`).
   - Customers: ID, name and city must be present.
   - Products: ID, name, category must be present; price must be > 0.
   - Orders: valid `YYYY-MM-DD` date, quantity > 0, price > 0, and the
     customer and product must exist in the cleaned customers/products
     (foreign-key check). `total_amount = quantity × unit_price`.
   - Any row that fails goes to `rejected_rows` with a plain-English reason.
4. **Reconciliation check** — for every source the pipeline asserts
   `rows read = rows loaded + rows rejected + duplicates removed`.
   If even one row is unexplained, the pipeline stops with an error.
5. **Load** — full refresh into SQLite (`output/warehouse.db`): tables are
   dropped and rebuilt from `sql/01_create_warehouse.sql` on every run, so
   re-running the pipeline never duplicates data (idempotent).
6. **Log and report** — one row per source is written to
   `pipeline_run_log` (rows read / loaded / rejected / duplicates), and a
   summary is saved to `results/pipeline_summary.json` plus
   `results/rejected_rows.csv`.

Check queries for the warehouse are in `sql/02_check_queries.sql`.

## Verified results

From a fresh run of `python3 run_pipeline.py`:

```text
ETL pipeline finished (full refresh load into output/warehouse.db)
  customers  read=  65 loaded=  60 rejected=  3 duplicates_removed=2
  products   read=  12 loaded=   8 rejected=  3 duplicates_removed=1
  orders     read= 310 loaded= 300 rejected=  8 duplicates_removed=2
  total rejected rows : 14 (see results/rejected_rows.csv)
  loaded orders revenue: INR 9,800,244
  reconciliation: read = loaded + rejected + duplicates  OK
```

| Source    | Read | Loaded | Rejected | Duplicates removed |
|-----------|-----:|-------:|---------:|-------------------:|
| customers |   65 |     60 |        3 |                  2 |
| products  |   12 |      8 |        3 |                  1 |
| orders    |  310 |    300 |        8 |                  2 |

- Total rejected rows: **14**, each with a reason (see
  `results/rejected_rows.csv`).
- Loaded orders revenue: **INR 9,800,244** across 300 orders.
- Revenue by category: Electronics INR 7,196,500; Furniture INR 2,499,000;
  Home INR 57,884; Stationery INR 46,860.
- Dedupe keeps the latest version: customer 1's city becomes `Mumbai`
  (from the newer `  mumbai ` row), customer 2 stays `Pune` (the `PUNE`
  duplicate was older).
- Running the pipeline a second time gives exactly the same counts
  (full-refresh load, no duplicates).
- Tests: `python3 -m unittest -v` — **9 tests, all passing**.

## Project structure

```text
etl-sales-pipeline/
├── run_pipeline.py            # the whole pipeline (extract/transform/load)
├── test_pipeline.py           # unit tests
├── data/                      # dirty source CSVs
│   ├── customers.csv
│   ├── products.csv
│   └── orders.csv
├── sql/
│   ├── 01_create_warehouse.sql        # SQLite (default, tested)
│   ├── 02_check_queries.sql           # SQLite check queries
│   └── sqlserver/                     # T-SQL versions for SSMS practice
│       ├── 01_create_warehouse.sql
│       └── 02_check_queries.sql
├── results/                   # summary from the latest run
│   ├── pipeline_summary.json
│   └── rejected_rows.csv
└── output/                    # generated warehouse.db (not committed)
```

## Skills used

- Python 3 (standard library only: `csv`, `sqlite3`, `json`, `pathlib`)
- ETL design: extract, transform, load
- Data cleaning: trimming, case normalisation, date validation
- Deduplication keeping the latest record
- Data validation and foreign-key checks
- Rejected-row handling with reasons
- Reconciliation (read = loaded + rejected + duplicates)
- Idempotent full-refresh loading
- SQL / SQLite warehouse tables and check queries
- Unit testing with `unittest`

## Author

**Sudhir Wagh** — Nandurbar, Maharashtra, India

- GitHub: https://github.com/waghsudhir007
- Portfolio: https://waghsudhir007.github.io/
