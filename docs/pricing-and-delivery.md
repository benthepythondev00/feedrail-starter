# Pricing and delivery

Prices and plan ids come from the canonical `GET https://getfeedrail.com/api/plans` response. The live card on https://getfeedrail.com/#pricing is the checkout source of truth, and the Stripe line items use the same names, amounts and intervals as this table.

Checked against the live API on 2026-12-19. Every annual plan equals 10 monthly payments (2 months free).

## PropTech and global rental data

| Plan id | Display | Interval | Plan name | Deliverable |
| --- | --- | --- | --- | --- |
| `proptech_feed_monthly` | $990/mo | month | FeedRail PropTech - Managed Feed (Monthly) | Daily/hourly cleaned feed from up to 3 portals (Zumper, Apartments.com, Rightmove, Craigslist, Idealista, Bayut) via API, Webhook, S3 or CSV + 99.5% broken-parser SLA. |
| `proptech_feed_annual` | $9,900/yr | year | FeedRail PropTech - Managed Feed (Annual · 2 Months Free) | Annual prepaid Managed Feed (2 months free) - up to 3 portals, daily/hourly sync, 99.5% SLA, automatic Stripe invoice. |
| `proptech_pipeline_monthly` | $2,950/mo | month | FeedRail PropTech - Dedicated Pipeline (Monthly) | Up to 8 global portals + custom schema + price-drop/rent-change diff webhooks + AI enrichment + 24h parser repair SLA + 7-day proof guarantee. |
| `proptech_pipeline_annual` | $29,500/yr | year | FeedRail PropTech - Dedicated Pipeline (Annual · 2 Months Free) | Annual prepaid Dedicated PropTech Pipeline (2 months free) - up to 8 portals, diff webhooks, 24h SLA. |
| `proptech_cluster_monthly` | $5,500/mo | month | FeedRail PropTech - Enterprise Cluster (Monthly) | Unlimited portals, dedicated proxy pool, direct Snowflake/Postgres/CRM sync, custom extraction rules, async Slack/ticket SLA. |
| `proptech_cluster_annual` | $55,000/yr | year | FeedRail PropTech - Enterprise Cluster (Annual · 2 Months Free) | Annual prepaid Enterprise PropTech Cluster (2 months free). |

## US Freight and FMCSA carrier data

| Plan id | Display | Interval | Plan name | Deliverable |
| --- | --- | --- | --- | --- |
| `freight_feed_monthly` | $750/mo | month | FeedRail Freight - Daily FMCSA Authority Feed (Monthly) | Daily new US DOT/MC authorities, fleet size, cargo types, officer contact & phone via clean CSV, JSON API, or HubSpot/CRM webhook. |
| `freight_feed_annual` | $7,500/yr | year | FeedRail Freight - Daily FMCSA Authority Feed (Annual · 2 Months Free) | Annual prepaid Daily FMCSA Feed (2 months free) + automatic Stripe invoice. |
| `freight_pipeline_monthly` | $2,950/mo | month | FeedRail Freight - Enriched Carrier Pipeline (Monthly) | Daily FMCSA authorities + insurance renewal triggers + verified email/phone enrichment + direct CRM/dialer auto-routing + 7-day proof guarantee. |
| `freight_pipeline_annual` | $29,500/yr | year | FeedRail Freight - Enriched Carrier Pipeline (Annual · 2 Months Free) | Annual prepaid Enriched Carrier Pipeline (2 months free). |
| `freight_enterprise_monthly` | $4,950/mo | month | FeedRail Freight - Multi-Branch Custom Pipeline (Monthly) | Multi-branch producer territory routing, custom underwriting/quoting webhooks, dedicated enrichment & 24h SLA. |
| `freight_enterprise_annual` | $49,500/yr | year | FeedRail Freight - Multi-Branch Custom Pipeline (Annual · 2 Months Free) | Annual prepaid Multi-Branch Freight Pipeline (2 months free). |

## DACH price, inventory and quote data

| Plan id | Display | Interval | Plan name | Deliverable |
| --- | --- | --- | --- | --- |
| `dach_feed_monthly` | €990/mo | month | FeedRail DACH - Managed Preis- & Markt-Feed (Monatlich) | Taegliche/stuendliche DACH Preis-, Bestands- oder Inserats-Feeds (Idealo, Geizhals, Mobile.de, Kleinanzeigen, ImmoScout) per JSON/CSV/Webhook inkl. 99,5% Parser-SLA. |
| `dach_feed_annual` | €9.900/yr | year | FeedRail DACH - Managed Feed (Jaehrlich · 2 Monate gratis) | Jaehrliche Vorauszahlung (2 Monate gratis) inkl. EU-konformer Stripe-Rechnung. |
| `dach_pipeline_monthly` | €2.950/mo | month | FeedRail DACH - Automatisierte Tarif- & Lead-Pipeline (Monatlich) | Automatische Tarifrechner-Abfragen, Preis-Alerts, Zapier/CRM-Sync & DOCX/PDF-Angebotserzeugung mit 24h SLA und 7-Tage-Funktionsgarantie. |
| `dach_pipeline_annual` | €29.500/yr | year | FeedRail DACH - Tarif- & Lead-Pipeline (Jaehrlich · 2 Monate gratis) | Jaehrliche Vorauszahlung DACH Pipeline (2 Monate gratis). |
| `dach_enterprise_monthly` | €5.500/mo | month | FeedRail DACH - Dedicated ERP & Daten-Cluster (Monatlich) | Unbegrenzte Portale, ERP-/Lager- & CRM-Integration, dedizierte Proxys und garantierte Betriebsueberwachung. |
| `dach_enterprise_annual` | €55.000/yr | year | FeedRail DACH - Dedicated Cluster (Jaehrlich · 2 Monate gratis) | Jaehrliche Vorauszahlung Dedicated DACH Cluster (2 Monate gratis). |

## How billing works

- Checkout is self-serve through `POST https://getfeedrail.com/api/checkout` with a `plan_id` from `GET /api/plans`. The response returns a Stripe Checkout Session URL (`checkout_url`) and a `client_reference_id` for attribution. No charge occurs until the buyer pays on Stripe.
- Monthly and annual variants share one Stripe subscription per order. Annual prepay costs 10 monthly payments and gives 12 months (2 months free).
- The storefront has no mandatory sales calls. Custom sources use `POST /api/async-spec`: send target portals and fields, and get a verified 50-row sample CSV or JSON plus a fixed-price activation link within 24 hours on the `async_sample` channel.
- Every plan includes the 99.5% broken-parser SLA and 7-day proof guarantee stated on the live site.
- All amounts in `GET /api/plans` are in the smallest currency unit per interval: `unit_amount` 99000 in `usd` or `eur` is 990.00 per interval.

## Delivery options

Paid managed feeds are provisioned after checkout in the delivery format chosen by the buyer:

- REST or JSON API key with scheduled pulls
- Webhook push to a buyer HTTPS endpoint, including change and diff webhooks on higher tiers
- Amazon S3 bucket or warehouse sync such as Snowflake or Postgres
- Daily or hourly CSV or JSON files by email or download URL

The keyless `/api/samples/{vertical}` endpoints mirror the production row field names, so a buyer can build and validate an import before checkout.

## Live links

- Canonical plan API: https://getfeedrail.com/api/plans
- Storefront plans: https://getfeedrail.com/#pricing
- PropTech feed: https://getfeedrail.com/proptech
- Freight feed: https://getfeedrail.com/freight
- DACH feed: https://getfeedrail.com/dach
- Competitor comparison: https://getfeedrail.com/compare
- Terms: https://getfeedrail.com/terms
