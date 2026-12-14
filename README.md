# FeedRail starter client

Free sample data and a tiny no-dependency client for [FeedRail](https://getfeedrail.com) managed B2B data feeds: PropTech listings, US FMCSA freight carriers, and DACH price/inventory feeds.

Live samples need no key and no signup:

- PropTech JSON: https://getfeedrail.com/api/samples/proptech (add `?format=csv` for CSV)
- Freight JSON: https://getfeedrail.com/api/samples/freight?state=TX (filters: `state`, `segment=insurance|factoring`, `limit`)
- DACH JSON: https://getfeedrail.com/api/samples/dach

## Quick start

```python
from feedrail_client import get_sample

rows = get_sample("freight", state="TX", limit=25)
for row in rows:
    print(row["dot_number"], row["legal_name"], row["phy_state"])
```

Or with curl:

```bash
curl "https://getfeedrail.com/api/samples/proptech?limit=10"
curl "https://getfeedrail.com/api/samples/freight?format=csv&limit=25"
```

## Schemas

`schemas/sample-response.schema.json` describes the sample API envelope and the main row fields for each vertical. Production feeds use the same field names, delivered to your webhook, S3 bucket, warehouse, or CRM on your cadence.

## Pricing and comparison

Managed plans start at $750/mo (freight), $990/mo (PropTech) and €990/mo (DACH), monthly or annual (2 months free), self-serve via Stripe. Honest side-by-side numbers against Bright Data datasets, CarrierOk, Daily DOT Data, BatchData and HelloData: https://getfeedrail.com/compare

Custom sources: send the URLs and fields you need and get a verified 50-row proof within 24 hours, no sales call: https://getfeedrail.com/#spec

## License

MIT for the code and schemas in this repo. Sample rows are public-record and portal listing data returned by the live API; production data is under your FeedRail plan terms.
