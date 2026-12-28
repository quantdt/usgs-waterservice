# Legacy scripts

The three scripts in [`legacy/`](../legacy/) are examples of the code that agencies, consultants and researchers wrote for WaterServices. Each script makes a request from some query parameters, reads the response, and writes a summary to a CSV file. **QDT wrote these scripts for this project. They are not USGS code.**

QDT made one change to each script for the showcase. With `--raw-in FILE`, the script reads a saved response and does not send a request to the service. So the script continues to run after February 22, 2027. Each script has the same steps, and the capture tool and the tests use these steps directly:

| Step | What it does |
| --- | --- |
| `build_request()` | Gives the service URL and the query parameters |
| `fetch()` | Sends the request to WaterServices and gives the raw response |
| `parse(raw)` | Changes the raw response into one row for each value |
| `summarize(rows)` | Makes the output table of the script |

The three scripts ask for the same three gages: 01631000, 02037500 and 01668000. [Migrated scripts](migrated-scripts.md) describes the scripts that replace them.

## `daily_flow.py`: annual streamflow from daily values (`/dv`)

**Request:** `https://waterservices.usgs.gov/nwis/dv/` with these parameters:

| Parameter | Value | Meaning |
| --- | --- | --- |
| `format` | `json` | WaterML-JSON |
| `sites` | `01631000,02037500,01668000` | The three gages in one request |
| `parameterCd` | `00060` | Discharge, cubic feet per second |
| `statCd` | `00003` | Daily mean |
| `startDT`, `endDT` | `2014-10-01`, `2024-09-30` | Water years 2015–2024 |
| `siteStatus` | `all` | Active gages and inactive gages |

**How the script reads the response:** for each time series, the gage number comes from `sourceInfo.siteCode`. The date comes from the first 10 characters of the `dateTime` of each value, and the script changes the value to a number. The `noDataValue` of the series (−999999) becomes an empty value. The script keeps the qualifier codes (`A` for approved, `e` for estimated).

**Output** (`daily_flow_summary.csv`), one row for each gage and water year:

| Column | Meaning |
| --- | --- |
| `site_no` | Gage number |
| `water_year` | October to September. Its name is the year in which it ends |
| `days` | The number of days that have a value |
| `mean_cfs` | Mean daily discharge, rounded to 0.1 |
| `max_cfs` | Highest daily mean |
| `min_7day_mean_cfs` | Lowest 7-day moving average in the water year, rounded to 0.1 |
| `percent_approved` | The percentage of days with the qualifier `A` |

## `continuous.py`: daily peaks from 15-minute readings (`/iv`)

**Request:** `https://waterservices.usgs.gov/nwis/iv/` with these parameters:

| Parameter | Value | Meaning |
| --- | --- | --- |
| `format` | `json` | WaterML-JSON |
| `sites` | `01631000,02037500,01668000` | The three gages in one request |
| `parameterCd` | `00060,00065` | Discharge (ft³/s) and gage height (ft) |
| `startDT` | `2024-04-01T00:00-04:00` | April 1, 2024, midnight Eastern Daylight Time |
| `endDT` | `2024-04-30T23:59-04:00` | April 30, 2024, 23:59 EDT |
| `siteStatus` | `all` | Active gages and inactive gages |

**How the script reads the response:** it makes one row for each reading. The row keeps the gage, the parameter, the method ID, the value and the qualifiers. It also keeps the `dateTime` exactly as the response gives it: local time with a UTC offset, for example `2024-04-01T00:00:00.000-04:00`.

**Output** (`continuous_daily_summary.csv`), one row for each gage, parameter, method and day:

| Column | Meaning |
| --- | --- |
| `site_no`, `parameter_cd`, `method_id` | The series |
| `date` | The calendar day in the local time of the gage, from the `dateTime` in the response |
| `readings` | The number of readings on that day (96 for a full day of 15-minute data) |
| `max_value`, `min_value` | The highest reading and the lowest reading on that day |

**Known behavior:** WaterServices sent readings from March 31 23:00 to April 30 22:45 EDT. That is one hour earlier than the request. So the output has a March 31 row with 4 readings, and an April 30 row with 92 readings. The project keeps this output as it is, because the legacy script made it. Refer to [Results](findings.md).

## `site_info.py`: gage descriptions (`/site`)

**Request:** `https://waterservices.usgs.gov/nwis/site/` with `format=rdb`, `sites=01631000,02037500,01668000`, `siteOutput=expanded` and `siteStatus=all`.

**How the script reads the response:** RDB is tab-separated text. A line that starts with `#` is a comment. The first line after the comments has the column names. The next line gives the width and type of each column, and the script does not use it. The script keeps all values as text, exactly as the response gives them.

**Output** (`site_info.csv`), one row for each gage, with the WaterServices field names:

| Column | Meaning | Example (01631000) |
| --- | --- | --- |
| `site_no` | Gage number | `01631000` |
| `station_nm` | Gage name | `S F SHENANDOAH RIVER AT FRONT ROYAL, VA` |
| `dec_lat_va`, `dec_long_va` | Latitude and longitude, in decimal degrees | `38.91400059`, `-78.21083388` |
| `dec_coord_datum_cd` | The datum of these coordinates | `NAD83` |
| `state_cd`, `county_cd` | State FIPS code and county FIPS code | `51`, `187` |
| `huc_cd` | Hydrologic unit code, 8 digits | `02070005` |
| `drain_area_va` | Drainage area, in square miles | `1634` |
| `alt_va` | Altitude of the gage datum, in feet | ` 468.69` (WaterServices adds a space before the number) |
| `alt_datum_cd` | The datum of the altitude | `NAVD88` |

## How to run a legacy script

While WaterServices operates, run this command:

```
python -m legacy.daily_flow --out daily_flow_summary.csv
```

At any time, you can run the script from a saved response:

```
python -m legacy.daily_flow --raw-in captures/2026-12-28-local/raw/legacy_dv.json --out daily_flow_summary.csv
```
