# Indiana GMRS Map

Interactive statewide directory/map of active Indiana GMRS licenses from the FCC ULS public-access database.

## What it does
- Leaflet map with street, topographic, and satellite basemaps (no Google Maps API key).
- Marker clustering and click-through FCC license details.
- Search by callsign, licensee name, mailing address, city, ZIP, and county.
- Weekly scheduled FCC source refresh using GitHub Actions.

## Important location/privacy note
The FCC ULS file contains licensee mailing addresses. A mailing address is **not** a verified radio/transmitter location. PO boxes and addresses that cannot be geocoded will not have a map marker. The site displays public FCC mailing information; consider the privacy implications before sharing it.

## Data source
FCC ULS GMRS complete license download: https://data.fcc.gov/download/pub/uls/complete/l_gmrs.zip
FCC ULS records are pipe-delimited and include license header (HD) and entity/address (EN) tables. The parser joins them using the unique system identifier.

## Deployment
GitHub Pages can host this static site. The workflow in `.github/workflows/update-data.yml` refreshes `data/indiana_gmrs.json` weekly.
