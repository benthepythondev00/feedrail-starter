#!/usr/bin/env python3
"""Generate postman/FeedRail.postman_collection.json from openapi/feedrail.openapi.json.

Uses only the Python standard library and writes deterministic output:

    python3 scripts/build_postman.py
    python3 scripts/build_postman.py --check
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = ROOT / "openapi" / "feedrail.openapi.json"
OUT = ROOT / "postman" / "FeedRail.postman_collection.json"

FOLDER_ORDER = ["Discovery", "Samples", "Intake", "Checkout"]

PATH_EXAMPLES = {
    "vertical": "freight",
    "token": "replace-with-sample-token",
}

QUERY_VALUES = {
    "limit": ("5", False),
    "format": ("json", False),
    "filter": ("", True),
    "segment": ("insurance", True),
    "session_id": ("", True),
    "vertical": ("freight", True),
}

BODY_EXAMPLES = {
    "requestSample": {
        "email": "buyer@example.com",
        "company": "Acme Realty",
        "vertical": "freight",
        "buyer_role": "insurance",
        "filter_query": "TX",
    },
    "submitAsyncSpec": {
        "email": "buyer@example.com",
        "company": "Acme Realty",
        "vertical": "custom",
        "target_urls": "https://example.com/listings, https://example.org/catalog",
        "fields_needed": "title, price, city, url",
        "destination": "s3",
        "cadence": "daily",
        "preferred_channel": "async_sample",
    },
    "createCheckout": {
        "plan_id": "freight_feed_monthly",
        "email": "buyer@example.com",
        "company": "Acme Realty",
        "utm_source": "github",
        "utm_campaign": "feedrail-starter",
    },
}

TESTS = {
    "getHealth": [
        'pm.test("HTTP 200 and ok true", function () {',
        "  pm.response.to.have.status(200);",
        "  pm.expect(pm.response.json().ok).to.eql(true);",
        "});",
    ],
    "getMetrics": [
        'pm.test("HTTP 200 with live counts", function () {',
        "  pm.response.to.have.status(200);",
        "  const body = pm.response.json();",
        '  pm.expect(body.proptech_listings).to.be.a("number");',
        '  pm.expect(body.freight_carriers).to.be.a("number");',
        "});",
    ],
    "getPlans": [
        'pm.test("HTTP 200 with plans", function () {',
        "  pm.response.to.have.status(200);",
        "  const body = pm.response.json();",
        '  pm.expect(body.plans).to.be.an("array");',
        "});",
    ],
    "getSamples": [
        'pm.test("HTTP 200 sample or documented 404", function () {',
        "  pm.expect([200, 404]).to.include(pm.response.code);",
        '  if (pm.response.code === 200 && (pm.response.headers.get("Content-Type") || "").includes("json")) {',
        "    pm.expect(pm.response.json().rows).to.be.an(\"array\");",
        "  }",
        "});",
    ],
    "requestSample": [
        'pm.test("HTTP 200 sample links or documented 422", function () {',
        "  pm.expect([200, 422]).to.include(pm.response.code);",
        "  if (pm.response.code === 200) { pm.expect(pm.response.json().ok).to.eql(true); }",
        "});",
    ],
    "downloadSample": [
        'pm.test("HTTP 200 download or documented 404", function () {',
        "  pm.expect([200, 404]).to.include(pm.response.code);",
        "});",
    ],
    "submitAsyncSpec": [
        'pm.test("HTTP 200 spec id or documented 422", function () {',
        "  pm.expect([200, 422]).to.include(pm.response.code);",
        '  if (pm.response.code === 200) { pm.expect(pm.response.json().spec_id).to.be.a("string"); }',
        "});",
    ],
    "createCheckout": [
        'pm.test("HTTP 200 checkout URL or documented error", function () {',
        "  pm.expect([200, 400, 422, 503]).to.include(pm.response.code);",
        '  if (pm.response.code === 200) { pm.expect(pm.response.json().checkout_url).to.be.a("string"); }',
        "});",
    ],
}


def iter_operations(spec: dict):
    for path, path_item in spec.get("paths", {}).items():
        for method, operation in path_item.items():
            if method.lower() in {"get", "post", "put", "patch", "delete"} and isinstance(operation, dict):
                yield method.upper(), path, operation


def path_segments(path: str) -> list:
    return [part for part in path.strip("/").split("/") if part]


def segment_value(part: str) -> str:
    if part.startswith("{") and part.endswith("}"):
        return "{{" + part[1:-1] + "}}"
    return part


def build_request(method: str, path: str, operation: dict) -> dict:
    segments = [segment_value(part) for part in path_segments(path)]
    params = operation.get("parameters", [])
    query = []
    enabled_query = []
    for param in params:
        if param.get("in") != "query":
            continue
        name = param["name"]
        default = (param.get("schema") or {}).get("default")
        if name in QUERY_VALUES:
            value, disabled = QUERY_VALUES[name]
        elif default is not None:
            value, disabled = str(default), False
        else:
            value, disabled = "", True
        query.append({"key": name, "value": value, "description": param.get("description", ""), "disabled": disabled})
        if not disabled:
            enabled_query.append((name, value))
    raw = "{{baseUrl}}/" + "/".join(segments)
    if enabled_query:
        from urllib.parse import urlencode
        raw += "?" + urlencode(enabled_query)
    request = {
        "method": method,
        "header": [],
        "url": {
            "raw": raw,
            "host": ["{{baseUrl}}"],
            "path": segments,
        },
        "description": operation.get("description", ""),
        "auth": {"type": "noauth"},
    }
    if query:
        request["url"]["query"] = query
    if method == "POST":
        body = BODY_EXAMPLES.get(operation.get("operationId"), {})
        request["header"] = [{"key": "Content-Type", "value": "application/json"}]
        request["body"] = {"mode": "raw", "raw": json.dumps(body, indent=2), "options": {"raw": {"language": "json"}}}
    tests = TESTS.get(operation.get("operationId"))
    if tests:
        request["event"] = [{"listen": "test", "script": {"type": "text/javascript", "exec": tests}}]
    return request


def build_collection() -> dict:
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    folders = {name: [] for name in FOLDER_ORDER}
    for method, path, operation in iter_operations(spec):
        folder = (operation.get("tags") or ["Discovery"])[0]
        folders.setdefault(folder, []).append({
            "name": f"{operation.get('summary', operation.get('operationId', path))} ({method} {path})",
            "request": build_request(method, path, operation),
        })
    items = [{"name": folder, "item": folders[folder]} for folder in FOLDER_ORDER if folders.get(folder)]
    for folder, entries in folders.items():
        if folder not in FOLDER_ORDER and entries:
            items.append({"name": folder, "item": entries})
    return {
        "info": {
            "_postman_id": "f4e1d2c3-7a8b-4c5d-9e0f-1a2b3c4d5e6f",
            "name": "FeedRail B2B Data Feeds API",
            "description": (
                "Keyless requests for the FeedRail B2B Data Feeds API (PropTech listings, US FMCSA carriers, "
                "DACH price and inventory rows, plans, sample requests, async specs and Stripe Checkout). "
                "Set baseUrl (default https://getfeedrail.com), vertical (default freight) and token for sample downloads. "
                "Docs, OpenAPI and schemas: https://github.com/benthepythondev00/feedrail-starter . "
                "Product and self-serve plans: https://getfeedrail.com ."
            ),
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
        },
        "variable": [
            {"key": "baseUrl", "value": "https://getfeedrail.com", "type": "string"},
            {"key": "vertical", "value": "freight", "type": "string"},
            {"key": "token", "value": "replace-with-sample-token", "type": "string"},
        ],
        "item": items,
    }


def serialize(collection: dict) -> str:
    return json.dumps(collection, indent=2, ensure_ascii=False) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail when the committed collection is stale")
    args = parser.parse_args()
    rendered = serialize(build_collection())
    if args.check:
        if not OUT.is_file() or OUT.read_text(encoding="utf-8") != rendered:
            print("postman/FeedRail.postman_collection.json is stale; run python3 scripts/build_postman.py", file=sys.stderr)
            return 1
        print("postman/FeedRail.postman_collection.json is current")
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(rendered, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
