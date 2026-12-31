# VikrayAI — Sales Data Analysis Dashboard

**Problem:** Retail teams need to turn raw sales exports (in CSV, Excel, JSON, or text formats) into clear business summaries per user account.

**Features:**
- Analyst registration, login, and logout with hashed passwords
- Per-user private sales report upload and persistent analysis
- Multi-format parsing: **CSV (`.csv`), Excel (`.xlsx`, `.xlsm`, `.xls`), JSON (`.json`, `.jsonl`, `.ndjson`), TSV (`.tsv`), and TXT (`.txt`)**
- Smart column-alias matching and automatic currency/number cleaning (`₹`, `$`, `€`, `£`, commas)
- Revenue calculation, orders, units sold, average order value, date range, monthly revenue chart, and breakdowns by product, region, and category
- Built-in **Items Required in Your Sales Report** guide and one-click sample CSV template download
- Option to switch back to the built-in sample dataset at any time

**Stack:** Python, Flask, Pandas, Matplotlib, OpenPyXL, SQLite, HTML, CSS.

**Run:**
1. Create and activate a virtual environment (`python -m venv .venv`)
2. `pip install -r requirements.txt`
3. `python app.py`
4. Open `http://127.0.0.1:5000/register`

## Required Items in Uploaded Sales Reports

| Field | Status | Accepted Aliases |
| :--- | :--- | :--- |
| `order_date` | Required | `date`, `sale_date`, `sales_date`, `transaction_date`, `invoice_date` |
| `product` | Required | `product_name`, `item`, `item_name`, `sku`, `service`, `description` |
| `quantity` + `unit_price` *(or `revenue`)* | Required | Qty: `qty`, `units`, `units_sold`, `count` · Price: `price`, `rate`, `selling_price` · Direct: `revenue`, `total`, `amount`, `sales`, `net_sales` |
| `order_id` | Optional | `invoice_id`, `invoice_no`, `txn_id`, `id`, `order_no` |
| `region` | Optional | `zone`, `area`, `city`, `state`, `country`, `location`, `branch` |
| `category` | Optional | `product_category`, `segment`, `department`, `type`, `group` |

## Visual Theme & Login Template
- **Theme:** Distinct **Amber + Coral** dark espresso interface for the dashboard, login, and registration pages.
- **Login / Registration Template:** Based on **Login & Sign up - Dark Mode UI UX Design** (`dribbble.com/shots/24552589`), recolored to match VikrayAI's **Amber + Coral** palette with a sculptural sunset dunes showcase panel on the left and a sleek dark form panel on the right.
- **Brand identity:** VikrayAI uses a custom logo on the login/registration screen and a compact logo + project name in the dashboard header.

**Interview story:** I built a multi-user Flask analytics app where each analyst can upload sales reports in CSV, Excel, JSON, or TSV format. Pandas normalizes header aliases, cleans currency symbols, validates required columns, and aggregates KPIs plus per-user Matplotlib revenue charts.

**Production improvements:** CSRF protection, rate limiting, automated pytest suite, cloud object storage, and downloadable PDF/Excel executive summaries.
