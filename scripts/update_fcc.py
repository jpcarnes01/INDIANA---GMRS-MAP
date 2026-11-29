#!/usr/bin/env python3
"""Build Indiana GMRS JSON from FCC ULS public-access license data."""
import io, json, re, time, zipfile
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

def address_key(address):
    return re.sub(r"\s+", " ", address.lower()).strip()

def main():
    print("Downloading FCC GMRS archive…", flush=True)
    resp = session.get(ZIP_URL, timeout=240)
    resp.raise_for_status()
    zf = zipfile.ZipFile(io.BytesIO(resp.content))

    # FCC ULS HD positions: USID=1, callsign=4, status=5, service=6.
    # ZA is the FCC radio-service code for GMRS; A is active.
    headers = {}
    for f in rows_from_zip(zf, "HD.dat"):
        if len(f) > 8 and f[0].strip() == "HD":
            usid, call, status, service = f[1].strip(), f[4].strip(), f[5].strip(), f[6].strip()
            if service == "ZA" and status == "A":
                headers[usid] = {"usid": usid, "call_sign": call,
                                 "grant_date": f[7].strip(), "expiration": f[8].strip()}
    print(f"Active GMRS license headers: {len(headers)}", flush=True)

    # FCC EN: entity_name=7, first=8, MI=9, last=10, suffix=11,
    # street=15, city=16, state=17, ZIP=18.
    entities = {}
    for f in rows_from_zip(zf, "EN.dat"):
        if len(f) > 18 and f[0].strip() == "EN":
            usid = f[1].strip()
            if usid not in headers:
                continue
            entity = f[7].strip()
            personal = " ".join(x for x in (f[8].strip(), f[9].strip(), f[10].strip(), f[11].strip()) if x)
            name = entity or personal
            street, city, state, zip_code = f[15].strip(), f[16].strip(), f[17].strip(), f[18].strip()
            if state == STATE:
                entities[usid] = {**headers[usid], "name": name, "street": street,
                                  "city": city, "state": state, "zip": zip_code,
                                  "county": "", "lat": None, "lon": None}

    records = list(entities.values())
    print(f"Indiana active licenses with Indiana mailing addresses: {len(records)}", flush=True)
    cache = json.loads(CACHE_FILE.read_text()) if CACHE_FILE.exists() else {}
    pending = {}
    for r in records:
        address = ", ".join(x for x in (r["street"], r["city"], r["state"], r["zip"]) if x)
        key = address_key(address)
        if not address or not r["street"] or "po box" in r["street"].lower():
            continue
        if key in cache:
            r.update(cache[key])
        else:
            pending[key] = address

    print(f"Unique mailing addresses to geocode: {len(pending)}", flush=True)
    for i, (key, address) in enumerate(pending.items(), 1):
        value = {"lat": None, "lon": None, "county": ""}
        try:
            res = session.get(
                "https://geocoding.geo.census.gov/geocoder/geographies/onelineaddress",
                params={"address": address, "benchmark": "Public_AR_Current",
                        "vintage": "Current_Current", "format": "json",
                        "layers": "Counties"},
                timeout=35)
            res.raise_for_status()
            result = res.json().get("result", {})
            matches = result.get("addressMatches", [])
            if matches:
                match = matches[0]
                xy = match.get("coordinates", {})
                value["lat"], value["lon"] = xy.get("y"), xy.get("x")
                geos = match.get("geographies", {})
                counties = geos.get("Counties", [])
                if counties:
                    value["county"] = re.sub(r"\s+County$", "", counties[0].get("NAME", ""), flags=re.I)
            cache[key] = value
        except Exception as exc:
            print(f"Geocoder issue for {address}: {exc}", flush=True)
            cache[key] = value
        if i % 100 == 0:
            CACHE_FILE.write_text(json.dumps(cache, separators=(",", ":")))
            print(f"Geocoded {i}/{len(pending)}", flush=True)
        time.sleep(0.15)

    for r in records:
        address = ", ".join(x for x in (r["street"], r["city"], r["state"], r["zip"]) if x)
        key = address_key(address)
        if key in cache:
            r.update(cache[key])

    # Never publish geocodes outside Indiana. FCC mailing addresses are not
    # transmitter locations, and malformed/out-of-state matches must not become map pins.
    for r in records:
        lat, lon = r.get("lat"), r.get("lon")
        if lat is not None and lon is not None and not (37.7 <= float(lat) <= 41.8 and -88.1 <= float(lon) <= -84.7):
            r["lat"], r["lon"], r["county"] = None, None, ""

    CACHE_FILE.write_text(json.dumps(cache, separators=(",", ":")))
    records.sort(key=lambda r: r["call_sign"])
    if len(records) < 1000:
        raise RuntimeError(f"Refusing to publish unexpectedly small FCC dataset: {len(records)} records")
    callsigns = [r["call_sign"] for r in records]
    if len(callsigns) != len(set(callsigns)):
        raise RuntimeError("Refusing to publish duplicate FCC call signs")
    OUT_FILE.write_text(json.dumps({
        "source": ZIP_URL,
        "updated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "count": len(records), "mapped_count": sum(r["lat"] is not None and r["lon"] is not None for r in records),
        "records": records
    }, separators=(",", ":")))
    print(f"Wrote {len(records)} Indiana licenses; {sum(r['lat'] is not None and r['lon'] is not None for r in records)} have address coordinates.", flush=True)

if __name__ == "__main__":
    main()
