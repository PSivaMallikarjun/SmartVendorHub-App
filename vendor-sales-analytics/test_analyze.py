import tempfile
import unittest
from pathlib import Path
from analyze import load, report, write_report

class AnalyticsTests(unittest.TestCase):
    def test_sample_revenue_excludes_cancelled_and_pending(self):
        db = load(Path(__file__).with_name("sample.csv"))
        try:
            data = report(db)
            self.assertEqual(sum(r["revenue_paise"] for r in data["daily"]), 77400)
            self.assertEqual(data["items"][0]["item"], "Tomato")
            self.assertEqual(sum(r["orders"] for r in data["status"]), 7)
            with tempfile.TemporaryDirectory() as out:
                write_report(data, out)
                self.assertTrue((Path(out) / "dashboard.html").exists())
        finally:
            db.close()

    def test_cancellation_rates_include_pending_in_denominator(self):
        db = load(Path(__file__).with_name("sample.csv"))
        try:
            data = report(db)
            rates = {r["item"]: r for r in data["cancellations"]}
            self.assertEqual(rates["Potato"], {
                "item": "Potato", "orders": 2, "cancelled_orders": 1,
                "cancellation_rate_pct": 50.0})
            self.assertEqual(rates["Tomato"]["orders"], 3)
            self.assertEqual(rates["Tomato"]["cancellation_rate_pct"], 0.0)
            with tempfile.TemporaryDirectory() as out:
                write_report(data, out)
                self.assertTrue((Path(out) / "cancellations.csv").exists())
                self.assertIn("50.00%", (Path(out) / "dashboard.html").read_text(encoding="utf-8"))
        finally:
            db.close()

    def test_pending_orders_count_toward_cancellation_rate(self):
        with tempfile.TemporaryDirectory() as out:
            f = Path(out) / "mixed.csv"
            f.write_text("order_id,date,item,quantity,unit_price_paise,status\n"
                         "1,2026-01-01,A,1,100,fulfilled\n"
                         "2,2026-01-01,A,1,100,cancelled\n"
                         "3,2026-01-01,A,1,100,pending\n")
            db = load(f)
            try:
                row = report(db)["cancellations"][0]
                self.assertEqual(row["orders"], 3)
                self.assertEqual(row["cancellation_rate_pct"], 33.33)
            finally:
                db.close()

    def test_empty_input_has_no_cancellation_rates(self):
        with tempfile.TemporaryDirectory() as out:
            f = Path(out) / "empty.csv"
            f.write_text("order_id,date,item,quantity,unit_price_paise,status\n")
            db = load(f)
            try:
                self.assertEqual(report(db)["cancellations"], [])
            finally:
                db.close()

    def test_duplicate_ids_rejected(self):
        with tempfile.TemporaryDirectory() as out:
            f = Path(out) / "data.csv"
            f.write_text("order_id,date,item,quantity,unit_price_paise,status\n"
                         "1,2026-01-01,A,1,100,fulfilled\n"
                         "1,2026-01-02,B,1,100,fulfilled\n")
            with self.assertRaisesRegex(ValueError, "Invalid row 3"):
                load(f)

    def test_invalid_status_rejected(self):
        with tempfile.TemporaryDirectory() as out:
            f = Path(out) / "data.csv"
            f.write_text("order_id,date,item,quantity,unit_price_paise,status\n"
                         "1,2026-01-01,A,1,100,unknown\n")
            with self.assertRaises(ValueError):
                load(f)

if __name__ == "__main__":
    unittest.main()
