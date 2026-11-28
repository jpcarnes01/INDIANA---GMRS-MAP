#!/usr/bin/env python3
"""Build Indiana GMRS JSON from the FCC ULS complete license archive."""
import csv, io, json, os, re, time, zipfile
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)
ZIP_URL = "https://data.fcc.gov/download/pub/uls/complete/l_gmrs.zip"
CACHE_FILE = DATA / "geocode_cache.json"
OUT_FILE = DATA / "indiana_gmrs.json"
STATE = "IN"
session = requests.Session()
session.headers.update({"User-Agent": "Indiana-GMRS-Map/1.0 (public FCC ULS data project)"})

def rows_from_zip(zf, suffix):
    name = next((n for n in zf.namelist() if n.upper().endswith(suffix.upper())), None)
    if not name:
        raise RuntimeError(f"FCC archive missing {suffix}")
    with zf.open(name) as raw:
        for b in raw:
            line = b.decode("latin-1").rstrip("\r\n")
            if line:
                yield line.split("|")

def main():
    print("Downloading FCC GMRS archive…", flush=True)
    resp = session.get(ZIP_URL, timeout=180); resp.raise_for_status()
    zf = zipfile.ZipFile(io.BytesIO(resp.content))
    headers = {}
    for f in rows_from_zip(zf, "HD.dat"):
        if len(f) > 8 and f[0].strip() == "HD":
            # HD: record type, USID, file no, EBF, callsign, status, service, grant, expiry…
            usid, call, status, service = f[1].strip(), f[4].strip(), f[5].strip(), f[6].strip()
            if service == "GM" and status == "A":
                headers[usid] = {"usid": usid, "call_sign": call, "grant_date": f[7].strip(), "expiration": f[8].strip()}
    print(f"Active GMRS license headers: {len(headers)}", flush=True)
    entities = {}
    for f in rows_from_zip(zf, "EN.dat"):
        if len(f) > 19 and f[0].strip() == "EN":
            usid = f[1].strip()
            if usid not in headers: continue
            # EN columns: 7 entity name, 8 first, 10 last; 15 street, 16 city, 17 state, 18 ZIP
            entity = f[7].strip()
            personal = " ".join(x for x in (f[8].strip(), f[9].strip(), f[10].strip(), f[11].strip()) if x)
            name = entity or personal
            street = f[15].strip()
            city, state, zip_code = f[16].strip(), f[17].strip(), f[18].strip()
            if state == STATE:
                entities[usid] = {**headers[usid], "name": name, "street": street, "city": city, "state": state, "zip": zip_code, "county": "", "lat": None, "lon": None}
    records = list(entities.values())
    print(f"Indiana active licenses with Indiana entity addresses: {len(records)}", flush=True)
    cache = json.loads(CACHE_FILE.read_text()) if CACHE_FILE.exists() else {}
    # Census one-line geocoder; cache by normalized complete mailing address.
    pending = {}
    for r in records:
        address = ", ".join(x for x in (r["street"], r["city"], r["state"], r["zip"]) if x)
        key = re.sub(r"\s+", " ", address.lower()).strip()
        if not address or not r["street"] or "po box" in r["street"].lower():
            continue
        if key in cache:
            r.update(cache[key]); continue
        pending[key] = address
    print(f"Addresses needing geocoding: {len(pending)}", flush=True)
    # Respectful paced requests; cached results avoid repeating work on later runs.
    for i, (key, address) in enumerate(pending.items(), 1):
        try:
            url = "https://geocoding.geo.census.gov/geocoder/locations/onelineaddress"
            res = session.get(url, params={"address": address, "benchmark": "Public_AR_Current", "format": "json"}, timeout=30)
            res.raise_for_status()
            matches = res.json().get("result", {}).get("addressMatches", [])
            value = {"lat": None, "lon": None}
            if matches:
                xy = matches[0]["coordinates"]
                value = {"lat": xy["y"], "lon": xy["x"]}
            cache[key] = value
        except Exception as exc:
            print(f"Geocoder issue for {address}: {exc}", flush=True)
            cache[key] = {"lat": None, "lon": None}
        if i % 100 == 0:
            CACHE_FILE.write_text(json.dumps(cache, separators=(",", ":")))
            print(f"Geocoded {i}/{len(pending)}", flush=True)
        time.sleep(0.15)
    for r in records:
        address = ", ".join(x for x in (r["street"], r["city"], r["state"], r["zip"]) if x)
        key = re.sub(r"\s+", " ", address.lower()).strip()
        if key in cache: r.update(cache[key])
    CACHE_FILE.write_text(json.dumps(cache, separators=(",", ":")))
    records.sort(key=lambda r: r["call_sign"])
    OUT_FILE.write_text(json.dumps({"source": ZIP_URL, "updated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "count": len(records), "records": records}, separators=(",", ":")))
    print(f"Wrote {len(records)} Indiana license records.", flush=True)

if __name__ == "__main__":
    main()
