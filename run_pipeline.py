"""
ETL Sales Pipeline (sample / practice data)
============================================
Extract  : read 3 source CSV files (customers, products, orders)
Transform: clean text, fix city casing, parse dates, remove duplicates,
           validate values and foreign keys. Bad rows are NOT loaded;
           they go to a rejected_rows table with a reason.
Load     : write clean rows into a SQLite warehouse (output/warehouse.db)

Run it from this folder:
    python3 run_pipeline.py

The load is a FULL REFRESH: warehouse tables are dropped and rebuilt on
every run, so running the pipeline twice never duplicates data.
Only the Python standard library is used (csv, sqlite3, json, pathlib).
"""

import csv
import json
import sqlite3
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).parent
DATA = BASE / "data"
OUTPUT = BASE / "output"
RESULTS = BASE / "results"


def read_csv(path):
    """Read a CSV file and return a list of dictionaries (all values text)."""
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def clean_text(value):
    """Trim spaces. Return '' for missing values."""
    return (value or "").strip()


def clean_city(value):
    """'  mumbai ' -> 'Mumbai', 'PUNE' -> 'Pune'."""
    return clean_text(value).title()


def parse_int(value):
    """Return int(value), or None if the value is empty / not a number."""
    try:
        return int(clean_text(value))
    except ValueError:
        return None


def valid_date(value):
    """True only for real dates written as YYYY-MM-DD."""
    try:
        datetime.strptime(clean_text(value), "%Y-%m-%d")
        return True
    except ValueError:
        return False


def dedupe(rows, key_field):
    """
    Remove duplicate primary keys, keeping the row with the latest
    updated_at. Rows with an empty key are kept here; validation
    rejects them later so the reason is recorded.
    Returns (unique_rows, duplicates_removed).
    """
    best = {}
    no_key = []
    removed = 0
    for row in rows:
        key = clean_text(row.get(key_field))
        if not key:
            no_key.append(row)
            continue
        if key in best:
            removed += 1
            # Keep whichever version was updated most recently.
            if clean_text(row.get("updated_at")) > clean_text(best[key].get("updated_at")):
                best[key] = row
        else:
            best[key] = row
    return list(best.values()) + no_key, removed


def transform_customers(rows):
    """Validate customers. Returns (clean_rows, rejected_rows)."""
    clean, rejected = [], []
    for row in rows:
        customer_id = parse_int(row.get("customer_id"))
        name = clean_text(row.get("customer_name"))
        city = clean_city(row.get("city"))
        if customer_id is None:
            rejected.append(("customers", str(row), "customer_id is missing or not a number"))
        elif not name:
            rejected.append(("customers", str(row), "customer_name is empty"))
        elif not city:
            rejected.append(("customers", str(row), "city is empty"))
        else:
            clean.append((customer_id, name, city))
    return clean, rejected


def transform_products(rows):
    """Validate products. Returns (clean_rows, rejected_rows)."""
    clean, rejected = [], []
    for row in rows:
        product_id = parse_int(row.get("product_id"))
        name = clean_text(row.get("product_name"))
        category = clean_text(row.get("category")).title()
        price = parse_int(row.get("unit_price"))
        if product_id is None:
            rejected.append(("products", str(row), "product_id is missing or not a number"))
        elif not name:
            rejected.append(("products", str(row), "product_name is empty"))
        elif not category:
            rejected.append(("products", str(row), "category is empty"))
        elif price is None or price <= 0:
            rejected.append(("products", str(row), "unit_price must be greater than 0"))
        else:
            clean.append((product_id, name, category, price))
    return clean, rejected


def transform_orders(rows, valid_customer_ids, valid_product_ids):
    """Validate orders, including foreign keys. Returns (clean, rejected)."""
    clean, rejected = [], []
    for row in rows:
        order_id = parse_int(row.get("order_id"))
        order_date = clean_text(row.get("order_date"))
        customer_id = parse_int(row.get("customer_id"))
        product_id = parse_int(row.get("product_id"))
        quantity = parse_int(row.get("quantity"))
        price = parse_int(row.get("unit_price"))
        if order_id is None:
            reason = "order_id is missing or not a number"
        elif not valid_date(order_date):
            reason = "order_date is not a valid YYYY-MM-DD date"
        elif customer_id is None:
            reason = "customer_id is missing or not a number"
        elif customer_id not in valid_customer_ids:
            reason = "customer_id not found in customers (foreign key)"
        elif product_id is None:
            reason = "product_id is missing or not a number"
        elif product_id not in valid_product_ids:
            reason = "product_id not found in products (foreign key)"
        elif quantity is None or quantity <= 0:
            reason = "quantity must be greater than 0"
        elif price is None or price <= 0:
            reason = "unit_price must be greater than 0"
        else:
            total = quantity * price
            clean.append((order_id, order_date, customer_id, product_id,
                          quantity, price, total))
            continue
        rejected.append(("orders", str(row), reason))
    return clean, rejected


def run_pipeline(db_path=None):
    """Run extract -> transform -> load. Returns a summary dictionary."""
    OUTPUT.mkdir(exist_ok=True)
    RESULTS.mkdir(exist_ok=True)
    db_path = Path(db_path) if db_path else OUTPUT / "warehouse.db"

    # ---------- EXTRACT ----------
    raw_customers = read_csv(DATA / "customers.csv")
    raw_products = read_csv(DATA / "products.csv")
    raw_orders = read_csv(DATA / "orders.csv")

    # ---------- TRANSFORM ----------
    unique_customers, dup_c = dedupe(raw_customers, "customer_id")
    unique_products, dup_p = dedupe(raw_products, "product_id")
    unique_orders, dup_o = dedupe(raw_orders, "order_id")

    customers, rej_c = transform_customers(unique_customers)
    products, rej_p = transform_products(unique_products)
    customer_ids = {row[0] for row in customers}
    product_ids = {row[0] for row in products}
    orders, rej_o = transform_orders(unique_orders, customer_ids, product_ids)
    rejected = rej_c + rej_p + rej_o

    # Reconciliation: every source row must be explained.
    # read = loaded + rejected + duplicates removed
    stats = {
        "customers": {"read": len(raw_customers), "loaded": len(customers),
                      "rejected": len(rej_c), "duplicates_removed": dup_c},
        "products": {"read": len(raw_products), "loaded": len(products),
                     "rejected": len(rej_p), "duplicates_removed": dup_p},
        "orders": {"read": len(raw_orders), "loaded": len(orders),
                   "rejected": len(rej_o), "duplicates_removed": dup_o},
    }
    for source, s in stats.items():
        assert s["read"] == s["loaded"] + s["rejected"] + s["duplicates_removed"], \
            f"Reconciliation failed for {source}: {s}"

    total_revenue = sum(row[6] for row in orders)

    # ---------- LOAD (full refresh, so re-runs never duplicate) ----------
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    schema = (BASE / "sql" / "01_create_warehouse.sql").read_text(encoding="utf-8")
    cur.executescript(schema)
    cur.executemany("INSERT INTO customers VALUES (?, ?, ?)", customers)
    cur.executemany("INSERT INTO products VALUES (?, ?, ?, ?)", products)
    cur.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?)", orders)
    cur.executemany(
        "INSERT INTO rejected_rows (source, raw_row, reason) VALUES (?, ?, ?)",
        rejected)
    run_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for source, s in stats.items():
        cur.execute(
            "INSERT INTO pipeline_run_log "
            "(run_time, source, rows_read, rows_loaded, rows_rejected, duplicates_removed) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (run_time, source, s["read"], s["loaded"], s["rejected"],
             s["duplicates_removed"]))
    conn.commit()
    conn.close()

    # ---------- REPORT ----------
    summary = {"run_time": run_time, "sources": stats,
               "total_rejected": len(rejected),
               "loaded_orders_revenue_inr": total_revenue}
    (RESULTS / "pipeline_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8")
    with open(RESULTS / "rejected_rows.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["source", "reason", "raw_row"])
        for source, raw, reason in rejected:
            writer.writerow([source, reason, raw])
    return summary


if __name__ == "__main__":
    result = run_pipeline()
    print("ETL pipeline finished (full refresh load into output/warehouse.db)")
    for source, s in result["sources"].items():
        print(f"  {source:10s} read={s['read']:4d} loaded={s['loaded']:4d} "
              f"rejected={s['rejected']:3d} duplicates_removed={s['duplicates_removed']}")
    print(f"  total rejected rows : {result['total_rejected']} "
          f"(see results/rejected_rows.csv)")
    print(f"  loaded orders revenue: INR {result['loaded_orders_revenue_inr']:,}")
    print("  reconciliation: read = loaded + rejected + duplicates  OK")
