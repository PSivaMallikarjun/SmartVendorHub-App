"""Reproducible vendor sales analytics from a CSV file."""
import argparse
import csv
import html
import sqlite3
from pathlib import Path

SCHEMA = """CREATE TABLE sales (
    order_id TEXT PRIMARY KEY, date TEXT NOT NULL, item TEXT NOT NULL,
    quantity INTEGER NOT NULL CHECK(quantity > 0),
    unit_price_paise INTEGER NOT NULL CHECK(unit_price_paise >= 0),
    status TEXT NOT NULL CHECK(status IN ('fulfilled','cancelled','pending'))
)"""
DAILY = """SELECT date, COUNT(*) AS orders,
    SUM(CASE WHEN status='fulfilled' THEN quantity*unit_price_paise ELSE 0 END) AS revenue_paise
    FROM sales GROUP BY date ORDER BY date"""
ITEMS = """SELECT item, SUM(quantity) AS units, SUM(quantity*unit_price_paise) AS revenue_paise
    FROM sales WHERE status='fulfilled' GROUP BY item ORDER BY revenue_paise DESC, item"""
CANCELLATIONS = """SELECT item, COUNT(*) AS orders,
    SUM(CASE WHEN status='cancelled' THEN 1 ELSE 0 END) AS cancelled_orders,
    ROUND(100.0 * SUM(CASE WHEN status='cancelled' THEN 1 ELSE 0 END) / COUNT(*), 2)
        AS cancellation_rate_pct
    FROM sales GROUP BY item ORDER BY cancellation_rate_pct DESC, item"""
STATUS = "SELECT status, COUNT(*) AS orders FROM sales GROUP BY status ORDER BY status"


def load(path):
    from datetime import date
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.execute(SCHEMA)
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            required = {"order_id", "date", "item", "quantity", "unit_price_paise", "status"}
            if not required.issubset(reader.fieldnames or []):
                raise ValueError("Missing required CSV columns")
            for line, row in enumerate(reader, 2):
                try:
                    if not row["order_id"].strip() or not row["item"].strip():
                        raise ValueError("Empty ID or item")
                    day = date.fromisoformat(row["date"]).isoformat()
                    db.execute("INSERT INTO sales VALUES (?,?,?,?,?,?)",
                               (row["order_id"].strip(), day, row["item"].strip(),
                                int(row["quantity"]), int(row["unit_price_paise"]), row["status"].strip()))
                except (ValueError, TypeError, sqlite3.Error) as e:
                    raise ValueError(f"Invalid row {line}: {e}") from e
        db.commit()
        return db
    except Exception:
        db.close()
        raise


def report(db):
    return {name: [dict(r) for r in db.execute(query)]
            for name, query in [("daily", DAILY), ("items", ITEMS), ("status", STATUS), ("cancellations", CANCELLATIONS)]}


def write_report(data, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in data.items():
        if rows:
            with (out / (name + ".csv")).open("w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
    total = sum(r["revenue_paise"] for r in data["daily"]) / 100
    maximum = max((r["revenue_paise"] for r in data["daily"]), default=0) or 1
    bars = "".join(
        f'<div class="row"><span>{html.escape(r["date"])}</span>'
        f'<div class="track"><div class="bar" style="width:{100*r["revenue_paise"]/maximum:.2f}%"></div></div>'
        f'<b>₹{r["revenue_paise"]/100:,.2f}</b></div>' for r in data["daily"])
    items = "".join(f'<tr><td>{html.escape(r["item"])}</td><td>{r["units"]}</td>'
                    f'<td>₹{r["revenue_paise"]/100:,.2f}</td></tr>' for r in data["items"])
    cancellations = "".join(
        f'<tr><td>{html.escape(r["item"])}</td><td>{r["cancelled_orders"]}</td>'
        f'<td>{r["orders"]}</td><td>{r["cancellation_rate_pct"]:.2f}%</td></tr>'
        for r in data["cancellations"])
    page = f"""<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Vendor analytics</title><style>
    body{{font:16px system-ui;background:#f4f6f9;color:#18263b;max-width:900px;margin:40px auto;padding:0 16px}}
    section{{background:white;border-radius:12px;padding:22px;margin:18px 0}}
    .row{{display:flex;align-items:center;gap:12px;margin:10px 0}} .track{{flex:1;background:#e2e8f0;border-radius:6px}}
    .bar{{height:18px;background:#087e8b;border-radius:6px}} td,th{{padding:8px;text-align:left;border-bottom:1px solid #ddd}}
    </style><h1>Vendor sales analytics</h1><p>Revenue from fulfilled orders only.</p>
    <section><h2>Revenue</h2><strong>₹{total:,.2f}</strong></section>
    <section><h2>Daily revenue</h2>{bars}</section>
    <section><h2>Items by revenue</h2><table><tr><th>Item</th><th>Units</th><th>Revenue</th></tr>{items}</table></section>
    <section><h2>Cancellation rate by item</h2><p>Cancelled orders divided by all orders, including pending orders.</p>
    <table><tr><th>Item</th><th>Cancelled</th><th>All orders</th><th>Rate</th></tr>{cancellations}</table></section>
    </html>"""
    (out / "dashboard.html").write_text(page, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default=str(Path(__file__).with_name("sample.csv")))
    parser.add_argument("--output", default="analytics-output")
    args = parser.parse_args()
    try:
        db = load(args.input)
        try:
            write_report(report(db), args.output)
        finally:
            db.close()
    except (ValueError, OSError) as e:
        parser.exit(1, f"Error: {e}\n")


if __name__ == "__main__":
    main()
