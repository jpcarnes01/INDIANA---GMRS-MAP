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

## Weekly net organizer accounts and permissions

Weekly schedules are public to view. Publishing, editing, and deleting require an organizer to sign in using the email magic-link control on the Net Schedules tab. Each new listing is tagged with that signed-in Supabase Auth user ID. Row-level security allows an organizer to update or delete only rows with their own `owner_id`; other users can still view the calendar but cannot change another organizer's listings.

To enable this:
1. In Supabase, open **Authentication → Providers → Email** and make sure Email sign-in is enabled.
2. Open **Authentication → URL Configuration** and add `https://jpcarnes01.github.io/INDIANA---GMRS-MAP/` to the allowed redirect URLs.
3. Open **SQL Editor**, paste and run the complete contents of [`supabase/weekly_nets_owner_security.sql`](supabase/weekly_nets_owner_security.sql).
4. Visit the Net Schedules tab, enter your email, and click **Email Me a Sign-In Link**. Open the link from the same browser/device.
5. After signing in, new weekly nets you publish will be editable and deletable only by that account.

Existing weekly-net rows are intentionally left with a NULL `owner_id`. They remain visible but cannot be edited or deleted by ordinary users because there is no trustworthy record of who originally submitted them. An administrator can assign ownership after verifying the original organizer.
