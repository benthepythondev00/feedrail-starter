"""Runnable FeedRail starter example. Fetches live keyless samples and prints a short summary."""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from feedrail_client import FeedRailClient, get_sample_csv  # noqa: E402


def main() -> None:
    client = FeedRailClient()
    metrics = client.metrics()
    print(
        "Live metrics:",
        f"{metrics['proptech_listings']:,} PropTech listings,",
        f"{metrics['freight_carriers']:,} FMCSA carriers,",
        f"{metrics['dach_feeds_active']} DACH feeds,",
        f"{metrics['sla_uptime']} SLA",
    )
    rows = client.rows("freight", limit=5, filter="TX")
    print(f"Freight sample rows returned: {len(rows)}")
    for row in rows[:3]:
        print(row["dot_number"], row["legal_name"], row["phy_state"])
    print("First CSV lines:")
    print("\n".join(get_sample_csv("freight", state="TX", limit=2).splitlines()[:3]))


if __name__ == "__main__":
    main()
