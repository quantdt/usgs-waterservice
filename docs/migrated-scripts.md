# Migrated scripts

The three scripts in [`migrated/`](../migrated/) do the same work as the [legacy scripts](legacy-scripts.md), but they use the USGS Water Data APIs and not WaterServices. Each script writes the same output file, so the programs that use the files continue to operate. The [comparison report](comparison.md) compares their outputs with the saved legacy outputs, and it explains each difference.

Each migrated script keeps the summary rules of the legacy script. It changes only how it asks for the data and how it reads the data. The migrated scripts can use the live APIs or a saved capture, as the legacy scripts can:

```
python -m migrated.daily_flow --out daily_flow_summary.csv
python -m migrated.daily_flow --raw-dir captures/2026-12-28-actions/raw --out daily_flow_summary.csv
```

## The shared client: `waterdata.py`

[`migrated/waterdata.py`](../migrated/waterdata.py) contains the functions that the three scripts need for the new APIs:

- **The API key.** It reads the key from the `USGS_API_KEY` environment variable and sends it in the `X-Api-Key` header. It never puts the key in a URL.
- **Retries.** If a request fails because of a rate limit (HTTP 429) or a server error, it waits and tries again. Each wait is longer than the wait before it. It does not try again after a certificate error.
- **Pages.** It asks for a maximum of 10,000 records on each page. It follows the `next` link of each response until there is no `next` link.
- **Saved responses.** `saved_pages()` reads the `raw/` files of a capture in the sequence of their names. So the scripts operate the same way without a network connection.

## `daily_flow.py`: annual streamflow from daily values

**Requests:** one request for each gage, to `collections/daily/items`:

| Parameter | Value |
| --- | --- |
| `monitoring_location_id` | `USGS-01631000` (and the other two gages) |
| `parameter_code` | `00060` (discharge) |
| `statistic_id` | `00003` (daily mean) |
| `time` | `2014-10-01/2024-09-30` |

**Changes from the legacy script:**

- It sends one request for each gage, not one request for the three gages.
- Each day is a separate GeoJSON feature. The value is text, and the script changes it to a number.
- The script puts the records in sequence by date, because the API sent them in a random sequence.
- The status "approved" comes from `approval_status`, and not from the qualifier code `A`.

**Result:** the output is identical to the legacy output, in all 30 rows.

## `continuous.py`: daily peaks from 15-minute readings

**Requests:** one request for each gage and parameter (discharge `00060` and gage height `00065`), to `collections/continuous/items`. The `time` parameter is the requested window in UTC: `2024-04-01T04:00:00Z/2024-05-01T03:59:00Z`.

**Changes from the legacy script:**

- **Time zones.** The new API gives times in UTC. The script changes the window to UTC for the request. Then it changes each reading back to Eastern time before it counts the reading for a day. It uses the time zone `America/New_York`, which includes daylight saving time. The three gages are in Virginia, and their monitoring-location records say that they use daylight saving time.
- **The script uses exactly the requested window**, April 1 00:00 to April 30 23:59 Eastern time. WaterServices sent that window one hour early. So the legacy output has a March 31 row, and only 92 readings on April 30. The migrated output has no March 31 row, and 96 readings on April 30. The highest reading and the lowest reading of each day are the same in the two outputs.
- **Series identifiers.** WaterServices used a numeric method ID as the name of each series. The new API uses a `time_series_id`. So the migrated output has a `time_series_id` column in place of the method ID.

## `site_info.py`: gage descriptions

**Requests:** one request for each gage, to `collections/monitoring-locations/items/USGS-<gage>`.

**Changes from the legacy script:** each field has a new name. The script gives each field its WaterServices name again. So the reports that use the output can read it with no changes:

| Output column | Source | Note |
| --- | --- | --- |
| `site_no` | `monitoring_location_number` | |
| `station_nm` | `monitoring_location_name` | |
| `dec_lat_va`, `dec_long_va` | `geometry.coordinates` | GeoJSON gives the longitude first. The script keeps all the decimal places |
| `dec_coord_datum_cd` | *(none)* | Empty. The new API gives no datum for these coordinates, and a guess can be wrong |
| `state_cd`, `county_cd` | `state_code`, `county_code` | |
| `huc_cd` | The first 8 digits of `hydrologic_unit_code` | The new code has 12 digits. The first 8 digits are the same as the old code |
| `drain_area_va` | `drainage_area` | The script does not write `.0` at the end, as WaterServices did not |
| `alt_va` | `altitude` | The same number, without the space that WaterServices added before it |
| `alt_datum_cd` | `vertical_datum` | |

**Result:** the values agree. The differences are the extra decimal places in the coordinates, the empty coordinate datum, and the space before the old altitude. The [comparison report](comparison.md) explains each difference.

## Decisions

- **No new dependencies.** The scripts use `requests` and pandas directly, so you can see each request in the code. The USGS `dataretrieval` package uses the same APIs, and you can also use it.
- **The same output files.** The users of the files must change only where they get the files.
- **Correct the old problem, and do not copy it.** The migrated script for 15-minute readings asks for the window that the legacy script intended. It also uses exactly that window. The comparison explains the one-hour difference, and the migrated script does not copy it.
