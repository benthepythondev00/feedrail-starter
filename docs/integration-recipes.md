# Integration recipes

All sample endpoints are keyless. The examples below call the live production API at `https://getfeedrail.com`.

## Curl: live samples without a key

```bash
# PropTech: five listings from one portal
curl -sS "https://getfeedrail.com/api/samples/proptech?filter=idealista&limit=5"

# Freight: five Texas new authorities, as CSV
curl -sS "https://getfeedrail.com/api/samples/freight?filter=TX&segment=insurance&limit=5&format=csv"

# DACH: five e-commerce price rows
curl -sS "https://getfeedrail.com/api/samples/dach?filter=ecommerce_price_monitor&limit=5"

# Live metrics, canonical plans and health
curl -sS "https://getfeedrail.com/api/metrics"
curl -sS "https://getfeedrail.com/api/plans?vertical=freight"
curl -sS "https://getfeedrail.com/health"
```

The server falls back to unfiltered rows when a filter matches nothing. Always inspect returned rows before assuming a filter was applied.

## Python: client library and CLI

The client uses only the Python 3.9+ standard library.

```python
from feedrail_client import FeedRailClient

client = FeedRailClient()

print(client.metrics())
print(client.plans(vertical="freight")[0]["display"])

rows = client.rows("freight", limit=10, filter="TX", segment="insurance")
for row in rows:
    print(row["dot_number"], row["legal_name"], row["phy_state"])

csv_text = client.sample_csv("dach", limit=10, filter="ecommerce_price_monitor")
open("dach.csv", "w", encoding="utf-8").write(csv_text)
```

Legacy helper functions remain available:

```python
from feedrail_client import get_sample, get_sample_csv

rows = get_sample("proptech", portal="idealista", limit=5)
print(get_sample_csv("freight", state="TX", limit=5))
```

Command line usage:

```bash
python3 feedrail_client.py metrics
python3 feedrail_client.py plans --vertical proptech
python3 feedrail_client.py samples --vertical proptech --filter idealista --limit 5
python3 feedrail_client.py samples --vertical freight --filter TX --format csv --output tx.csv
```

Write-capable commands support `--dry-run`, which prints the request URL and JSON body without sending it:

```bash
python3 feedrail_client.py sample-request --email buyer@example.com --vertical freight --filter TX --dry-run
python3 feedrail_client.py spec --email buyer@example.com --vertical custom --target-urls "https://example.com/listings" --dry-run
python3 feedrail_client.py checkout --plan-id freight_feed_monthly --email buyer@example.com --dry-run
```

## Request an emailed sample and custom proof

`POST /api/sample-request` creates signed download links for the requested vertical and emails them:

```bash
curl -sS -X POST "https://getfeedrail.com/api/sample-request" \
  -H "Content-Type: application/json" \
  -d '{"email":"buyer@example.com","company":"Acme Realty","vertical":"freight","buyer_role":"insurance","filter_query":"TX"}'
```

`POST /api/async-spec` is the no-call custom feed intake. On the `async_sample` channel, FeedRail returns a verified 50-row proof and a fixed-price activation link within 24 hours:

```bash
curl -sS -X POST "https://getfeedrail.com/api/async-spec" \
  -H "Content-Type: application/json" \
  -d '{"email":"buyer@example.com","company":"Acme Realty","vertical":"custom","target_urls":"https://example.com/listings","fields_needed":"title, price, city, url","destination":"s3","cadence":"daily","preferred_channel":"async_sample"}'
```

## Load a sample into SQLite

```python
import sqlite3
from feedrail_client import FeedRailClient

rows = FeedRailClient().rows("freight", limit=50, filter="TX")
con = sqlite3.connect("feedrail.db")
if rows:
    cols = list(rows[0])
    con.execute("CREATE TABLE IF NOT EXISTS carriers (" + ", ".join(f"{c} TEXT" for c in cols) + ")")
    con.executemany(
        f"INSERT INTO carriers VALUES ({','.join('?' for _ in cols)})",
        [[row[c] for c in cols] for row in rows],
    )
    con.commit()
```

Replace `json_value` handling as needed for your warehouse types. `cargo_json` is a JSON-encoded string array; parse it with `json.loads(row["cargo_json"])`.

## Validate rows against JSON Schemas

Each example in `examples/` validates against the schema for its vertical:

```python
import json
from pathlib import Path

schema = json.loads(Path("schemas/freight-row.schema.json").read_text(encoding="utf-8"))
rows = json.loads(Path("examples/freight-sample.json").read_text(encoding="utf-8"))["rows"]
assert all(set(schema["required"]) <= set(row) for row in rows)
```

For full JSON Schema validation use any draft 2020-12 validator. The repository's own stdlib validator runs with `python3 scripts/validate.py`.

## Postman

Import `postman/FeedRail.postman_collection.json` into Postman, or fork the public workspace:

https://www.postman.com/benthepythondev0-49426/workspace/feedrail-b2b-data-feeds/overview

The collection sets `baseUrl=https://getfeedrail.com` and uses no auth. Replace `token` with a token from `POST /api/sample-request` to test sample downloads.

## Start a managed feed

Self-serve plans are listed in `GET /api/plans` and at https://getfeedrail.com/#pricing. Monthly and annual plans (annual equals 10 monthly payments, 2 months free) use Stripe Checkout:

```bash
curl -sS -X POST "https://getfeedrail.com/api/checkout" \
  -H "Content-Type: application/json" \
  -d '{"plan_id":"freight_feed_monthly","email":"buyer@example.com","company":"Acme Realty"}'
```

No charge occurs until the buyer pays on the returned Stripe Checkout URL. Do not hardcode or commit real API keys or customer data.
