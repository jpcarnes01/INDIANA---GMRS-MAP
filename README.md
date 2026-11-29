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

## Weekly net submissions and verification

Weekly schedules are public to view. Anyone can submit a new net or suggest an edit without creating an account or signing in. New listings and proposed edits are stored separately as pending submissions and display **Needs Verification** on the calendar. They do not change the official calendar until the site administrator approves them.

Only the site administrator can verify or reject submissions. The administrator signs in with the email magic-link control in the Net Schedules tab; the admin permission is stored in Supabase `app_metadata` and enforced by Row Level Security. Public visitors cannot insert directly into the published `Weekly_Nets` table, edit verified listings, or approve/reject submissions.

The submission workflow uses the `weekly_net_submissions` table. Public access is limited to submitting proposals and reading pending submissions needed for calendar status labels. Only the administrator can review all submissions and publish approved additions or edits. Existing verified weekly nets are retained when this workflow is enabled.
