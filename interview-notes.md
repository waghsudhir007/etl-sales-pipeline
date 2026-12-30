# Interview Notes — ETL Sales Pipeline

## Explain the project in simple English

1. I built a batch ETL pipeline in Python using only the standard library.
2. It reads three dirty CSV files: customers, products and orders.
3. In the transform step, I clean the text, fix city casing, remove
   duplicates by keeping the latest record, and validate every row.
4. Rows that fail validation are not loaded; they go to a `rejected_rows`
   table with the reason, so nothing is silently lost.
5. Clean rows are loaded into a SQLite warehouse with a full refresh, so
   running the pipeline again never creates duplicates.
6. I also check reconciliation: rows read must equal rows loaded plus
   rows rejected plus duplicates removed.
7. In my verified run, 300 orders loaded with total revenue of
   INR 9,800,244, and 14 bad rows were rejected with reasons.

Honest note: the data is sample / practice data. I added the dirty rows
myself to practise cleaning and validation. The pipeline logic is real;
it is not company production data.

## Likely questions and honest answers

**What is ETL?**
Extract, Transform, Load. Extract means reading data from a source.
Transform means cleaning and validating it. Load means writing it into a
warehouse or database where reports can use it.

**Why did you reject rows instead of fixing everything?**
Some problems can be fixed safely, like extra spaces or city casing.
Others cannot — for example, an order for customer 999 who does not
exist, or a negative quantity. Guessing would create wrong data, so I
reject those rows and record the reason for a human to check.

**How do you handle duplicates?**
I group by the primary key, like `customer_id`, and keep the row with
the latest `updated_at`. The older copies are counted as duplicates
removed, so the numbers still reconcile.

**What is reconciliation, and why does it matter?**
It proves no row was lost or double-counted: read = loaded + rejected +
duplicates. The pipeline asserts this for every source and stops if it
fails.

**What does idempotent mean here?**
Running the pipeline twice gives the same result as running it once.
I use a full-refresh load — tables are dropped and rebuilt each run —
so re-runs never duplicate data. For very large data I would later
learn incremental loading instead.

**Why SQLite and only the standard library?**
To keep the project simple and runnable anywhere with one command,
`python3 run_pipeline.py`, with nothing to install. The same ETL ideas
apply to bigger tools; I am still learning those. I practise SQL Server
(SSMS) on my laptop, so T-SQL versions of the warehouse and check-query
scripts are included in `sql/sqlserver/` for that practice; they were not
executed in the build environment, and the tested default is SQLite.

**How did you validate foreign keys?**
Orders are checked against the cleaned customer and product IDs. If an
order points to a customer or product that is not in the clean data,
the order is rejected with a foreign-key reason.

**How do you know the pipeline works?**
I wrote 9 unit tests with `unittest` covering city cleaning, date
validation, dedupe, counts per source, reconciliation, revenue,
rejected-row reasons, no dirty values loaded, and safe re-runs.
All 9 pass.

**What would you improve next?**
Incremental loading instead of full refresh, reading from a real
database or API instead of CSV files, scheduling the pipeline, and
adding more data-quality checks. I would learn these step by step.
