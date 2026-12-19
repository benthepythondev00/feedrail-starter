"""Offline unit tests for the FeedRail starter: schemas, OpenAPI, Postman, client, CLI and manifests."""
from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import build_openapi_yaml, build_postman, validate  # noqa: E402
import feedrail_client  # noqa: E402
from feedrail_client import FeedRailClient, FeedRailError, get_sample, get_sample_csv  # noqa: E402

EXAMPLES = ROOT / "examples"
PLANS = json.loads((EXAMPLES / "plans.json").read_text(encoding="utf-8"))["plans"]
PLAN_IDS = {plan["id"] for plan in PLANS}


class FixtureHandler(BaseHTTPRequestHandler):
    requests = []

    def log_message(self, format, *args):  # noqa: A002
        pass

    def _json(self, code: int, payload) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _csv(self, code: int, text: str) -> None:
        body = text.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/csv; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _record(self, body=None):
        parsed = urlparse(self.path)
        entry = {
            "method": self.command,
            "path": parsed.path,
            "query": {k: v[0] for k, v in parse_qs(parsed.query).items()},
            "body": body,
        }
        type(self).requests.append(entry)
        return parsed.path, entry

    def do_GET(self):  # noqa: N802
        path, entry = self._record()
        if path == "/health":
            return self._json(200, json.loads((EXAMPLES / "health.json").read_text(encoding="utf-8")))
        if path == "/api/metrics":
            return self._json(200, json.loads((EXAMPLES / "metrics.json").read_text(encoding="utf-8")))
        if path == "/api/plans":
            vertical = entry["query"].get("vertical", "")
            plans = [p for p in PLANS if not vertical or p["vertical"] == vertical]
            return self._json(200, {"plans": plans})
        if path.startswith("/api/samples/"):
            vertical = path.rsplit("/", 1)[-1]
            if vertical not in ("proptech", "freight", "dach"):
                return self._json(404, {"detail": "unknown vertical"})
            data = json.loads((EXAMPLES / f"{vertical}-sample.json").read_text(encoding="utf-8"))
            if entry["query"].get("filter") == "__empty__":
                data["rows"] = []
            else:
                limit = int(entry["query"].get("limit", 10))
                data["rows"] = data["rows"][:limit]
            if entry["query"].get("format") == "csv":
                rows = data["rows"]
                lines = [",".join(rows[0].keys())] + [",".join(str(row[c]) for c in rows[0]) for row in rows] if rows else []
                return self._csv(200, "\n".join(lines) + ("\n" if lines else ""))
            return self._json(200, data)
        if path.startswith("/api/download/"):
            token = path.rsplit("/", 1)[-1]
            if token == "missing":
                return self._json(404, {"detail": "sample token not found"})
            vertical = "freight"
            data = json.loads((EXAMPLES / "freight-sample.json").read_text(encoding="utf-8"))
            if entry["query"].get("format") == "json":
                return self._json(200, {"vertical": vertical, "count": len(data["rows"]), "rows": data["rows"]})
            header = ",".join(data["rows"][0].keys())
            return self._csv(200, header + "\n")
        return self._json(404, {"detail": "not found"})

    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8") if length else "{}"
        body = json.loads(raw)
        path, _ = self._record(body)
        if path == "/api/sample-request":
            if "@" not in str(body.get("email", "")) or body.get("vertical") not in ("proptech", "freight", "dach"):
                return self._json(422, {"detail": [{"loc": ["body", "vertical"], "msg": "invalid", "type": "value_error"}]})
            return self._json(200, {
                "ok": True,
                "download_csv": "http://127.0.0.1/api/download/tok?format=csv",
                "download_json": "http://127.0.0.1/api/download/tok?format=json",
                "email_sent": False,
            })
        if path == "/api/async-spec":
            if not body.get("email") or not body.get("target_urls"):
                return self._json(422, {"detail": [{"loc": ["body", "target_urls"], "msg": "required", "type": "value_error"}]})
            return self._json(200, {
                "ok": True,
                "spec_id": "spec_test123456",
                "eta_hours": 24,
                "preferred_channel": body.get("preferred_channel", "async_sample"),
            })
        if path == "/api/checkout":
            plan_id = body.get("plan_id")
            if plan_id not in PLAN_IDS:
                return self._json(400, {"detail": f"unknown plan_id: {plan_id}"})
            return self._json(200, {
                "ok": True,
                "order_id": "fr_test0123456789",
                "checkout_url": "https://checkout.stripe.com/c/pay/cs_test_placeholder",
                "client_reference_id": "fr_test0123456789",
            })
        return self._json(404, {"detail": "not found"})


class StarterFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), FixtureHandler)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def setUp(self):
        FixtureHandler.requests.clear()

    def test_validate_local_artifacts(self):
        self.assertEqual(validate.check_schemas_and_examples(), [])
        errors, operations = validate.check_openapi_and_postman()
        self.assertEqual(errors, [])
        self.assertEqual(operations, 8)
        self.assertEqual(validate.check_metadata(), [])

    def test_validate_rejects_corrupt_rows_and_accepts_nulls(self):
        schema = json.loads((ROOT / "schemas" / "freight-row.schema.json").read_text(encoding="utf-8"))
        row = json.loads((EXAMPLES / "freight-sample.json").read_text(encoding="utf-8"))["rows"][0]
        self.assertEqual(validate.validate(row, schema, schema), [])
        bad = dict(row)
        bad["dot_number"] = 9328824
        bad["is_new_authority"] = 2
        del bad["legal_name"]
        errors = validate.validate(bad, schema, schema)
        self.assertGreaterEqual(len(errors), 3)
        proptech_schema = json.loads((ROOT / "schemas" / "proptech-row.schema.json").read_text(encoding="utf-8"))
        proptech_row = json.loads((EXAMPLES / "proptech-sample.json").read_text(encoding="utf-8"))["rows"][0]
        self.assertIsNone(proptech_row["listed_at"])
        self.assertEqual(validate.validate(proptech_row, proptech_schema, proptech_schema), [])

    def test_generated_files_are_current(self):
        self.assertEqual(
            build_postman.serialize(build_postman.build_collection()),
            (ROOT / "postman" / "FeedRail.postman_collection.json").read_text(encoding="utf-8"),
        )
        yaml_path = ROOT / "openapi" / "feedrail.openapi.yaml"
        text = yaml_path.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("openapi: 3.1.0"))
        try:
            self.assertEqual(build_openapi_yaml.render(), text)
        except SystemExit:
            self.skipTest("PyYAML not installed; YAML generation check skipped")

    def test_examples_are_real_five_row_snapshots(self):
        for vertical, count_key in (("proptech", "total_listings"), ("freight", "total_carriers"), ("dach", "feeds_active")):
            data = json.loads((EXAMPLES / f"{vertical}-sample.json").read_text(encoding="utf-8"))
            self.assertEqual(len(data["rows"]), 5, vertical)
            self.assertIn(count_key, data)
            self.assertGreater(data[count_key], 0)

    def test_schema_files_are_valid_json_and_have_required_fields(self):
        for path in sorted((ROOT / "schemas").glob("*.json")):
            schema = json.loads(path.read_text(encoding="utf-8"))
            self.assertTrue(schema["$schema"].startswith("https://json-schema.org/draft/2020-12/"), path.name)
            self.assertTrue(schema.get("title"), path.name)
        proptech = json.loads((ROOT / "schemas" / "proptech-row.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(len(proptech["required"]), 17)
        freight = json.loads((ROOT / "schemas" / "freight-row.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(len(freight["required"]), 16)
        dach = json.loads((ROOT / "schemas" / "dach-row.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(len(dach["required"]), 12)

    def test_client_read_endpoints_against_fixture_server(self):
        client = FeedRailClient(base_url=self.base, timeout=5)
        self.assertTrue(client.health()["ok"])
        self.assertEqual(client.metrics()["sla_uptime"], "99.5%")
        self.assertEqual(len(client.plans()), 18)
        self.assertEqual(len(client.plans(vertical="freight")), 6)
        rows = client.rows("freight", limit=2, filter="TX", segment="insurance")
        self.assertEqual(len(rows), 2)
        last = FixtureHandler.requests[-1]
        self.assertEqual(last["query"]["filter"], "TX")
        self.assertEqual(last["query"]["segment"], "insurance")
        self.assertEqual(last["query"]["limit"], "2")
        csv_text = client.sample_csv("proptech", limit=2, filter="idealista")
        self.assertIn(",", csv_text.splitlines()[0])
        self.assertEqual(FixtureHandler.requests[-1]["query"]["format"], "csv")
        download = client.download("tok", format="json")
        self.assertEqual(download["vertical"], "freight")
        self.assertGreater(download["count"], 0)
        self.assertTrue(client.download("tok").startswith("dot_number,"))
        with self.assertRaises(ValueError):
            client.rows("unknown")
        with self.assertRaises(FeedRailError) as ctx:
            client._request("GET", "/api/samples/unknown")
        self.assertEqual(ctx.exception.status, 404)
        with self.assertRaises(FeedRailError) as ctx:
            client.download("missing")
        self.assertEqual(ctx.exception.status, 404)
        with self.assertRaises(ValueError):
            client.plans(vertical="bad")
        with self.assertRaises(ValueError):
            client.rows("bad")
        with self.assertRaises(ValueError):
            client.download("tok", format="xml")

    def test_legacy_helpers_map_filter_aliases(self):
        rows = get_sample("freight", base_url=self.base, state="TX", limit=2)
        self.assertEqual(len(rows), 2)
        query = FixtureHandler.requests[-1]["query"]
        self.assertEqual(query.get("filter"), "TX")
        self.assertNotIn("state", query)
        csv_text = get_sample_csv("freight", base_url=self.base, state="TX", limit=2)
        self.assertTrue(csv_text.startswith("dot_number,"))
        self.assertEqual(get_sample_csv("proptech", base_url=self.base, portal="__empty__", limit=2), "")

    def test_client_write_endpoints_against_fixture_server(self):
        client = FeedRailClient(base_url=self.base, timeout=5)
        sample = client.request_sample(
            "buyer@example.com",
            "freight",
            company="Acme Realty",
            buyer_role="insurance",
            filter_query="TX",
            utm_source="github",
        )
        self.assertTrue(sample["ok"])
        self.assertIn("/api/download/", sample["download_csv"])
        self.assertEqual(FixtureHandler.requests[-1]["body"]["vertical"], "freight")
        self.assertEqual(FixtureHandler.requests[-1]["body"]["utm_source"], "github")
        spec = client.submit_spec(
            "buyer@example.com",
            "custom",
            "https://example.com/listings",
            fields_needed="title, price",
            destination="s3",
            cadence="daily",
        )
        self.assertEqual(spec["eta_hours"], 24)
        self.assertEqual(spec["spec_id"], "spec_test123456")
        checkout = client.create_checkout("freight_feed_monthly", email="buyer@example.com", company="Acme Realty")
        self.assertIn("checkout.stripe.com", checkout["checkout_url"])
        self.assertTrue(checkout["client_reference_id"])
        with self.assertRaises(FeedRailError) as ctx:
            client.create_checkout("missing_plan")
        self.assertEqual(ctx.exception.status, 400)
        with self.assertRaises(FeedRailError) as ctx:
            client.request_sample("not-an-email", "freight")
        self.assertEqual(ctx.exception.status, 422)
        with self.assertRaises(ValueError):
            client.request_sample("buyer@example.com", "bad")
        with self.assertRaises(ValueError):
            client.create_checkout("")

    def test_cli_read_and_dry_run(self):
        def run(*args):
            return subprocess.run(
                [sys.executable, str(ROOT / "feedrail_client.py"), "--base-url", self.base, *args],
                capture_output=True,
                text=True,
                timeout=30,
            )

        result = run("metrics")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["sla_uptime"], "99.5%")
        result = run("plans", "--vertical", "freight")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(json.loads(result.stdout)["plans"]), 6)
        result = run("samples", "--vertical", "freight", "--limit", "2", "--filter", "TX")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(json.loads(result.stdout)["rows"]), 2)
        result = run("samples", "--vertical", "dach", "--format", "csv", "--limit", "2")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(",", result.stdout.splitlines()[0])
        before = len(FixtureHandler.requests)
        result = run("sample-request", "--email", "buyer@example.com", "--vertical", "freight", "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["method"], "POST")
        self.assertTrue(payload["url"].endswith("/api/sample-request"))
        self.assertEqual(len(FixtureHandler.requests), before)
        result = run("checkout", "--plan-id", "missing_plan", "--email", "buyer@example.com")
        self.assertEqual(result.returncode, 1)
        self.assertIn("HTTP 400", result.stderr)

    def test_manifests_and_metadata(self):
        context7 = json.loads((ROOT / "context7.json").read_text(encoding="utf-8"))
        self.assertEqual(context7["$schema"], "https://context7.com/schema/context7.json")
        self.assertEqual(len(context7["projectTitle"]) <= 100, True)
        self.assertEqual(len(context7["description"]) <= 500, True)
        self.assertGreaterEqual(len(context7["rules"]), 8)
        for folder in context7["folders"]:
            self.assertTrue((ROOT / folder).is_dir(), folder)
        apis = json.loads((ROOT / "apis.json").read_text(encoding="utf-8"))
        self.assertEqual(apis["apis"][0]["humanURL"], "https://getfeedrail.com")
        urls = {prop["type"]: prop["url"] for prop in apis["apis"][0]["properties"]}
        self.assertTrue(urls["OpenAPI"].startswith("https://raw.githubusercontent.com/benthepythondev00/feedrail-starter/main/"))
        self.assertIn("postman.com", urls["PostmanWorkspace"])
        self.assertEqual(urls["Pricing"], "https://getfeedrail.com/#pricing")

    def test_skill_frontmatter_and_public_hygiene(self):
        skill = (ROOT / "skills" / "feedrail-b2b-data-feeds" / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(skill.startswith("---\nname: feedrail-b2b-data-feeds\n"))
        for phrase in ("license: MIT", "https://getfeedrail.com/api/samples/freight", "2 months free", "POST /api/async-spec"):
            self.assertIn(phrase, skill)
        for path in [ROOT / "README.md", ROOT / "llms.txt", ROOT / "skills" / "feedrail-b2b-data-feeds" / "SKILL.md"] + sorted((ROOT / "docs").glob("*.md")):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text, path.name)
            self.assertNotIn("\u2013", text, path.name)
        for path in sorted(ROOT.rglob("*")):
            if not path.is_file() or ".git" in path.parts or "tests" in path.parts:
                continue
            if path.suffix.lower() not in {".md", ".txt", ".py", ".json", ".yaml", ".yml"}:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            self.assertNotIn("X-IE-Probe", text, path.name)
            self.assertNotIn("X-IE-Session", text, path.name)
            self.assertIsNone(re.search(r"(?:sk_live_|rk_live_|ctx7sk-)[A-Za-z0-9]{12,}", text), path.name)

    def test_readme_pricing_matches_plans_snapshot(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        pricing = (ROOT / "docs" / "pricing-and-delivery.md").read_text(encoding="utf-8")
        for vertical in ("proptech", "freight", "dach"):
            monthly = min((p for p in PLANS if p["vertical"] == vertical and p["interval"] == "month"), key=lambda p: p["unit_amount"])
            annual = min((p for p in PLANS if p["vertical"] == vertical and p["interval"] == "year"), key=lambda p: p["unit_amount"])
            self.assertIn(monthly["display"], readme)
            self.assertIn(annual["display"], readme)
            self.assertIn(monthly["display"], pricing)
            self.assertIn(annual["display"], pricing)
        self.assertIn("2 months free", readme)
        self.assertIn("Last verified: 2026-12-19", readme)


if __name__ == "__main__":
    unittest.main()
