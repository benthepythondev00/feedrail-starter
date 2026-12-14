"""Minimal FeedRail sample client. Stdlib only, no API key needed for samples."""
from __future__ import annotations

import csv
import io
import json
import urllib.parse
import urllib.request

BASE = "https://getfeedrail.com"
VERTICALS = ("proptech", "freight", "dach")


def get_sample(vertical: str, limit: int = 25, **params: str) -> list[dict]:
    if vertical not in VERTICALS:
        raise ValueError(f"unknown vertical: {vertical!r} (expected one of {VERTICALS})")
    query = {"limit": str(limit), **{k: v for k, v in params.items() if v}}
    url = f"{BASE}/api/samples/{vertical}?" + urllib.parse.urlencode(query)
    with urllib.request.urlopen(url, timeout=30) as resp:  # noqa: S310 - fixed https host above
        payload = json.loads(resp.read().decode("utf-8"))
    return payload.get("rows", [])


def get_sample_csv(vertical: str, limit: int = 25, **params: str) -> str:
    rows = get_sample(vertical, limit=limit, **params)
    if not rows:
        return ""
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()), extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()
