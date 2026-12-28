# Migration guide (draft)

This is a draft of a runbook that you can use again. It tells how to move WaterServices code to the USGS Water Data APIs. It covers the three services that this project uses (`/dv`, `/iv` and `/site`). The mark *(observed)* shows what the saved responses of this project contain (capture `2026-12-28-local`). The other information comes from the [USGS migration guide](https://api.waterdata.usgs.gov/docs/ogcapi/migration/). The [migrated scripts](migrated-scripts.md) are worked examples of each step, and the [comparison report](comparison.md) shows the result.

## Services

| WaterServices | Water Data API (OGC API – Features) |
| --- | --- |
| `https://waterservices.usgs.gov/nwis/dv/` | `https://api.waterdata.usgs.gov/ogcapi/v1/collections/daily/items` |
| `https://waterservices.usgs.gov/nwis/iv/` | `https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/items` |
| `https://waterservices.usgs.gov/nwis/site/` | `https://api.waterdata.usgs.gov/ogcapi/v1/collections/monitoring-locations/items/USGS-<gage>` |

The format of the response changes from WaterML-JSON or RDB to GeoJSON. A GeoJSON response is a `FeatureCollection`. Each item in its `features` holds one value or one monitoring location. The fields of the item are in `properties`.

## Query parameters

| WaterServices | Water Data API | Notes |
| --- | --- | --- |
| `format=json` or `format=rdb` | `f=json` | The API also gives CSV and HTML |
| `sites=01631000` | `monitoring_location_id=USGS-01631000` | The ID includes the agency code. This project asks for one gage in each request |
| `parameterCd=00060` | `parameter_code=00060` | The same codes. This project asks for one parameter in each request for continuous data |
| `statCd=00003` | `statistic_id=00003` | The same codes |
| `startDT=...&endDT=...` | `time=<start>/<end>` | An ISO 8601 interval. For continuous data, give the times in UTC |
| *(none)* | `limit=10000` | The number of records on each page |

## Responses

| Topic | WaterServices | Water Data API |
| --- | --- | --- |
| One record | A full time series, with its values in a list | One value (daily or continuous) or one location |
| Values | Text, for example `"12300"`. A `noDataValue` of −999999 shows that there is no value | Text, for example `"12300"` *(observed)*. Change the text to numbers in your code |
| Daily dates | `2024-09-28T00:00:00.000` | `2024-09-28` *(observed)* |
| Continuous times | Local time with offset: `2024-04-01T00:00:00.000-04:00` | UTC: `2024-04-01T04:00:00+00:00` *(observed)* |
| Sequence | The oldest value first | **There is no fixed sequence.** The daily records came in a random sequence *(observed)*. Always put the records in sequence |
| Pages | All the data in one response | Pages of a maximum of `limit` records. Follow the `links` item with `rel` `next` until there is no `next` item |
| Approval | Qualifier code `A` (approved) or `P` (provisional) on each value | A separate field, `approval_status`: `Approved` *(observed)* |
| Other flags | Qualifier codes, for example `e` (estimated) | A `qualifier` list of words, for example `ESTIMATED`, `ICE`, `EQUIP`, `MAINT` and `FORCEINTERPOLATION`, or `null` *(observed)* |

## Gage description fields

This table shows the `/site` fields that `legacy/site_info.py` uses, and their equivalents in the new monitoring-location record *(observed for 01631000)*:

| WaterServices field | Example | Water Data API field | Example | Important |
| --- | --- | --- | --- | --- |
| `site_no` | `01631000` | `monitoring_location_number` (and `id`) | `01631000` (`USGS-01631000`) | |
| `station_nm` | `S F SHENANDOAH RIVER AT FRONT ROYAL, VA` | `monitoring_location_name` | The same | |
| `dec_lat_va`, `dec_long_va` | `38.91400059`, `-78.21083388` | `geometry.coordinates` | `[-78.2108338816366, 38.9140005900266]` | **The longitude is first.** The numbers agree to the 8 decimal places that WaterServices gives |
| `dec_coord_datum_cd` | `NAD83` | *(not in the record)* | | `original_horizontal_datum` is `NAD27`. That is the datum of the original survey, and not the datum of these coordinates |
| `state_cd` | `51` | `state_code` | `51` | The record also gives `state_name` |
| `county_cd` | `187` | `county_code` | `187` | The record also gives `county_name` |
| `huc_cd` | `02070005` (8 digits) | `hydrologic_unit_code` | `020700051004` (12 digits) | **A different precision.** The first 8 digits agree |
| `drain_area_va` | `1634` (text) | `drainage_area` | `1634.0` (number) | |
| `alt_va` | ` 468.69` (text, with a space before it) | `altitude` | `468.69` (number) | |
| `alt_datum_cd` | `NAVD88` | `vertical_datum` | `NAVD88` | The record also gives `vertical_datum_name` |

## API keys

The new APIs operate without a key, but with a lower limit for each hour. A free key from [api.waterdata.usgs.gov/signup](https://api.waterdata.usgs.gov/signup/) gives a higher limit. Send the key in the `X-Api-Key` header, and not in the `api_key` query parameter. Then the key is never in a URL, a log or a saved file ([USGS](https://api.waterdata.usgs.gov/docs/ogcapi/keys/)).

## Procedure to migrate a script

1. **Save the old outputs first**, while WaterServices operates. Save the raw responses and the results of the script, with checksums.
2. Select a past period with approved data, because USGS will not change approved data.
3. **Find the new parameters for each request** in the tables above. If necessary, make one request for each gage and each parameter.
4. **Get all the pages.** Follow the `next` links until there are no more links.
5. **Change the types.** Change the values from text to numbers. Change the dates and times to date types.
6. **Change the times.** Continuous times are in UTC. Select the time zone for the days of the script. Change the times to that zone before you put them into days.
7. **Put each result in sequence.**
8. **Find the flags.** Get the approval from `approval_status`. Get the other flags from the `qualifier` list.
9. **Compare** the migrated output with the saved legacy output, value by value. Explain each difference before you use the new script.

## Problems that this project found

- **The old service for continuous data sent a different window from the request.** The request was for April 1 00:00 to April 30 23:59 EDT. The service sent March 31 23:00 to April 30 22:45 EDT. So a migrated script that asks for the correct window gives different numbers for the first day and the last day. Refer to [Results](findings.md).
- **Results in a random sequence.** The daily records did not come in the sequence of their dates.
- **The watershed codes have a different length**, 12 digits and not 8.
- **The sequence of the coordinates changed.** GeoJSON gives the longitude first.
