# FeedRail field reference

Every free sample and paid managed feed row follows the schemas in `schemas/`. This page lists every field, its type and when it is null. Sample captures from the live API are in `examples/`.

## Sample response envelopes

| Vertical | Endpoint | Envelope fields |
| --- | --- | --- |
| PropTech | `GET /api/samples/proptech` | `total_listings` (integer), `sources` (array of `{source, n}`), `rows` (array of PropTech rows) |
| Freight | `GET /api/samples/freight` | `total_carriers` (integer), `new_authorities` (integer), `rows` (array of Freight rows) |
| DACH | `GET /api/samples/dach` | `feeds_active` (integer), `coverage` (string), `updated_at` (ISO date-time), `rows` (array of DACH rows) |

`GET /api/download/{token}?format=json` returns `{vertical, count, rows}`. `format=csv` returns the same rows as UTF-8 CSV with the row field order below.

Limits: `limit` accepts 1 to 50 and defaults to 10. `filter` is a portal, country or city for PropTech, a two-letter US state for Freight, and a `feed_type` or portal for DACH. `segment` accepts `insurance` or `factoring` on Freight.

## PropTech row (`schemas/proptech-row.schema.json`)

Normalized from public sale and rental listing pages. Private-seller contact details are not part of the row.

| Field | Type | Null | Description |
| --- | --- | --- | --- |
| `source` | string | no | Portal source key such as `idealista`, `rightmove` or `zumper`. |
| `kind` | string | no | `sale` or `rent`. |
| `address` | string | yes | Public listing address or building description when the portal publishes one. |
| `city` | string | no | City or locality. |
| `region` | string | yes | Region, state or province when published. |
| `postal_code` | string | yes | Postal code when published. |
| `country` | string | no | ISO 3166-1 alpha-2 country code. |
| `price` | number | no | Asking price or rent in the listing currency. |
| `currency` | string | no | ISO 4217 currency code. |
| `price_period` | string | yes | `month` or `year` for rent; null for sale prices and when the portal omits it. |
| `beds` | number | yes | Bedroom count when published. |
| `baths` | number | yes | Bathroom count when published. |
| `area` | number | yes | Floor area in `area_unit` when published. |
| `area_unit` | string | yes | `sqm` or `sqft` when published. |
| `property_type` | string | yes | Portal property type label. |
| `listed_at` | string | yes | ISO date-time when the portal exposes a publish time. |
| `url` | string | no | Canonical public listing URL. |

## Freight row (`schemas/freight-row.schema.json`)

Built from the official US DOT FMCSA Company Census public dataset. The row is a regulatory business filing, not a safety score. Verify records against FMCSA before contract or safety decisions.

| Field | Type | Null | Description |
| --- | --- | --- | --- |
| `dot_number` | string | no | USDOT number as digits. |
| `legal_name` | string | no | Carrier legal name. |
| `dba_name` | string | yes | Doing-business-as name, empty when none is filed. |
| `phy_city` | string | yes | Physical city. |
| `phy_state` | string | no | Two-letter US state code. |
| `phy_zip` | string | yes | Physical ZIP code. |
| `phone` | string | yes | Business phone on file with FMCSA. |
| `email_address` | string | yes | Business email on file with FMCSA. |
| `company_officer` | string | yes | Company officer name on file with FMCSA. |
| `power_units` | integer | no | Fleet power units reported to FMCSA. |
| `total_drivers` | integer | no | Total drivers reported to FMCSA. |
| `fleet_tier` | string | no | Derived fleet bucket such as `small_fleet`. |
| `operation_class` | string | no | Operating class such as `FOR HIRE` or `PRIVATE PROPERTY`. |
| `cargo_json` | string | no | JSON-encoded string array of cargo classes. |
| `add_date` | string | no | Authority add date in `YYYY-MM-DD` format. |
| `is_new_authority` | integer | no | `1` for a newly authorized carrier, `0` otherwise. |

## DACH row (`schemas/dach-row.schema.json`)

Price, inventory and tariff rows from German, Austrian and Swiss public sources. No consumer personal data is included.

| Field | Type | Null | Description |
| --- | --- | --- | --- |
| `feed_type` | string | no | `ecommerce_price_monitor`, `auto_dealer_inventory`, `insurance_tariff_quote` or `real_estate_dach`. |
| `portal` | string | no | Source portal or feed label. |
| `sku_or_ean` | string | yes | SKU, EAN or source reference identifier. |
| `category` | string | no | Portal category label. |
| `title` | string | no | Product, vehicle, tariff or listing title. |
| `best_price_eur` | number | no | Current best price in EUR. |
| `prev_price_eur` | number | yes | Previous observed price in EUR when a prior capture exists. |
| `delta_pct` | number | yes | Percentage change from `prev_price_eur` to `best_price_eur`. |
| `merchants_count` | integer | no | Number of merchants or offers observed. |
| `in_stock` | boolean | no | Stock availability when the portal reports it. |
| `url` | string | no | Public source URL for the item. |
| `captured_at` | string | no | ISO date-time of the capture. |

## Request and response objects

| Schema | Used by |
| --- | --- |
| `schemas/sample-request.schema.json` | `POST /api/sample-request` request body |
| `schemas/sample-request-response.schema.json` | `POST /api/sample-request` response |
| `schemas/download-response.schema.json` | `GET /api/download/{token}?format=json` response |
| `schemas/async-spec-request.schema.json` | `POST /api/async-spec` request body |
| `schemas/async-spec-response.schema.json` | `POST /api/async-spec` response |
| `schemas/checkout-request.schema.json` | `POST /api/checkout` request body |
| `schemas/checkout-response.schema.json` | `POST /api/checkout` response |
| `schemas/plan.schema.json` | Plan rows in `GET /api/plans` |
| `schemas/plans-response.schema.json` | `GET /api/plans` response |
| `schemas/metrics.schema.json` | `GET /api/metrics` response |
| `schemas/health.schema.json` | `GET /health` response |
| `schemas/error.schema.json` | Non-2xx responses |

The OpenAPI document at `openapi/feedrail.openapi.json` (and its YAML twin at `openapi/feedrail.openapi.yaml`) is the authoritative description of parameters, status codes and response shapes.
