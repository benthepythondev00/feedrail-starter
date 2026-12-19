#!/usr/bin/env python3
"""Validate the FeedRail starter schemas, examples, OpenAPI definition, Postman collection and metadata.

Uses only the Python standard library for the offline checks. Run from anywhere:

    python3 scripts/validate.py
    python3 scripts/validate.py --live --header "User-Agent: my-check/1.0"

The --live mode compares the committed examples and documentation against https://getfeedrail.com.
"""
from __future__ import annotations

import argparse
import csv
import json
import pathlib
import re
import sys
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
SCHEMAS = ROOT / "schemas"
EXAMPLES = ROOT / "examples"
OPENAPI_DIR = ROOT / "openapi"
POSTMAN = ROOT / "postman" / "FeedRail.postman_collection.json"
LIVE = "https://getfeedrail.com"
PUBLIC_REPO = "https://github.com/benthepythondev00/feedrail-starter"


def type_ok(value, expected: str) -> bool:
    if expected == "null":
        return value is None
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "string":
        return isinstance(value, str)
    if expected == "array":
        return isinstance(value, list)
    if expected == "object":
        return isinstance(value, dict)
    return True


def resolve_ref(ref: str, root_schema: dict, cache: dict):
    if ref.startswith("#/"):
        node = root_schema
        for part in ref[2:].split("/"):
            node = node[part.replace("~1", "/").replace("~0", "~")]
        return node, root_schema
    path = SCHEMAS / ref
    if ref not in cache:
        cache[ref] = json.loads(path.read_text(encoding="utf-8"))
    return cache[ref], cache[ref]


def validate(instance, schema: dict, root_schema: dict, path: str = "$", cache: dict = None) -> list:
    cache = cache if cache is not None else {}
    errors: list = []
    if "$ref" in schema:
        target, target_root = resolve_ref(schema["$ref"], root_schema, cache)
        return validate(instance, target, target_root, path, cache)
    if "const" in schema and instance != schema["const"]:
        errors.append(f"{path}: expected {schema['const']!r}, got {instance!r}")
    if "anyOf" in schema:
        if not any(not validate(instance, part, root_schema, path, cache) for part in schema["anyOf"]):
            errors.append(f"{path}: does not match any allowed schema")
        return errors
    if "oneOf" in schema:
        matches = sum(1 for part in schema["oneOf"] if not validate(instance, part, root_schema, path, cache))
        if matches != 1:
            errors.append(f"{path}: matches {matches} oneOf branches, expected 1")
        return errors
    expected = schema.get("type")
    if expected is not None:
        types = expected if isinstance(expected, list) else [expected]
        if not any(type_ok(instance, t) for t in types):
            return [f"{path}: expected {'|'.join(types)}, got {type(instance).__name__}"]
    if "enum" in schema and instance not in schema["enum"]:
        errors.append(f"{path}: {instance!r} not in {schema['enum']!r}")
    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            errors.append(f"{path}: shorter than {schema['minLength']}")
        if "maxLength" in schema and len(instance) > schema["maxLength"]:
            errors.append(f"{path}: longer than {schema['maxLength']}")
        if "pattern" in schema and not re.search(schema["pattern"], instance):
            errors.append(f"{path}: does not match {schema['pattern']}")
        if schema.get("format") == "date-time" and not re.match(
            r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})$", instance
        ):
            errors.append(f"{path}: not an ISO date-time")
        if schema.get("format") == "date" and not re.match(r"^\d{4}-\d{2}-\d{2}$", instance):
            errors.append(f"{path}: not an ISO date")
        if schema.get("format") == "uri" and not re.match(r"^https?://[^\s]+$", instance):
            errors.append(f"{path}: not an http(s) URI")
        if schema.get("format") == "email" and not re.match(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$", instance):
            errors.append(f"{path}: not an email address")
    if isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if "minimum" in schema and instance < schema["minimum"]:
            errors.append(f"{path}: below minimum {schema['minimum']}")
        if "maximum" in schema and instance > schema["maximum"]:
            errors.append(f"{path}: above maximum {schema['maximum']}")
    if isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            errors.append(f"{path}: fewer than {schema['minItems']} items")
        if "maxItems" in schema and len(instance) > schema["maxItems"]:
            errors.append(f"{path}: more than {schema['maxItems']} items")
        if "items" in schema:
            for i, item in enumerate(instance):
                errors.extend(validate(item, schema["items"], root_schema, f"{path}[{i}]", cache))
    if isinstance(instance, dict):
        for key in schema.get("required", []):
            if key not in instance:
                errors.append(f"{path}: missing required key {key!r}")
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for key in instance:
                if key not in props:
                    errors.append(f"{path}: unexpected key {key!r}")
        for key, value in instance.items():
            if key in props:
                errors.extend(validate(value, props[key], root_schema, f"{path}.{key}", cache))
    return errors


def load_schema(name: str) -> dict:
    return json.loads((SCHEMAS / name).read_text(encoding="utf-8"))


def load_json(path: pathlib.Path):
    return json.loads(path.read_text(encoding="utf-8"))


def check_schemas_and_examples() -> list:
    errors: list = []
    pairs = [
        ("proptech-sample.json", "proptech-sample-response.schema.json"),
        ("freight-sample.json", "freight-sample-response.schema.json"),
        ("dach-sample.json", "dach-sample-response.schema.json"),
        ("plans.json", "plans-response.schema.json"),
        ("metrics.json", "metrics.schema.json"),
        ("health.json", "health.schema.json"),
    ]
    for filename, schema_name in pairs:
        path = EXAMPLES / filename
        if not path.is_file():
            errors.append(f"missing examples/{filename}")
            continue
        data = load_json(path)
        schema = load_schema(schema_name)
        errors.extend(f"examples/{filename}: {err}" for err in validate(data, schema, schema))
    for vertical in ("proptech", "freight", "dach"):
        data = load_json(EXAMPLES / f"{vertical}-sample.json")
        if len(data.get("rows", [])) != 5:
            errors.append(f"examples/{vertical}-sample.json: expected 5 rows, got {len(data.get('rows', []))}")
        common = load_schema("sample-response.schema.json")
        errors.extend(f"examples/{vertical}-sample.json (common): {err}" for err in validate(data, common, common))
        download = {"vertical": vertical, "count": len(data.get("rows", [])), "rows": data.get("rows", [])}
        download_schema = load_schema("download-response.schema.json")
        errors.extend(f"download schema for {vertical}: {err}" for err in validate(download, download_schema, download_schema))
    plans = load_json(EXAMPLES / "plans.json").get("plans", [])
    plan_ids = {plan["id"] for plan in plans}
    for expected_id in ("proptech_feed_monthly", "proptech_feed_annual", "freight_feed_monthly", "freight_feed_annual", "dach_feed_monthly", "dach_feed_annual"):
        if expected_id not in plan_ids:
            errors.append(f"examples/plans.json: missing plan {expected_id}")
    for plan in plans:
        if plan["interval"] == "month":
            annual_id = plan["id"].replace("_monthly", "_annual")
            annual = next((item for item in plans if item["id"] == annual_id), None)
            if annual is None:
                errors.append(f"examples/plans.json: missing annual pair for {plan['id']}")
            elif annual["unit_amount"] != plan["unit_amount"] * 10:
                errors.append(f"examples/plans.json: {annual_id} is not 10x monthly")
    metrics = load_json(EXAMPLES / "metrics.json")
    if metrics.get("sla_uptime") != "99.5%":
        errors.append("examples/metrics.json: unexpected sla_uptime")
    health = load_json(EXAMPLES / "health.json")
    if health.get("ok") is not True:
        errors.append("examples/health.json: ok is not true")
    return errors


def check_openapi_and_postman() -> tuple:
    errors: list = []
    spec_path = OPENAPI_DIR / "feedrail.openapi.json"
    spec = load_json(spec_path)
    if not str(spec.get("openapi", "")).startswith("3.1"):
        errors.append("openapi: expected OpenAPI 3.1.x")
    info = spec.get("info", {})
    for key in ("title", "version", "description", "contact", "license"):
        if not info.get(key):
            errors.append(f"openapi: missing info.{key}")
    if not spec.get("servers") or not spec.get("paths"):
        errors.append("openapi: missing servers or paths")
    if spec.get("security") != []:
        errors.append("openapi: public endpoints should declare security: []")
    origin_urls = [item.get("url", "") for item in info.get("x-origin", [])]
    if f"{PUBLIC_REPO.replace('github.com', 'raw.githubusercontent.com').replace('/feedrail-starter', '/feedrail-starter/main/openapi/feedrail.openapi.yaml')}" not in origin_urls:
        errors.append("openapi: x-origin should point at the raw GitHub YAML")

    def check_refs(node, where="$"):
        if isinstance(node, dict):
            if "$ref" in node and node["$ref"].startswith("#/"):
                target = spec
                try:
                    for part in node["$ref"][2:].split("/"):
                        target = target[part.replace("~1", "/").replace("~0", "~")]
                except (KeyError, TypeError):
                    errors.append(f"openapi: unresolved local ref {node['$ref']} at {where}")
            for key, value in node.items():
                check_refs(value, f"{where}.{key}")
        elif isinstance(node, list):
            for i, value in enumerate(node):
                check_refs(value, f"{where}[{i}]")

    check_refs(spec)
    operations = set()
    operation_ids = set()
    for path, item in spec.get("paths", {}).items():
        for method, operation in item.items():
            if method.lower() not in {"get", "post", "put", "patch", "delete"}:
                continue
            operations.add((method.lower(), path))
            op_id = operation.get("operationId")
            if not op_id or op_id in operation_ids:
                errors.append(f"openapi: missing or duplicate operationId for {method.upper()} {path}")
            operation_ids.add(op_id)
            for key in ("summary", "description", "responses"):
                if not operation.get(key):
                    errors.append(f"openapi: {method.upper()} {path} missing {key}")
            request_body = operation.get("requestBody")
            if request_body:
                content = request_body.get("content", {}).get("application/json", {})
                example = content.get("example")
                schema = content.get("schema")
                if schema is not None and example is not None:
                    errors.extend(f"openapi example {op_id}: {err}" for err in validate(example, schema, spec))
            for code, response in operation.get("responses", {}).items():
                json_content = response.get("content", {}).get("application/json", {})
                schema = json_content.get("schema")
                if schema is None:
                    continue
                examples = []
                if "example" in json_content:
                    examples.append(("example", json_content["example"]))
                for name, entry in (json_content.get("examples") or {}).items():
                    if "value" in entry:
                        examples.append((name, entry["value"]))
                for name, example in examples:
                    errors.extend(f"openapi response {op_id} {code} {name}: {err}" for err in validate(example, schema, spec))

    if not POSTMAN.is_file():
        errors.append("missing postman collection")
        return errors, len(operations)
    collection = load_json(POSTMAN)
    if collection.get("info", {}).get("schema") != "https://schema.getpostman.com/json/collection/v2.1.0/collection.json":
        errors.append("postman: not a v2.1 collection")
    raw = POSTMAN.read_text(encoding="utf-8")
    if re.search(r"ctx7sk-|sk_live_|rk_live_|ghp_[A-Za-z0-9]{20,}|Bearer [A-Za-z0-9._-]{20,}", raw):
        errors.append("postman: looks like a real credential is committed")
    if "{{baseUrl}}" not in raw:
        errors.append("postman: missing baseUrl variable")
    covered = set()

    def walk(items):
        for item in items:
            if "item" in item:
                walk(item["item"])
                continue
            request = item.get("request", {})
            method = request.get("method", "").lower()
            parts = []
            for part in request.get("url", {}).get("path", []):
                if part.startswith("{{") and part.endswith("}}"):
                    parts.append("{" + part[2:-2] + "}")
                else:
                    parts.append(part)
            covered.add((method, "/" + "/".join(parts)))
            if method == "post" and not request.get("body"):
                errors.append(f"postman: POST {item.get('name')} missing a body example")
            if request.get("auth", {}).get("type") != "noauth":
                errors.append(f"postman: {item.get('name')} should use noauth")

    walk(collection.get("item", []))
    for method, path in sorted(operations - covered):
        errors.append(f"postman: missing {method.upper()} {path}")
    for method, path in sorted(covered - operations):
        errors.append(f"postman: extra {method.upper()} {path}")

    try:
        from scripts import build_postman
        if build_postman.serialize(build_postman.build_collection()) != raw:
            errors.append("postman: collection is stale; run python3 scripts/build_postman.py")
    except Exception as exc:  # pragma: no cover
        errors.append(f"postman: builder check failed: {exc}")

    try:
        import yaml  # noqa: F401
    except ImportError:
        yaml = None
    if yaml is not None:
        from scripts import build_openapi_yaml
        yaml_path = OPENAPI_DIR / "feedrail.openapi.yaml"
        if not yaml_path.is_file():
            errors.append("openapi: missing openapi/feedrail.openapi.yaml")
        elif build_openapi_yaml.render() != yaml_path.read_text(encoding="utf-8"):
            errors.append("openapi: YAML is stale; run python3 scripts/build_openapi_yaml.py")

    return errors, len(operations)


def check_metadata() -> list:
    errors: list = []
    required = [
        "README.md", "LICENSE", "llms.txt", "apis.json", "context7.json",
        "redocly.yaml",
        "openapi/feedrail.openapi.json", "openapi/feedrail.openapi.yaml",
        "postman/FeedRail.postman_collection.json", "feedrail_client.py",
        "skills/feedrail-b2b-data-feeds/SKILL.md",
        "docs/field-reference.md", "docs/integration-recipes.md", "docs/pricing-and-delivery.md",
    ]
    for name in required:
        if not (ROOT / name).is_file():
            errors.append(f"missing {name}")
    context7 = load_json(ROOT / "context7.json")
    allowed_keys = {
        "$schema", "projectTitle", "description", "branch", "folders", "excludeFolders",
        "excludeFiles", "rules", "url", "public_key", "includeExtensions",
    }
    unknown = set(context7) - allowed_keys
    if unknown:
        errors.append(f"context7.json: unknown keys {sorted(unknown)}")
    if context7.get("$schema") != "https://context7.com/schema/context7.json":
        errors.append("context7.json: wrong $schema")
    if not (1 <= len(context7.get("projectTitle", "")) <= 100):
        errors.append("context7.json: projectTitle out of range")
    if not (10 <= len(context7.get("description", "")) <= 500):
        errors.append("context7.json: description out of range")
    if len(context7.get("rules", [])) < 5:
        errors.append("context7.json: expected at least 5 rules")
    for folder in context7.get("folders", []):
        if not (ROOT / folder).is_dir():
            errors.append(f"context7.json: folder does not exist: {folder}")

    apis = load_json(ROOT / "apis.json")
    if not apis.get("apis"):
        errors.append("apis.json: no apis entry")
    for api in apis.get("apis", []):
        if api.get("humanURL") != "https://getfeedrail.com":
            errors.append("apis.json: humanURL should be https://getfeedrail.com")
        if api.get("baseURL") != "https://getfeedrail.com":
            errors.append("apis.json: baseURL should be https://getfeedrail.com")
        props = {prop.get("type") for prop in api.get("properties", [])}
        for required_type in ("OpenAPI", "PostmanCollection", "Documentation", "Pricing", "Samples"):
            if required_type not in props:
                errors.append(f"apis.json: missing property {required_type}")
        for prop in api.get("properties", []):
            url = prop.get("url", "")
            if not url.startswith("https://"):
                errors.append(f"apis.json: property {prop.get('type')} URL is not https")
            if prop.get("type") in {"OpenAPI", "PostmanCollection", "Schemas"} and not url.startswith(f"{PUBLIC_REPO.replace('github.com', 'raw.githubusercontent.com')}/main/"):
                errors.append(f"apis.json: {prop.get('type')} should point at raw GitHub main")
    if apis.get("url") != f"{PUBLIC_REPO.replace('github.com', 'raw.githubusercontent.com')}/main/apis.json":
        errors.append("apis.json: url should be the raw GitHub manifest")

    prose_files = [ROOT / "README.md", ROOT / "llms.txt", ROOT / "skills/feedrail-b2b-data-feeds/SKILL.md"] + sorted((ROOT / "docs").glob("*.md"))
    for path in prose_files:
        text = path.read_text(encoding="utf-8")
        if "\u2014" in text or "\u2013" in text:
            errors.append(f"{path.relative_to(ROOT)}: contains an em dash or en dash")
    skill = (ROOT / "skills/feedrail-b2b-data-feeds/SKILL.md").read_text(encoding="utf-8")
    if not skill.startswith("---\n"):
        errors.append("SKILL.md: missing frontmatter")
    front = skill.split("---", 2)[1] if skill.startswith("---") else ""
    for key in ("name:", "description:", "license:"):
        if key not in front:
            errors.append(f"SKILL.md: frontmatter missing {key}")
    if "../" in skill:
        errors.append("SKILL.md: use repository-root paths, not ../")
    for match in re.finditer(r"`([A-Za-z0-9_./-]+\.(?:json|yaml|py|md|txt))`", skill):
        candidate = ROOT / match.group(1)
        if not candidate.is_file():
            errors.append(f"SKILL.md: referenced file does not exist: {match.group(1)}")

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
    pricing_doc = (ROOT / "docs" / "pricing-and-delivery.md").read_text(encoding="utf-8")
    plans = load_json(EXAMPLES / "plans.json").get("plans", [])
    for vertical in ("proptech", "freight", "dach"):
        monthly = [p for p in plans if p["vertical"] == vertical and p["interval"] == "month"]
        annual = [p for p in plans if p["vertical"] == vertical and p["interval"] == "year"]
        entry_month = min(monthly, key=lambda p: p["unit_amount"])["display"]
        entry_annual = min(annual, key=lambda p: p["unit_amount"])["display"]
        for label, text in (("README.md", readme), ("llms.txt", llms), ("docs/pricing-and-delivery.md", pricing_doc)):
            if entry_month not in text:
                errors.append(f"{label}: missing canonical monthly price {entry_month} for {vertical}")
            if entry_annual not in text:
                errors.append(f"{label}: missing canonical annual price {entry_annual} for {vertical}")
    for url in (
        "https://getfeedrail.com",
        "https://getfeedrail.com/proptech",
        "https://getfeedrail.com/freight",
        "https://getfeedrail.com/dach",
        "https://getfeedrail.com/compare",
        "https://getfeedrail.com/api/samples/freight",
        "https://getfeedrail.com/api/samples/proptech",
        "https://getfeedrail.com/api/samples/dach",
        "https://getfeedrail.com/api/plans",
        "https://getfeedrail.com/terms",
        PUBLIC_REPO,
    ):
        if url not in readme:
            errors.append(f"README.md: missing link {url}")
    if "2 months free" not in readme:
        errors.append("README.md: missing annual 2 months free note")
    if "Last verified: 2026-12-19" not in readme:
        errors.append("README.md: missing Last verified line")
    for filename in ("proptech-sample.json", "freight-sample.json", "dach-sample.json", "plans.json", "metrics.json", "health.json"):
        if filename not in llms:
            errors.append(f"llms.txt: missing {filename}")
    return errors


def make_fetch(headers: list):
    def fetch(url: str) -> bytes:
        header_map = {"User-Agent": "feedrail-starter-validate/1.0"}
        for raw in headers:
            if ":" in raw:
                key, value = raw.split(":", 1)
                header_map[key.strip()] = value.strip()
        request = urllib.request.Request(url, headers=header_map)
        with urllib.request.urlopen(request, timeout=45) as response:
            return response.read()
    return fetch


def check_live(headers: list) -> list:
    errors: list = []
    fetch = make_fetch(headers)

    def fetch_json(path: str):
        return json.loads(fetch(f"{LIVE}{path}").decode("utf-8"))

    try:
        health = fetch_json("/health")
        health_schema = load_schema("health.schema.json")
        errors.extend(f"live /health: {err}" for err in validate(health, health_schema, health_schema))
        metrics = fetch_json("/api/metrics")
        metrics_schema = load_schema("metrics.schema.json")
        errors.extend(f"live /api/metrics: {err}" for err in validate(metrics, metrics_schema, metrics_schema))
        live_plans = fetch_json("/api/plans").get("plans", [])
        for plan in live_plans:
            plan_schema = load_schema("plan.schema.json")
            errors.extend(f"live /api/plans {plan.get('id')}: {err}" for err in validate(plan, plan_schema, plan_schema))
        committed = {plan["id"]: plan for plan in load_json(EXAMPLES / "plans.json").get("plans", [])}
        live_map = {plan["id"]: plan for plan in live_plans}
        for plan_id, old in committed.items():
            current = live_map.get(plan_id)
            if current is None:
                errors.append(f"live /api/plans: committed plan {plan_id} no longer exists")
                continue
            for key in ("vertical", "unit_amount", "currency", "interval", "display"):
                if current.get(key) != old.get(key):
                    errors.append(f"live /api/plans: {plan_id}.{key} changed from {old.get(key)!r} to {current.get(key)!r}")
        for vertical in ("proptech", "freight", "dach"):
            live_sample = fetch_json(f"/api/samples/{vertical}?limit=5")
            schema = load_schema(f"{vertical}-sample-response.schema.json")
            errors.extend(f"live /api/samples/{vertical}: {err}" for err in validate(live_sample, schema, schema))
            csv_text = fetch(f"{LIVE}/api/samples/{vertical}?limit=2&format=csv").decode("utf-8")
            rows = list(csv.reader(csv_text.splitlines()))
            if len(rows) < 2 or len(rows[0]) < 5:
                errors.append(f"live /api/samples/{vertical}?format=csv: unexpected CSV shape")
        try:
            fetch_json("/api/samples/unknown")
            errors.append("live /api/samples/unknown: expected HTTP 404")
        except urllib.error.HTTPError as exc:
            if exc.code != 404:
                errors.append(f"live /api/samples/unknown: expected 404, got {exc.code}")
        return errors
    except Exception as exc:
        return errors + [f"live check failed: {exc}"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="also compare committed artifacts with getfeedrail.com")
    parser.add_argument("--header", action="append", default=[], help="extra HTTP header for --live requests, as 'Name: value'")
    args = parser.parse_args()
    errors = check_schemas_and_examples()
    postman_errors, operations = check_openapi_and_postman()
    errors.extend(postman_errors)
    errors.extend(check_metadata())
    if args.live:
        errors.extend(check_live(args.header))
    if errors:
        for error in errors:
            print("FAIL:", error)
        return 1
    scope = "schemas, examples, OpenAPI (%d operations), Postman collection, metadata and live checks" % operations if args.live else "schemas, examples, OpenAPI (%d operations), Postman collection and metadata checks" % operations
    print(f"OK: {scope} pass")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
