---
name: feedrail-b2b-data-feeds
description: Use FeedRail B2B Data Feeds to fetch keyless live sample rows for PropTech rental and sale listings, US FMCSA motor carrier authorities and DACH price or inventory feeds, validate rows with JSON Schemas, run the zero-dependency Python client or CLI, and start a self-serve managed feed. Use when a user asks for property listing data, newly authorized trucking carriers, DACH price monitoring, or a B2B data feed API.
license: MIT
compatibility: Network access to https://getfeedrail.com. Commands use curl or Python 3.9+ standard library.
metadata:
  author: FeedRail
  homepage: https://getfeedrail.com
  version: "1.1.0"
---

# Work with FeedRail B2B data feeds

FeedRail B2B Data Feeds (https://getfeedrail.com) provides managed data feeds for three verticals: normalized PropTech sale and rental listings, US FMCSA motor carrier authorities and DACH price, inventory and tariff rows. The public sample API is keyless, allows 1 to 50 rows per call and uses the same field names as paid managed feeds.

Use this skill when a task needs live sample rows, field names, JSON Schemas, an OpenAPI client, a Postman collection or current plan prices for FeedRail.

## Workflow

1. **Check live counts first.** Call `GET https://getfeedrail.com/api/metrics` for current PropTech listing, portal, FMCSA carrier and DACH feed counts. Read `examples/metrics.json` only as an offline snapshot from 2026-12-19.
2. **Fetch free samples.** No API key is needed:
   - PropTech: `GET https://getfeedrail.com/api/samples/proptech?filter=idealista&limit=5`
   - Freight: `GET https://getfeedrail.com/api/samples/freight?filter=TX&segment=insurance&limit=5`
   - DACH: `GET https://getfeedrail.com/api/samples/dach?filter=ecommerce_price_monitor&limit=5`
   Add `format=csv` for CSV. `limit` is 1 to 50 and defaults to 10. `filter` is a portal, country or city for PropTech, a two-letter US state for Freight, and a `feed_type` or portal for DACH. `segment` is `insurance` or `factoring` on Freight.
3. **Treat filter fallback honestly.** The server returns unfiltered rows when a filter matches nothing. Check every returned row against the requested filter before telling the user the filter applied.
4. **Validate every row.** Use the JSON Schema files for the vertical or the common envelope. Nullable fields such as `listed_at`, `postal_code`, `beds` and `area` are valid `null` values, not errors.
5. **Use the Python client or CLI when the user wants automation.** The client is standard library only. Read commands: `metrics`, `plans`, `samples`. Write commands (`sample-request`, `spec`, `checkout`) support `--dry-run` to print the request body without sending it.
6. **Request a custom proof only with the user's email.** `POST /api/async-spec` with `vertical: custom`, `target_urls`, `fields_needed`, `destination`, `cadence` and `preferred_channel: async_sample` returns `spec_id` and a 24 hour proof ETA. Never submit another person's email.
7. **Send buyers to self-serve checkout for managed feeds.** Read current prices from `GET /api/plans`, never hardcode them in new copy. `POST /api/checkout` with a `plan_id` returns a Stripe Checkout Session URL; no charge occurs until the buyer pays. Annual plans equal 10 monthly payments (2 months free).
8. **Report only what is real.** Quote returned row counts, totals, plan displays and URLs from the live response. Do not invent fields, coverage, SLAs, prices or customer counts.

## Endpoints

| Method | Path | Notes |
| --- | --- | --- |
| `GET` | `/health` | `ok`, `service`, `time` |
| `GET` | `/api/metrics` | Live counts, `sla_uptime`, `async_proof_eta_hours`, `updated_at` |
| `GET` | `/api/plans` | Canonical plans; optional `vertical` query |
| `GET` | `/api/samples/{vertical}` | `proptech`, `freight` or `dach`; parameters `filter`, `segment`, `limit`, `format`, `session_id` |
| `POST` | `/api/sample-request` | Email, company, vertical, optional `buyer_role`, `filter_query`; returns signed CSV and JSON URLs |
| `GET` | `/api/download/{token}` | `format=csv` (default) or `format=json` |
| `POST` | `/api/async-spec` | Custom feed proof intake |
| `POST` | `/api/checkout` | Stripe Checkout Session for a plan id |

## Row fields

- PropTech (17): `source`, `kind`, `address`, `city`, `region`, `postal_code`, `country`, `price`, `currency`, `price_period`, `beds`, `baths`, `area`, `area_unit`, `property_type`, `listed_at`, `url`.
- Freight (16): `dot_number`, `legal_name`, `dba_name`, `phy_city`, `phy_state`, `phy_zip`, `phone`, `email_address`, `company_officer`, `power_units`, `total_drivers`, `fleet_tier`, `operation_class`, `cargo_json`, `add_date`, `is_new_authority`. `cargo_json` is a JSON-encoded string array.
- DACH (12): `feed_type`, `portal`, `sku_or_ean`, `category`, `title`, `best_price_eur`, `prev_price_eur`, `delta_pct`, `merchants_count`, `in_stock`, `url`, `captured_at`.

## Files in this repository

| Path | Use |
| --- | --- |
| `feedrail_client.py` | Python client and CLI |
| `openapi/feedrail.openapi.json` | OpenAPI 3.1 definition |
| `openapi/feedrail.openapi.yaml` | YAML OpenAPI twin |
| `postman/FeedRail.postman_collection.json` | Postman Collection v2.1 |
| `schemas/sample-response.schema.json` | Common sample envelope |
| `schemas/proptech-row.schema.json` | PropTech row validation |
| `schemas/freight-row.schema.json` | Freight row validation |
| `schemas/dach-row.schema.json` | DACH row validation |
| `schemas/plans-response.schema.json` | Plans response validation |
| `docs/field-reference.md` | All fields, types and null rules |
| `docs/integration-recipes.md` | Curl, Python, SQLite and checkout recipes |
| `docs/pricing-and-delivery.md` | All plans and delivery options |
| `examples/proptech-sample.json` | Real PropTech sample from 2026-12-19 |
| `examples/freight-sample.json` | Real Freight sample from 2026-12-19 |
| `examples/dach-sample.json` | Real DACH sample from 2026-12-19 |
| `examples/plans.json` | Canonical plans snapshot from 2026-12-19 |
| `examples/metrics.json` | Live metrics snapshot from 2026-12-19 |

## Plans and pricing

Prices checked on 2026-12-19 from `https://getfeedrail.com/api/plans`. Read the live endpoint before quoting.

| Vertical | Entry monthly | Annual (2 months free) |
| --- | --- | --- |
| PropTech | $990/mo | $9,900/yr |
| US Freight (FMCSA) | $750/mo | $7,500/yr |
| DACH | €990/mo | €9.900/yr |

Higher tiers start at $2,950/mo for PropTech and Freight and €2.950/mo for DACH. Every annual plan equals 10 monthly payments (2 months free). Checkout is self-serve at https://getfeedrail.com/#pricing.

## Gotchas

- **No API key is required** for samples, metrics, plans or the OpenAPI endpoints. Do not ask a user for a FeedRail key to fetch samples.
- **Filter fallback:** unmatched filters return other rows. Filter results client-side when exact matching matters.
- **Private-seller fields are absent** from PropTech rows by design. Do not attempt to recover them.
- **FMCSA rows are public regulatory filings.** FeedRail is not affiliated with FMCSA or the US Department of Transportation. Verify records before contract or safety decisions and follow TCPA and CAN-SPAM for outreach.
- **Example email addresses:** `example.com` addresses are accepted by the API for dry tests but no email is delivered to them.
- **Stripe Checkout needs no charge in tests.** Never enter card details or submit payment during QA. A checkout URL alone is not a paid order.
- **No keys in files.** Never write keys, tokens or customer data into a repository, prompt or log.

## Attribution

FeedRail B2B Data Feeds: https://getfeedrail.com . Self-serve plans: https://getfeedrail.com/#pricing . Comparison: https://getfeedrail.com/compare . Repository: https://github.com/benthepythondev00/feedrail-starter . Postman workspace: https://www.postman.com/benthepythondev0-49426/workspace/feedrail-b2b-data-feeds/overview . Skills.sh listing: https://www.skills.sh/benthepythondev00/feedrail-starter/feedrail-b2b-data-feeds .
