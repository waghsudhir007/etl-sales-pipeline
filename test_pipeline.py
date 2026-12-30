"""Tests for the ETL pipeline. Run: python3 -m unittest -v"""

import sqlite3
import tempfile
import unittest
from pathlib import Path

from run_pipeline import clean_city, dedupe, run_pipeline, valid_date


class TestHelpers(unittest.TestCase):
    def test_clean_city_fixes_case_and_spaces(self):
        self.assertEqual(clean_city("  mumbai "), "Mumbai")
        self.assertEqual(clean_city("PUNE"), "Pune")

    def test_valid_date(self):
        self.assertTrue(valid_date("2026-05-01"))
        self.assertFalse(valid_date("2026-13-40"))
        self.assertFalse(valid_date("01/05/2026"))

    def test_dedupe_keeps_latest(self):
        rows = [{"id": "1", "v": "old", "updated_at": "2026-01-01"},
                {"id": "1", "v": "new", "updated_at": "2026-06-01"},
                {"id": "2", "v": "x", "updated_at": "2026-01-01"}]
        unique, removed = dedupe(rows, "id")
        self.assertEqual(removed, 1)
        self.assertEqual({r["id"]: r["v"] for r in unique}, {"1": "new", "2": "x"})


class TestPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db = Path(cls.tmp.name) / "warehouse.db"
        cls.summary = run_pipeline(db_path=cls.db)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def query(self, sql):
        conn = sqlite3.connect(self.db)
        rows = conn.execute(sql).fetchall()
        conn.close()
        return rows

    def test_counts_per_source(self):
        s = self.summary["sources"]
        self.assertEqual(s["customers"], {"read": 65, "loaded": 60,
                                          "rejected": 3, "duplicates_removed": 2})
        self.assertEqual(s["products"], {"read": 12, "loaded": 8,
                                         "rejected": 3, "duplicates_removed": 1})
        self.assertEqual(s["orders"], {"read": 310, "loaded": 300,
                                       "rejected": 8, "duplicates_removed": 2})

    def test_reconciliation(self):
        for s in self.summary["sources"].values():
            self.assertEqual(s["read"],
                             s["loaded"] + s["rejected"] + s["duplicates_removed"])

    def test_revenue_matches_sample_data(self):
        self.assertEqual(self.summary["loaded_orders_revenue_inr"], 9800244)
        self.assertEqual(self.query("SELECT SUM(total_amount) FROM orders")[0][0],
                         9800244)

    def test_rejected_rows_have_reasons(self):
        rows = self.query("SELECT source, reason FROM rejected_rows")
        self.assertEqual(len(rows), 14)
        self.assertTrue(all(reason for _, reason in rows))

    def test_no_dirty_values_loaded(self):
        self.assertEqual(self.query(
            "SELECT COUNT(*) FROM orders WHERE quantity <= 0")[0][0], 0)
        self.assertEqual(self.query(
            "SELECT COUNT(*) FROM customers WHERE city != TRIM(city) "
            "OR city = ''")[0][0], 0)

    def test_rerun_does_not_duplicate(self):
        run_pipeline(db_path=self.db)  # full refresh
        self.assertEqual(self.query("SELECT COUNT(*) FROM orders")[0][0], 300)
        self.assertEqual(self.query("SELECT COUNT(*) FROM customers")[0][0], 60)


if __name__ == "__main__":
    unittest.main()
