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
