"""FeedRail B2B data feed starter client and CLI. Python 3.9+, standard library only.

Free sample endpoints need no API key and no signup:

    from feedrail_client import get_sample

    rows = get_sample("freight", state="TX", limit=25)
    for row in rows:
        print(row["dot_number"], row["legal_name"], row["phy_state"])

Command line:

    python3 feedrail_client.py metrics
    python3 feedrail_client.py plans --vertical freight
    python3 feedrail_client.py samples --vertical proptech --limit 5 --format csv
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = "https://getfeedrail.com"
VERTICALS = ("proptech", "freight", "dach")
USER_AGENT = "feedrail-starter/1.1 (+https://github.com/benthepythondev00/feedrail-starter)"


class FeedRailError(Exception):
    """Raised when the API returns a non-2xx response."""

    def __init__(self, status: int, detail: str):
        self.status = status
        self.detail = detail
        super().__init__(f"HTTP {status}: {detail}")


class FeedRailClient:
    """Small standard-library client for the public FeedRail API."""

    def __init__(self, base_url: str = BASE_URL, timeout: int = 30, user_agent: str = USER_AGENT):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.user_agent = user_agent

    def _request(self, method: str, path: str, params=None, body=None, raw: bool = False):
        query = {k: v for k, v in (params or {}).items() if v not in (None, "")}
        url = self.base_url + path
        if query:
            url += "?" + urllib.parse.urlencode(query)
        data = None
        headers = {"Accept": "text/csv" if raw else "application/json", "User-Agent": self.user_agent}
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                payload = response.read().decode("utf-8")
                return payload if raw else json.loads(payload)
        except urllib.error.HTTPError as exc:
            raw_body = exc.read().decode("utf-8", "replace")
            try:
                parsed = json.loads(raw_body)
                detail = parsed.get("detail", parsed)
                if not isinstance(detail, str):
                    detail = json.dumps(detail)
            except ValueError:
                detail = raw_body[:300]
            raise FeedRailError(exc.code, detail) from None

    def health(self) -> dict:
        return self._request("GET", "/health")

    def metrics(self) -> dict:
        return self._request("GET", "/api/metrics")

    def plans(self, vertical: str = "") -> list:
        if vertical and vertical not in VERTICALS:
            raise ValueError(f"unknown vertical: {vertical!r} (expected one of {VERTICALS})")
        return self._request("GET", "/api/plans", params={"vertical": vertical}).get("plans", [])

    def sample(self, vertical: str, limit: int = 10, filter: str = "", segment: str = "", session_id: str = "") -> dict:
        if vertical not in VERTICALS:
            raise ValueError(f"unknown vertical: {vertical!r} (expected one of {VERTICALS})")
        params = {"limit": limit, "filter": filter, "segment": segment, "session_id": session_id}
        return self._request("GET", f"/api/samples/{vertical}", params=params)

    def rows(self, vertical: str, limit: int = 25, filter: str = "", segment: str = "", **legacy) -> list:
        if not filter:
            for alias in ("state", "portal", "feed_type"):
                if legacy.get(alias):
                    filter = str(legacy[alias])
                    break
        return self.sample(vertical, limit=limit, filter=filter, segment=segment).get("rows", [])

    def sample_csv(self, vertical: str, limit: int = 10, filter: str = "", segment: str = "") -> str:
        if vertical not in VERTICALS:
            raise ValueError(f"unknown vertical: {vertical!r} (expected one of {VERTICALS})")
        params = {"limit": limit, "filter": filter, "segment": segment, "format": "csv"}
        return self._request("GET", f"/api/samples/{vertical}", params=params, raw=True)

    def download(self, token: str, format: str = "csv"):
        if format not in ("csv", "json"):
            raise ValueError(f"unknown format: {format!r} (expected csv or json)")
        safe_token = urllib.parse.quote(token, safe="")
        return self._request("GET", f"/api/download/{safe_token}", params={"format": format}, raw=(format == "csv"))

    def request_sample(self, email: str, vertical: str, company: str = "", buyer_role: str = "", filter_query: str = "", **attribution) -> dict:
        if vertical not in VERTICALS:
            raise ValueError(f"unknown vertical: {vertical!r} (expected one of {VERTICALS})")
        body = {"email": email, "vertical": vertical, "company": company, "buyer_role": buyer_role, "filter_query": filter_query}
        for key in ("gclid", "wbraid", "gbraid", "utm_source", "utm_medium", "utm_campaign", "session_id"):
            if attribution.get(key):
                body[key] = attribution[key]
        return self._request("POST", "/api/sample-request", body=body)

    def submit_spec(self, email: str, vertical: str, target_urls: str, **kwargs) -> dict:
        if vertical not in ("proptech", "freight", "dach", "custom"):
            raise ValueError(f"unknown vertical: {vertical!r}")
        body = {"email": email, "vertical": vertical, "target_urls": target_urls}
        for key, value in kwargs.items():
            if value not in (None, ""):
                body[key] = value
        return self._request("POST", "/api/async-spec", body=body)

    def create_checkout(self, plan_id: str, email: str = "", company: str = "", spec_notes: str = "", **attribution) -> dict:
        if not plan_id:
            raise ValueError("plan_id is required")
        body = {"plan_id": plan_id, "email": email, "company": company, "spec_notes": spec_notes}
        for key in ("gclid", "wbraid", "gbraid", "utm_source", "utm_medium", "utm_campaign", "session_id"):
            if attribution.get(key):
                body[key] = attribution[key]
        return self._request("POST", "/api/checkout", body=body)


def get_sample(vertical: str, limit: int = 25, base_url: str = BASE_URL, **params) -> list:
    """Return sample rows for a vertical. Legacy aliases state, portal and feed_type map to filter."""
    filter_value = str(params.pop("filter", "") or "")
    segment = str(params.pop("segment", "") or "")
    for alias in ("state", "portal", "feed_type"):
        value = params.pop(alias, None)
        if value and not filter_value:
            filter_value = str(value)
    return FeedRailClient(base_url=base_url).rows(vertical, limit=limit, filter=filter_value, segment=segment)


def get_sample_csv(vertical: str, limit: int = 25, base_url: str = BASE_URL, **params) -> str:
    """Return sample rows as CSV text, or an empty string when no rows match."""
    rows = get_sample(vertical, limit=limit, base_url=base_url, **params)
    if not rows:
        return ""
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()), extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="feedrail", description="FeedRail B2B data feed client and CLI. Sample endpoints need no API key.")
    parser.add_argument("--base-url", default=os.environ.get("FEEDRAIL_BASE_URL", BASE_URL), help="API base URL (default %(default)s)")
    parser.add_argument("--timeout", type=int, default=30, help="HTTP timeout in seconds (default 30)")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("health", help="Check API health")
    sub.add_parser("metrics", help="Print live feed metrics")

    plans = sub.add_parser("plans", help="List canonical plans and prices")
    plans.add_argument("--vertical", choices=VERTICALS, default="")

    samples = sub.add_parser("samples", help="Fetch keyless live sample rows")
    samples.add_argument("--vertical", choices=VERTICALS, required=True)
    samples.add_argument("--limit", type=int, default=10)
    samples.add_argument("--filter", default="", help="Portal, country, city, US state, feed_type or portal")
    samples.add_argument("--segment", choices=("insurance", "factoring"), default="")
    samples.add_argument("--format", choices=("json", "csv"), default="json")
    samples.add_argument("--output", "-o", default="", help="Write output to this file")

    req = sub.add_parser("sample-request", help="Request emailed sample links")
    req.add_argument("--email", required=True)
    req.add_argument("--vertical", choices=VERTICALS, required=True)
    req.add_argument("--company", default="")
    req.add_argument("--role", default="")
    req.add_argument("--filter", default="")
    req.add_argument("--dry-run", action="store_true")

    spec = sub.add_parser("spec", help="Submit an async custom feed spec")
    spec.add_argument("--email", required=True)
    spec.add_argument("--vertical", choices=("proptech", "freight", "dach", "custom"), required=True)
    spec.add_argument("--target-urls", required=True)
    spec.add_argument("--fields", default="")
    spec.add_argument("--destination", default="webhook")
    spec.add_argument("--cadence", default="daily")
    spec.add_argument("--channel", default="async_sample")
    spec.add_argument("--dry-run", action="store_true")

    checkout = sub.add_parser("checkout", help="Create a Stripe Checkout Session")
    checkout.add_argument("--plan-id", required=True)
    checkout.add_argument("--email", default="")
    checkout.add_argument("--company", default="")
    checkout.add_argument("--notes", default="")
    checkout.add_argument("--dry-run", action="store_true")
    return parser


def _emit(value, output: str = "") -> int:
    text = value if isinstance(value, str) else json.dumps(value, indent=2, ensure_ascii=False) + "\n"
    if output:
        with open(output, "w", encoding="utf-8") as handle:
            handle.write(text)
        print(output, file=sys.stderr)
    else:
        sys.stdout.write(text)
        if not text.endswith("\n"):
            sys.stdout.write("\n")
    return 0


def main(argv=None) -> int:
    args = _build_parser().parse_args(argv)
    client = FeedRailClient(base_url=args.base_url, timeout=args.timeout)
    try:
        if args.command == "health":
            return _emit(client.health())
        if args.command == "metrics":
            return _emit(client.metrics())
        if args.command == "plans":
            return _emit({"plans": client.plans(vertical=args.vertical)})
        if args.command == "samples":
            if args.format == "csv":
                return _emit(client.sample_csv(args.vertical, limit=args.limit, filter=args.filter, segment=args.segment), args.output)
            data = client.sample(args.vertical, limit=args.limit, filter=args.filter, segment=args.segment)
            return _emit(data, args.output)
        if args.command == "sample-request":
            body = {"email": args.email, "vertical": args.vertical, "company": args.company, "buyer_role": args.role, "filter_query": args.filter}
            if args.dry_run:
                return _emit({"method": "POST", "url": client.base_url + "/api/sample-request", "body": body})
            return _emit(client.request_sample(args.email, args.vertical, company=args.company, buyer_role=args.role, filter_query=args.filter))
        if args.command == "spec":
            body = {"email": args.email, "vertical": args.vertical, "target_urls": args.target_urls, "fields_needed": args.fields, "destination": args.destination, "cadence": args.cadence, "preferred_channel": args.channel}
            sanitized = {k: v for k, v in body.items() if v not in (None, "")}
            if args.dry_run:
                return _emit({"method": "POST", "url": client.base_url + "/api/async-spec", "body": sanitized})
            return _emit(client.submit_spec(args.email, args.vertical, args.target_urls, fields_needed=args.fields, destination=args.destination, cadence=args.cadence, preferred_channel=args.channel))
        if args.command == "checkout":
            body = {"plan_id": args.plan_id, "email": args.email, "company": args.company, "spec_notes": args.notes}
            sanitized = {k: v for k, v in body.items() if v not in (None, "")}
            if args.dry_run:
                return _emit({"method": "POST", "url": client.base_url + "/api/checkout", "body": sanitized})
            return _emit(client.create_checkout(args.plan_id, email=args.email, company=args.company, spec_notes=args.notes))
    except FeedRailError as exc:
        print(f"FeedRail error: {exc}", file=sys.stderr)
        return 1
    except (ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
