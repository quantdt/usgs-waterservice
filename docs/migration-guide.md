# Migration guide (draft)

This is a draft of the reusable runbook for moving WaterServices code to the USGS Water Data APIs. It covers the three services this project uses (`/dv`, `/iv` and `/site`). Everything marked *observed* was seen in this project's saved responses (capture `2026-12-28-local`); the rest follows the [USGS migration guide](https://api.waterdata.usgs.gov/docs/ogcapi/migration/). The [migrated scripts](migrated-scripts.md) are worked examples of every step, and the [comparison report](comparison.md) shows the result.

## Services

| WaterServices | Water Data API (OGC API – Features) |
| --- | --- |
| `https://waterservices.usgs.gov/nwis/dv/` | `https://api.waterdata.usgs.gov/ogcapi/v1/collections/daily/items` |
| `https://waterservices.usgs.gov/nwis/iv/` | `https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/items` |
| `https://waterservices.usgs.gov/nwis/site/` | `https://api.waterdata.usgs.gov/ogcapi/v1/collections/monitoring-locations/items/USGS-<gage>` |

The response changes from WaterML-JSON or RDB to GeoJSON: a `FeatureCollection` whose `features` each hold one value, or one monitoring location, with its fields under `properties`.

## Query parameters

| WaterServices | Water Data API | Notes |
| --- | --- | --- |
| `format=json` or `format=rdb` | `f=json` | CSV and HTML are also offered |
| `sites=01631000` | `monitoring_location_id=USGS-01631000` | The agency code is part of the ID. This project asks for one gage per request |
| `parameterCd=00060` | `parameter_code=00060` | Same codes. This project asks for one parameter per continuous request |
| `statCd=00003` | `statistic_id=00003` | Same codes |
| `startDT=...&endDT=...` | `time=<start>/<end>` | An ISO 8601 interval. For continuous data, give the times in UTC |
| *(none)* | `limit=10000` | Records per page |

## Responses

| Topic | WaterServices | Water Data API |
| --- | --- | --- |
| One record is | A whole time series, with its values in a list | One value (daily or continuous) or one location |
| Values | Text, such as `"12300"`, with a `noDataValue` of −999999 for missing | Text, such as `"12300"` *(observed)*. Convert to numbers explicitly |
| Daily dates | `2024-09-28T00:00:00.000` | `2024-09-28` *(observed)* |
| Continuous times | Local time with offset: `2024-04-01T00:00:00.000-04:00` | UTC: `2024-04-01T04:00:00+00:00` *(observed)* |
| Order | Oldest first | **Not guaranteed.** Daily records came back in no date order *(observed)*; always sort |
| Paging | Everything in one response | Pages of up to `limit` records; follow the `links` entry with `rel` `next` until there is none |
| Approval | Qualifier code `A` (approved) or `P` (provisional) on each value | A separate `approval_status` field: `Approved` *(observed)* |
| Other flags | Qualifier codes such as `e` (estimated) | A `qualifier` list of words, such as `ESTIMATED`, `ICE`, `EQUIP`, `MAINT`, `FORCEINTERPOLATION`, or `null` *(observed)* |

## Gage description fields

How the `/site` fields used by `legacy/site_info.py` appear in the new monitoring-location record *(observed for 01631000)*:

| WaterServices field | Example | Water Data API field | Example | Watch for |
| --- | --- | --- | --- | --- |
| `site_no` | `01631000` | `monitoring_location_number` (and `id`) | `01631000` (`USGS-01631000`) | |
| `station_nm` | `S F SHENANDOAH RIVER AT FRONT ROYAL, VA` | `monitoring_location_name` | same | |
| `dec_lat_va`, `dec_long_va` | `38.91400059`, `-78.21083388` | `geometry.coordinates` | `[-78.2108338816366, 38.9140005900266]` | **Longitude comes first.** The numbers agree to the 8 decimals WaterServices gives |
| `dec_coord_datum_cd` | `NAD83` | *(not in the record)* | | `original_horizontal_datum` is `NAD27`: that is the datum of the original survey, not of these coordinates |
| `state_cd` | `51` | `state_code` | `51` | `state_name` is also given |
| `county_cd` | `187` | `county_code` | `187` | `county_name` is also given |
| `huc_cd` | `02070005` (8 digits) | `hydrologic_unit_code` | `020700051004` (12 digits) | **Different precision.** The first 8 digits match |
| `drain_area_va` | `1634` (text) | `drainage_area` | `1634.0` (number) | |
| `alt_va` | ` 468.69` (text, leading space) | `altitude` | `468.69` (number) | |
| `alt_datum_cd` | `NAVD88` | `vertical_datum` | `NAVD88` | `vertical_datum_name` is also given |

## API keys

The new APIs work without a key at a lower hourly limit. A free key from [api.waterdata.usgs.gov/signup](https://api.waterdata.usgs.gov/signup/) raises it. Send it in the `X-Api-Key` header rather than the `api_key` query parameter, so it never appears in URLs, logs or saved files ([USGS](https://api.waterdata.usgs.gov/docs/ogcapi/keys/)).

## Steps to migrate a script

1. **Save the old outputs first**, while WaterServices still answers: the raw responses and the script's results, with checksums. Choose a past period with approved data, so it will not be revised.
2. **Map each request** with the tables above. Split multi-gage and multi-parameter requests if needed.
3. **Handle paging**: follow `next` links until there are none.
4. **Convert types**: values from text to numbers, dates and times to proper date types.
5. **Convert times**: continuous times arrive in UTC. Decide which time zone the script's days are counted in, and convert before grouping by day.
6. **Sort** every result.
7. **Map flags**: approval from `approval_status`, other flags from the `qualifier` list.
8. **Compare** the migrated output with the saved legacy output, value by value, and explain every difference before switching over.

## Pitfalls seen in this project

- **The old continuous service returned a different window than asked.** Asked for April 1 00:00 to April 30 23:59 EDT, it returned March 31 23:00 to April 30 22:45 EDT. A migrated script that asks for the right window will not reproduce the legacy numbers on the first and last days. See [Findings](findings.md).
- **Unsorted results.** The daily records came back out of date order.
- **Watershed codes changed length**, from 8 to 12 digits.
- **Coordinate order flipped**: GeoJSON gives longitude first.
