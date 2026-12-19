# FeedRail B2B Data Feeds: OpenAPI, JSON Schemas, Postman Collection and Python Starter

OpenAPI 3.1 definition, JSON Schemas, Postman collection, zero-dependency Python client and CLI, Agent Skill and integration docs for [FeedRail B2B Data Feeds](https://getfeedrail.com). The free sample API needs no key and no signup and returns live rows for three verticals:

- **PropTech:** normalized sale and rental listings from 15 global portals.
- **US Freight:** newly authorized US DOT / FMCSA motor carriers from the public Company Census dataset.
- **DACH:** price, inventory and tariff rows from German, Austrian and Swiss public sources.

Last verified: 2026-12-19 against the live API at `https://getfeedrail.com`. The snapshot in [`examples/metrics.json`](examples/metrics.json) recorded 93,993 PropTech listings, 15 PropTech portals, 8,229 FMCSA carriers, 14 active DACH feeds and a 99.5% SLA. The live numbers at [`https://getfeedrail.com/api/metrics`](https://getfeedrail.com/api/metrics) may be higher.

Start a managed feed: [https://getfeedrail.com/#pricing](https://getfeedrail.com/#pricing). Vertical pages: [PropTech](https://getfeedrail.com/proptech), [Freight](https://getfeedrail.com/freight), [DACH](https://getfeedrail.com/dach). Compare FeedRail with alternatives: [https://getfeedrail.com/compare](https://getfeedrail.com/compare). Source repository: [https://github.com/benthepythondev00/feedrail-starter](https://github.com/benthepythondev00/feedrail-starter).

## What is in this repository

| Path | What it gives you |
| --- | --- |
| [`openapi/feedrail.openapi.json`](openapi/feedrail.openapi.json) | Canonical OpenAPI 3.1.0 document for all 8 public endpoints. |
| [`openapi/feedrail.openapi.yaml`](openapi/feedrail.openapi.yaml) | YAML twin generated from the JSON spec for tools that prefer YAML. |
| [`schemas/`](schemas/) | JSON Schema 2020-12 files for every row type, envelope, request and response. |
| [`postman/FeedRail.postman_collection.json`](postman/FeedRail.postman_collection.json) | Postman Collection v2.1 with folders, example bodies and response tests. |
| [`feedrail_client.py`](feedrail_client.py) | Python 3.9+ standard-library client and CLI. No dependencies. |
| [`skills/feedrail-b2b-data-feeds/SKILL.md`](skills/feedrail-b2b-data-feeds/SKILL.md) | Agent Skill for coding assistants. Install with `npx skills add benthepythondev00/feedrail-starter`. Listed at https://www.skills.sh/benthepythondev00/feedrail-starter/feedrail-b2b-data-feeds. |
| [`docs/field-reference.md`](docs/field-reference.md) | Field-by-field reference for all three verticals and request objects. |
| [`docs/integration-recipes.md`](docs/integration-recipes.md) | Curl, Python, SQLite, Postman and checkout recipes. |
| [`docs/pricing-and-delivery.md`](docs/pricing-and-delivery.md) | All 18 plans from the canonical plan API plus delivery options. |
| [`examples/`](examples/) | Real 5-row samples captured from the live API on 2026-12-19, plus plans, metrics and health snapshots. |
| [`context7.json`](context7.json), [`apis.json`](apis.json), [`llms.txt`](llms.txt) | Machine-readable discovery manifests for Context7, APIs.io and AI agents. |
| [`scripts/validate.py`](scripts/validate.py) | Offline contract checks and optional live API comparison. |
| [`tests/test_starter.py`](tests/test_starter.py) | Offline unit tests for the client, CLI, schemas, OpenAPI, Postman collection and metadata. |

## Quick start

### 1. Fetch live samples with curl (no API key)

```bash
curl -sS "https://getfeedrail.com/api/samples/proptech?filter=idealista&limit=5"
curl -sS "https://getfeedrail.com/api/samples/freight?filter=TX&segment=insurance&limit=5"
curl -sS "https://getfeedrail.com/api/samples/dach?filter=ecommerce_price_monitor&limit=5"
curl -sS "https://getfeedrail.com/api/samples/freight?limit=5&format=csv"
```

### 2. Use the Python client or CLI

```python
from feedrail_client import FeedRailClient

client = FeedRailClient()
rows = client.rows("freight", limit=10, filter="TX", segment="insurance")
for row in rows:
    print(row["dot_number"], row["legal_name"], row["phy_state"])
```

```bash
python3 feedrail_client.py metrics
python3 feedrail_client.py plans --vertical freight
python3 feedrail_client.py samples --vertical proptech --filter idealista --limit 5
python3 feedrail_client.py samples --vertical freight --filter TX --format csv --output tx.csv
python3 feedrail_client.py sample-request --email buyer@example.com --vertical freight --dry-run
```

The legacy helpers `get_sample("freight", state="TX", limit=25)` and `get_sample_csv(...)` still work; the `state`, `portal` and `feed_type` keywords map to the API's `filter` parameter.

### 3. Import into Postman

Import [`postman/FeedRail.postman_collection.json`](postman/FeedRail.postman_collection.json), or fork the public workspace:

[https://www.postman.com/benthepythondev0-49426/workspace/feedrail-b2b-data-feeds/overview](https://www.postman.com/benthepythondev0-49426/workspace/feedrail-b2b-data-feeds/overview)

### 4. Use the OpenAPI file

```bash
# Lint with Redocly
npx @redocly/cli lint openapi/feedrail.openapi.yaml

# Or import openapi/feedrail.openapi.json into Swagger UI, Insomnia, Bruno, Kiota or an SDK generator
```

## Live API endpoints

All documented endpoints are keyless. Paid managed feeds are provisioned separately after checkout with buyer credentials or a delivery destination.

| Method | Path | What it returns |
| --- | --- | --- |
| `GET` | `/health` | `{"ok": true, "service": "feedrail-b2b", "time": "..."}` |
| `GET` | `/api/metrics` | Live row counts, portal count, DACH feed count, SLA and proof ETA. |
| `GET` | `/api/plans` | Canonical plan list; optional `vertical=proptech\|freight\|dach` filter. |
| `GET` | `/api/samples/{vertical}` | Up to 50 live rows for `proptech`, `freight` or `dach`; `format=json` (default) or `csv`; filters `filter`, `segment`, `limit` (1 to 50, default 10), `session_id`. |
| `POST` | `/api/sample-request` | Creates signed CSV and JSON download links and emails them to the supplied address. |
| `GET` | `/api/download/{token}` | Downloads the requested sample as `csv` (default) or `json`. |
| `POST` | `/api/async-spec` | No-call custom feed intake; `async_sample` channel targets a verified 50-row proof within 24 hours. |
| `POST` | `/api/checkout` | Creates a Stripe Checkout Session for a `plan_id` from `/api/plans`. No charge until the buyer pays. |

The live site also exposes `/` (`/proptech`, `/freight`, `/dach`, `/compare`), `/terms`, `/privacy`, `/robots.txt`, `/sitemap.xml` and `/llms.txt`. Its FastAPI-generated `/openapi.json` includes internal HTML and telemetry routes; the curated [`openapi/feedrail.openapi.json`](openapi/feedrail.openapi.json) lists only the public integration endpoints.

## Row shapes

Every sample and managed feed row is a flat JSON object. Full field tables, null rules and types are in [`docs/field-reference.md`](docs/field-reference.md) and the JSON Schemas in [`schemas/`](schemas/).

| Vertical | Fields |
| --- | --- |
| PropTech (17) | `source`, `kind`, `address`, `city`, `region`, `postal_code`, `country`, `price`, `currency`, `price_period`, `beds`, `baths`, `area`, `area_unit`, `property_type`, `listed_at`, `url` |
| Freight (16) | `dot_number`, `legal_name`, `dba_name`, `phy_city`, `phy_state`, `phy_zip`, `phone`, `email_address`, `company_officer`, `power_units`, `total_drivers`, `fleet_tier`, `operation_class`, `cargo_json`, `add_date`, `is_new_authority` |
| DACH (12) | `feed_type`, `portal`, `sku_or_ean`, `category`, `title`, `best_price_eur`, `prev_price_eur`, `delta_pct`, `merchants_count`, `in_stock`, `url`, `captured_at` |

Example PropTech row from [`examples/proptech-sample.json`](examples/proptech-sample.json):

```json
{
  "source": "idealista",
  "kind": "rent",
  "address": "Apartamento T2 na Rua Fernanda Botelho, Avenida do Uruguai, Benfica",
  "city": "Benfica",
  "region": "Lisboa",
  "postal_code": null,
  "country": "PT",
  "price": 1500.0,
  "currency": "EUR",
  "price_period": "month",
  "beds": 2.0,
  "baths": 1.0,
  "area": 108.0,
  "area_unit": "sqm",
  "property_type": "flat",
  "listed_at": null,
  "url": "https://www.idealista.pt/imovel/35543071/"
}
```

Example Freight row details: `cargo_json` is a JSON-encoded string array such as `"[\"Building Materials\", \"Construction\"]"`, and `is_new_authority` is `1` for newly authorized carriers. Example DACH row details: prices are in EUR and `captured_at` is an ISO date-time.

## Pricing

Prices come from the canonical [`GET /api/plans`](https://getfeedrail.com/api/plans) response and match the Stripe Checkout line items. Annual plans equal 10 monthly payments (2 months free).

| Vertical | Entry monthly | Annual (2 months free) | Higher tiers |
| --- | --- | --- | --- |
| PropTech | $990/mo | $9,900/yr | Dedicated Pipeline $2,950/mo, Enterprise Cluster $5,500/mo |
| US Freight (FMCSA) | $750/mo | $7,500/yr | Enriched Carrier Pipeline $2,950/mo, Multi-Branch $4,950/mo |
| DACH | €990/mo | €9.900/yr | Tarif- & Lead-Pipeline €2.950/mo, ERP Cluster €5.500/mo |

All 18 plan ids, amounts and deliverables are in [`docs/pricing-and-delivery.md`](docs/pricing-and-delivery.md). Buy self-serve at [https://getfeedrail.com/#pricing](https://getfeedrail.com/#pricing) or through `POST /api/checkout`. The storefront has no mandatory sales call: custom sources use `POST /api/async-spec` and receive a verified 50-row proof within 24 hours. Every plan includes the 99.5% broken-parser SLA and the 7-day proof guarantee.

## Frequently asked questions

### Does the FeedRail API need a key or account?

No. `/health`, `/api/metrics`, `/api/plans`, `/api/samples/proptech`, `/api/samples/freight` and `/api/samples/dach` are keyless and need no signup. Sample requests return signed download links, and paid managed feeds are provisioned after checkout for API key, webhook, S3, CSV or warehouse delivery.

### How many rows does a live sample return?

`limit` accepts 1 to 50 rows and defaults to 10. No key is needed for JSON or CSV. The response envelope includes live totals such as `total_listings`, `total_carriers`, `new_authorities`, `feeds_active`, `coverage` and `updated_at`.

### What fields are in a FeedRail FMCSA carrier row?

`dot_number`, `legal_name`, `dba_name`, `phy_city`, `phy_state`, `phy_zip`, `phone`, `email_address`, `company_officer`, `power_units`, `total_drivers`, `fleet_tier`, `operation_class`, `cargo_json`, `add_date` and `is_new_authority`. Records come from the public US DOT FMCSA Company Census dataset.

### What fields are in a FeedRail PropTech listing row?

`source`, `kind`, `address`, `city`, `region`, `postal_code`, `country`, `price`, `currency`, `price_period`, `beds`, `baths`, `area`, `area_unit`, `property_type`, `listed_at` and `url`. Fields the portal does not publish are `null`, for example `listed_at` or `postal_code`.

### What fields are in a FeedRail DACH row?

`feed_type`, `portal`, `sku_or_ean`, `category`, `title`, `best_price_eur`, `prev_price_eur`, `delta_pct`, `merchants_count`, `in_stock`, `url` and `captured_at`. Rows cover e-commerce price monitoring, auto dealer inventory, insurance tariff quotes and DACH real estate.

### How much does FeedRail cost?

PropTech starts at $990/mo ($9,900/yr), US Freight starts at $750/mo ($7,500/yr) and DACH starts at €990/mo (€9.900/yr). Annual prepay equals 10 monthly payments, which is 2 months free. Higher tiers are listed in [`docs/pricing-and-delivery.md`](docs/pricing-and-delivery.md) and at [https://getfeedrail.com/#pricing](https://getfeedrail.com/#pricing).

### How do I validate FeedRail rows and examples?

Load `schemas/<vertical>-row.schema.json` with any JSON Schema draft 2020-12 validator. Run `python3 scripts/validate.py` to check all examples, schemas, the OpenAPI definition, the Postman collection and the docs offline. Add `--live` to compare with `https://getfeedrail.com`.

### Where are the Postman and OpenAPI files?

`postman/FeedRail.postman_collection.json` is a Postman Collection v2.1 ready to import. The public workspace is at [https://www.postman.com/benthepythondev0-49426/workspace/feedrail-b2b-data-feeds/overview](https://www.postman.com/benthepythondev0-49426/workspace/feedrail-b2b-data-feeds/overview). The OpenAPI 3.1 definition is in `openapi/feedrail.openapi.json` and `openapi/feedrail.openapi.yaml`.

### Are there GitHub Action or sample dataset companions?

Yes. [`feedrail-workflow`](https://github.com/benthepythondev00/feedrail-workflow) packages a GitHub Action and Windmill script for scheduled pulls with 30-day dedupe. [`feedrail-public-sample-datasets`](https://github.com/benthepythondev00/feedrail-public-sample-datasets) publishes a 50-row CC0 FMCSA new-carrier snapshot with a Frictionless data package.

## Validation and tests

```bash
python3 scripts/validate.py --live
python3 scripts/build_postman.py --check
python3 scripts/build_openapi_yaml.py --check
python3 -m unittest discover -s tests -p "test_*.py" -v
npx @redocly/cli lint openapi/feedrail.openapi.yaml
```

The Redocly command passes with 0 errors and 0 warnings using the repository `redocly.yaml` (the recommended ruleset with `operation-4xx-response` disabled for the read-only discovery endpoints, which have no 4xx branch). `scripts/validate.py` uses only the Python standard library. `scripts/build_openapi_yaml.py` needs PyYAML, which the CI workflow installs. The runtime client has no third-party dependencies.

## Data rights and attribution

- PropTech and DACH rows are public factual market data from publicly reachable portals. Private-seller contact details, emails and phone numbers are not included in PropTech rows.
- Freight rows are regulatory business-entity filings from the public US DOT FMCSA Company Census dataset. FeedRail is not affiliated with FMCSA or the US Department of Transportation, and records should be verified against FMCSA before contract or safety decisions.
- You are responsible for using records in compliance with applicable privacy, licensing and outreach laws (for example TCPA and CAN-SPAM for Freight contacts). See the FeedRail [Terms](https://getfeedrail.com/terms) and [Privacy Policy](https://getfeedrail.com/privacy).
- Product, live samples and self-serve checkout: [https://getfeedrail.com](https://getfeedrail.com) and [https://getfeedrail.com/#pricing](https://getfeedrail.com/#pricing).
- Side-by-side comparison: [https://getfeedrail.com/compare](https://getfeedrail.com/compare).
- Contact: ben@listingrail.com.

## License

MIT for the code, schemas, OpenAPI definition, Postman collection and documentation in this repository. API access and data remain subject to the FeedRail [Terms of Service](https://getfeedrail.com/terms). The OpenAPI definition is contributed to the APIs.guru OpenAPI Directory under CC0 1.0.

Related repositories: [FeedRail workflow](https://github.com/benthepythondev00/feedrail-workflow), [FeedRail public sample datasets](https://github.com/benthepythondev00/feedrail-public-sample-datasets).
