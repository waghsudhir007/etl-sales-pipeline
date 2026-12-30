# Pipeline Run Summary

Verified fresh run of `python3 run_pipeline.py` (sample / practice data):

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

- Total rejected rows: 14 (details with reasons in `rejected_rows.csv`)
- Loaded orders revenue: INR 9,800,244 across 300 orders
- Revenue by category: Electronics INR 7,196,500; Furniture INR 2,499,000;
  Home INR 57,884; Stationery INR 46,860
- Tests: `python3 -m unittest -v` — 9 tests, all passing
- Machine-readable summary: `pipeline_summary.json` (regenerated each run)
