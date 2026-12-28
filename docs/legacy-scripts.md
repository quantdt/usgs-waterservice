# Legacy scripts

The three scripts in [`legacy/`](../legacy/) stand in for the kind of code that agencies, consultants and researchers wrote against WaterServices: a request built from a few query parameters, a parser for the response, and a summary written to CSV. **QDT wrote them for this project; they are not USGS code.**

Each script was changed in one way for the showcase: `--raw-in FILE` reads a saved response instead of calling the service, so the script still runs after February 22, 2027. Each script is split into the same steps, which the capture tool and the tests call directly:

| Step | What it does |
| --- | --- |
| `build_request()` | Returns the service URL and query parameters |
| `fetch()` | Calls WaterServices and returns the raw response |
| `parse(raw)` | Turns the raw response into one row per value |
| `summarize(rows)` | Produces the script's output table |

All three ask for the same three gages: 01631000, 02037500 and 01668000. Their replacements are described in [Migrated scripts](migrated-scripts.md).

## `daily_flow.py`: annual streamflow from daily values (`/dv`)

**Request:** `https://waterservices.usgs.gov/nwis/dv/` with

| Parameter | Value | Meaning |
| --- | --- | --- |
| `format` | `json` | WaterML-JSON |
| `sites` | `01631000,02037500,01668000` | All three gages in one request |
| `parameterCd` | `00060` | Discharge, cubic feet per second |
| `statCd` | `00003` | Daily mean |
| `startDT`, `endDT` | `2014-10-01`, `2024-09-30` | Water years 2015–2024 |
| `siteStatus` | `all` | Active and inactive gages |

**Parsing:** for each time series, the gage number comes from `sourceInfo.siteCode`, the date from the first 10 characters of each value's `dateTime`, and the value as a number. The series' `noDataValue` (−999999) becomes a missing value. Qualifier codes (`A` for approved, `e` for estimated) are kept.

**Output** (`daily_flow_summary.csv`), one row per gage and water year:

| Column | Meaning |
| --- | --- |
| `site_no` | Gage number |
| `water_year` | October to September, named for the year it ends |
| `days` | Days with a value |
| `mean_cfs` | Mean daily discharge, rounded to 0.1 |
| `max_cfs` | Highest daily mean |
| `min_7day_mean_cfs` | Lowest 7-day moving average within the water year, rounded to 0.1 |
| `percent_approved` | Share of days with qualifier `A` |

## `continuous.py`: daily peaks from 15-minute readings (`/iv`)

**Request:** `https://waterservices.usgs.gov/nwis/iv/` with

| Parameter | Value | Meaning |
| --- | --- | --- |
| `format` | `json` | WaterML-JSON |
| `sites` | `01631000,02037500,01668000` | All three gages in one request |
| `parameterCd` | `00060,00065` | Discharge (ft³/s) and gage height (ft) |
| `startDT` | `2024-04-01T00:00-04:00` | April 1, 2024, midnight Eastern Daylight Time |
| `endDT` | `2024-04-30T23:59-04:00` | April 30, 2024, 23:59 EDT |
| `siteStatus` | `all` | Active and inactive gages |

**Parsing:** one row per reading, keeping the gage, parameter, method ID, the `dateTime` exactly as reported (local time with a UTC offset, such as `2024-04-01T00:00:00.000-04:00`), the value and the qualifiers.

**Output** (`continuous_daily_summary.csv`), one row per gage, parameter, method and day:

| Column | Meaning |
| --- | --- |
| `site_no`, `parameter_cd`, `method_id` | Which series |
| `date` | Calendar day in the gage's local time, taken from the reported `dateTime` |
| `readings` | Number of readings that day (96 for a full day of 15-minute data) |
| `max_value`, `min_value` | Highest and lowest reading that day |

**Known behavior:** WaterServices returned readings from March 31 23:00 to April 30 22:45 EDT, one hour earlier than asked. So the output has a March 31 row with 4 readings and an April 30 row with 92. This is kept as is, because it is what the legacy script really produced. See [Findings](findings.md).

## `site_info.py`: gage descriptions (`/site`)

**Request:** `https://waterservices.usgs.gov/nwis/site/` with `format=rdb`, `sites=01631000,02037500,01668000`, `siteOutput=expanded` and `siteStatus=all`.

**Parsing:** RDB is tab-separated text. Lines starting with `#` are comments; the first remaining line holds the column names, and the next gives each column's width and type, which the script skips. All values are kept as text, exactly as written.

**Output** (`site_info.csv`), one row per gage, with the WaterServices field names:

| Column | Meaning | Example (01631000) |
| --- | --- | --- |
| `site_no` | Gage number | `01631000` |
| `station_nm` | Gage name | `S F SHENANDOAH RIVER AT FRONT ROYAL, VA` |
| `dec_lat_va`, `dec_long_va` | Latitude and longitude, decimal degrees | `38.91400059`, `-78.21083388` |
| `dec_coord_datum_cd` | Datum of those coordinates | `NAD83` |
| `state_cd`, `county_cd` | State and county FIPS codes | `51`, `187` |
| `huc_cd` | Hydrologic unit code, 8 digits | `02070005` |
| `drain_area_va` | Drainage area, square miles | `1634` |
| `alt_va` | Gage datum altitude, feet | ` 468.69` (with a leading space, as WaterServices sends it) |
| `alt_datum_cd` | Datum of the altitude | `NAVD88` |

## Running a legacy script

While WaterServices is still up:

```
python -m legacy.daily_flow --out daily_flow_summary.csv
```

At any time, from a saved response:

```
python -m legacy.daily_flow --raw-in captures/2026-12-28-local/raw/legacy_dv.json --out daily_flow_summary.csv
```
