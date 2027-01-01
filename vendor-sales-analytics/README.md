# Vendor sales analytics

A reproducible analyst workflow for SmartVendorHub. It loads order data into SQLite, validates records, runs SQL aggregations and exports CSV reports plus a standalone HTML dashboard. The included data is synthetic.

## Run

From this directory, using Python 3.10 or later

```sh
python3 -m unittest -v
python3 analyze.py --output analytics-output
```

Open `analytics-output/dashboard.html`. To analyze another CSV, pass `--input path/to/orders.csv`. Required columns are `order_id,date,item,quantity,unit_price_paise,status`. Dates use ISO format. Status must be fulfilled, cancelled or pending. Prices are integer paise.

## Metrics

- Daily order count includes every status. Revenue includes fulfilled orders only.
- Item totals include fulfilled units and their revenue.
- Status counts show the order distribution.
- Cancellation rate by item is cancelled orders divided by all orders for that item, including pending orders. It is exported to `cancellations.csv` and shown in the dashboard. Pending orders can later change status, so this is a snapshot rate.
- The sample contains seven orders and ₹774 in fulfilled revenue.

The tool does not infer profit because cost data is absent. Do not commit customer identifiers or confidential sales data.

## Collaboration opportunities

Contributions are welcome through a pull request. A useful next analyst task is to add a weekly category breakdown with a documented category mapping, validation and tests.

Record contributors according to the work they actually submit or review. No collaborator or employment claim is implied by this guide.
