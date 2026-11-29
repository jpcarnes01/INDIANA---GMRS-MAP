#!/usr/bin/env python3
"""Fetch a user-authorized Indiana GMRS repeater JSON feed and publish normalized data."""
import json
import os
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

feed_url = os.environ.get("REPEATER_DATA_URL")
if not feed_url:
    raise SystemExit("Missing REPEATER_DATA_URL secret. Configure an authorized data-feed URL first.")

request = urllib.request.Request(feed_url, headers={"User-Agent": "INgmrsMAP-directory-sync/1.0"})
with urllib.request.urlopen(request, timeout=45) as response:
    payload = json.load(response)

items = payload if isinstance(payload, list) else payload.get("repeaters") if isinstance(payload, dict) else None
if not isinstance(items, list):
    raise SystemExit("Feed must be a JSON array or an object containing a 'repeaters' array.")

allowed = ("name", "callsign", "frequency", "toneType", "txTone", "rxTone",
           "city", "county", "zip", "source", "sourceUrl")
normalized = []
for item in items:
    if not isinstance(item, dict):
        continue
    row = {key: str(item.get(key) or "").strip() for key in allowed}
    if not row["frequency"] and not row["name"] and not row["callsign"]:
        continue
    normalized.append(row)

output = {
    "source": str(payload.get("source") or "Authorized data feed") if isinstance(payload, dict) else "Authorized data feed",
    "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "repeaters": normalized,
}
path = Path("data/indiana_repeaters.json")
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\\n", encoding="utf-8")
print(f"Published {len(normalized)} Indiana repeater records.")
