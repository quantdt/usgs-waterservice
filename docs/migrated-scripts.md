# Migrated scripts

The three scripts in [`migrated/`](../migrated/) do the same jobs as the [legacy scripts](legacy-scripts.md), using the USGS Water Data APIs instead of WaterServices. Each writes the same output file, so anything downstream keeps working. The [comparison report](comparison.md) checks their outputs against the saved legacy outputs and explains every difference.

Each migrated script keeps the legacy script's summary rules and changes only how data is requested and read. Like the legacy scripts, each can run live or from a saved capture:

```
python -m migrated.daily_flow --out daily_flow_summary.csv
python -m migrated.daily_flow --raw-dir captures/2026-12-28-actions/raw --out daily_flow_summary.csv
```

## The shared client: `waterdata.py`

[`migrated/waterdata.py`](../migrated/waterdata.py) holds what all three scripts need from the new APIs:

- **The API key**, read from the `USGS_API_KEY` environment variable and sent in the `X-Api-Key` header, never in a URL.
- **Retries** for rate limits (HTTP 429) and server errors, with a growing wait. Certificate errors are not retried.
- **Paging**: it follows each response's `next` link until there is none, asking for up to 10,000 records a page.
- **Saved responses**: `saved_pages()` reads a capture's `raw/` files in name order, so the scripts run the same way offline.

## `daily_flow.py`: annual streamflow from daily values

**Requests:** one per gage, to `collections/daily/items`:

| Parameter | Value |
| --- | --- |
| `monitoring_location_id` | `USGS-01631000` (and the other two gages) |
| `parameter_code` | `00060` (discharge) |
| `statistic_id` | `00003` (daily mean) |
| `time` | `2014-10-01/2024-09-30` |

**What changed from the legacy script:**

- one request per gage instead of one for all three;
- each day is a separate GeoJSON feature, with the value as text, converted to a number;
- records are sorted, because the API returned them in no date order;
- "approved" comes from `approval_status` instead of the qualifier code `A`.

**Result:** the output is identical to the legacy output, all 30 rows.

## `continuous.py`: daily peaks from 15-minute readings

**Requests:** one per gage and parameter (discharge `00060` and gage height `00065`), to `collections/continuous/items`, with `time` set to the requested window converted to UTC: `2024-04-01T04:00:00Z/2024-05-01T03:59:00Z`.

**What changed from the legacy script:**

- **Time zones.** The new API gives times in UTC. The script converts the window to UTC for the request, and converts each reading back to Eastern time (`America/New_York`, which handles daylight saving) before counting it toward a day. All three gages are in Virginia, and their monitoring-location records say they use daylight saving time.
- **The window is applied exactly**, April 1 00:00 to April 30 23:59 Eastern. Because WaterServices returned that window one hour early, the legacy output has a March 31 row and only 92 readings on April 30. The migrated output has no March 31 row and 96 readings on April 30. The day's highest and lowest readings are the same in both.
- **Series identifiers.** WaterServices named each series by a numeric method ID. The new API uses a `time_series_id`, so the migrated output has a `time_series_id` column in its place.

## `site_info.py`: gage descriptions

**Requests:** one per gage, to `collections/monitoring-locations/items/USGS-<gage>`.

**What changed from the legacy script:** every field is renamed. The script maps them back to the WaterServices names, so downstream reports can read the output unchanged:

| Output column | Comes from | Note |
| --- | --- | --- |
| `site_no` | `monitoring_location_number` | |
| `station_nm` | `monitoring_location_name` | |
| `dec_lat_va`, `dec_long_va` | `geometry.coordinates` | GeoJSON gives longitude first. Full precision is kept |
| `dec_coord_datum_cd` | *(none)* | Left empty: the new API gives no datum for these coordinates, and guessing one would be wrong |
| `state_cd`, `county_cd` | `state_code`, `county_code` | |
| `huc_cd` | first 8 digits of `hydrologic_unit_code` | The new code has 12 digits; the first 8 match the old code |
| `drain_area_va` | `drainage_area` | Written without a trailing `.0`, as WaterServices did |
| `alt_va` | `altitude` | Same number, without the leading space WaterServices added |
| `alt_datum_cd` | `vertical_datum` | |

**Result:** the values agree. The differences are extra decimal places in the coordinates, the empty coordinate datum, and the leading space in the old altitude. Each is explained in the [comparison report](comparison.md).

## Choices that were made on purpose

- **No new dependencies.** The scripts use `requests` and pandas directly, so every request is visible in the code. The USGS `dataretrieval` package wraps the same APIs and is a reasonable alternative.
- **Same output files.** Downstream users should not have to change anything except where they get the file from.
- **Fix, don't copy, the old quirk.** The migrated continuous script asks for and applies the window the legacy script meant to ask for. The one-hour difference is explained, not reproduced.
