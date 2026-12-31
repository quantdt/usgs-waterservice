# Migration guide

This runbook tells how to move code from USGS WaterServices to the USGS Water Data APIs. You can use it again for your own scripts. It covers the three services that this project uses: daily values (`/dv`), instantaneous values (`/iv`) and site data (`/site`).

The mark *(observed)* shows information that the saved responses of this project contain (capture `2026-12-28-local`). The other information comes from the [USGS migration guide](https://api.waterdata.usgs.gov/docs/ogcapi/migration/) and from the documentation of the USGS packages. The [migrated scripts](migrated-scripts.md) are worked examples of each step, and the [comparison report](comparison.md) shows the result.

> **CAUTION:** Save the old outputs before WaterServices stops on February 22, 2027. After that date, nobody can get them again, and you cannot prove that the migrated code gives the same results.

## Before you start

USGS makes WaterServices slower in steps before it stops the service. The [Overview](index.md) gives the full schedule. These dates are the most important:

| Date | What occurs |
| --- | --- |
| January 11, 2027 | The delay on each request increases to 10 seconds |
| January 27, 2027 | First planned outage, approximately 24 hours |
| February 15, 2027 | Second planned outage, approximately 48 hours |
| February 22, 2027 | Shutdown |

Do steps 1 and 2 first, because they need WaterServices. You can do steps 3 to 9 after the shutdown, because they use the saved outputs.

## Step 1: Find the code that uses WaterServices

1. Search your code for the WaterServices address and for the old functions of the USGS packages.
2. Make a list of each script, the service that it uses, and the people who use its output.

This command finds most uses:

```
grep -rnE "waterservices\.usgs\.gov|readNWIS|dataretrieval(\.| import )nwis" .
```

**If your code uses a USGS package**, these are the replacements:

| Package | Old function or module (WaterServices) | New function (Water Data APIs) |
| --- | --- | --- |
| `dataRetrieval` (R) | `readNWISdv` | `read_waterdata_daily` |
| `dataRetrieval` (R) | `readNWISuv` | `read_waterdata_continuous` |
| `dataRetrieval` (R) | `readNWISsite` | `read_waterdata_monitoring_location` |
| `dataretrieval` (Python) | The `nwis` module | The `waterdata` module: `get_daily`, `get_continuous`, `get_monitoring_locations` |

The R functions come from the [dataRetrieval status page](https://water.code-pages.usgs.gov/dataRetrieval/articles/Status.html). For Python, version 1.5.0 of `dataretrieval` (December 2, 2026) removed the `nwis` module. If your code imports `nwis` from that version, the import fails with a message that gives the replacement. Older versions of the package still use WaterServices, so they stop operation on February 22, 2027.

## Step 2: Save the old outputs

1. Select a past period that has only approved data. USGS does not change approved data.
2. Run each old script, and save its raw responses and its results.
3. Calculate a SHA-256 checksum for each file, and keep the checksums with the files.
4. On the same day, save the responses of the new API for the same gages and periods.
5. Commit the files to a repository. Then the commit history shows when you saved them.

[The saved evidence](evidence.md) tells how this project does these steps. The tool [`capture/capture.py`](../capture/capture.py) is an example that you can copy.

## Step 3: Get an API key

The new APIs operate without a key, but with a lower limit for each hour. A free key from [api.waterdata.usgs.gov/signup](https://api.waterdata.usgs.gov/signup/) gives a higher limit. With the key of this project, the API gave a limit of 1,000 requests each hour *(observed)*.

1. Send the key in the `X-Api-Key` header ([USGS](https://api.waterdata.usgs.gov/docs/ogcapi/keys/)).
2. Do not send the key in the `api_key` query parameter. Then the key is not in a URL, a log or a saved file.
3. Keep the key in a secret store, for example a GitHub Actions secret. Refer to [Keys and data](security.md).

## Step 4: Change the requests

Use these tables to find the new address and the new parameters for each request.

| WaterServices | Water Data API (OGC API – Features) |
| --- | --- |
| `https://waterservices.usgs.gov/nwis/dv/` | `https://api.waterdata.usgs.gov/ogcapi/v1/collections/daily/items` |
| `https://waterservices.usgs.gov/nwis/iv/` | `https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/items` |
| `https://waterservices.usgs.gov/nwis/site/` | `https://api.waterdata.usgs.gov/ogcapi/v1/collections/monitoring-locations/items/USGS-<gage>` |

| WaterServices | Water Data API | Notes |
| --- | --- | --- |
| `format=json` or `format=rdb` | `f=json` | The API also gives CSV and HTML |
| `sites=01631000` | `monitoring_location_id=USGS-01631000` | The ID includes the agency code. This project asks for one gage in each request |
| `parameterCd=00060` | `parameter_code=00060` | The same codes. This project asks for one parameter in each request for continuous data |
| `statCd=00003` | `statistic_id=00003` | The same codes |
| `startDT=...&endDT=...` | `time=<start>/<end>` | An ISO 8601 interval. For continuous data, give the times in UTC |
| *(none)* | `limit=10000` | The number of records on each page |

One query can get a maximum of three years of continuous data ([USGS migration guide](https://api.waterdata.usgs.gov/docs/ogcapi/migration/)). For a longer period, send one query for each part of the period.

## Step 5: Change how the code reads the responses

The format of the response changes from WaterML-JSON or RDB to GeoJSON. A GeoJSON response is a `FeatureCollection`. Each item in its `features` holds one value or one monitoring location. The fields of the item are in `properties`.

| Topic | WaterServices | Water Data API |
| --- | --- | --- |
| One record | A full time series, with its values in a list | One value (daily or continuous) or one location |
| Values | Text, for example `"12300"`. A `noDataValue` of −999999 shows that there is no value | Text, for example `"12300"` *(observed)*. Change the text to numbers in your code |
| Daily dates | `2024-09-28T00:00:00.000` | `2024-09-28` *(observed)* |
| Continuous times | Local time with offset: `2024-04-01T00:00:00.000-04:00` | UTC: `2024-04-01T04:00:00+00:00` *(observed)* |
| Sequence | The oldest value first | **There is no fixed sequence.** The daily records came in a random sequence *(observed)* |
| Pages | All the data in one response | Pages of a maximum of `limit` records. Follow the `links` item with `rel` `next` until there is no `next` item |
| Approval | Qualifier code `A` (approved) or `P` (provisional) on each value | A separate field, `approval_status`: `Approved` *(observed)* |
| Other flags | Qualifier codes, for example `e` (estimated) | A `qualifier` list of words, for example `ESTIMATED`, `ICE`, `EQUIP`, `MAINT` and `FORCEINTERPOLATION`, or `null` *(observed)* |

Do these steps for each script:

1. **Get all the pages.** Follow the `next` links until there are no more links.
2. **Change the types.** Change the values from text to numbers, and the dates and times to date types.
3. **Change the times.** Change each UTC time to the time zone of the script before you group the readings into days.
4. **Put each result in sequence.** Do not think that the API sends the records in sequence.
5. **Find the flags.** Get the approval from `approval_status`. Get the other flags from the `qualifier` list.

This Python example does steps 1, 2 and 4 for daily values. It sends the key in a header:

```python
import os
import requests

BASE = "https://api.waterdata.usgs.gov/ogcapi/v1"


def get_all(collection, params):
    """Get every feature of a query, page by page."""
    session = requests.Session()
    key = os.environ.get("USGS_API_KEY")
    if key:
        session.headers["X-Api-Key"] = key  # a header, never a URL parameter
    url = f"{BASE}/collections/{collection}/items"
    query = {"f": "json", "limit": 10000, **params}
    features = []
    while url:
        page = session.get(url, params=query, timeout=300)
        page.raise_for_status()
        doc = page.json()
        features.extend(doc["features"])
        url = next((link["href"] for link in doc.get("links", []) if link.get("rel") == "next"), None)
        query = None  # the next link holds the full query
    return features


daily = get_all("daily", {
    "monitoring_location_id": "USGS-01631000",
    "parameter_code": "00060",
    "statistic_id": "00003",
    "time": "2014-10-01/2024-09-30",
})
values = sorted((f["properties"]["time"], float(f["properties"]["value"])) for f in daily)
```

For step 3, this example changes UTC times to local dates with pandas:

```python
import pandas as pd

times = pd.to_datetime([f["properties"]["time"] for f in readings], utc=True)
local_dates = times.tz_convert("America/New_York").strftime("%Y-%m-%d")
```

The file [`migrated/waterdata.py`](../migrated/waterdata.py) adds retries for rate limits and server errors.

## Step 6: Change the gage description fields

The new monitoring-location record has a new name for each field. This table shows the `/site` fields that `legacy/site_info.py` uses, and their equivalents *(observed for 01631000)*:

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

If other programs read your output, keep the old column names. Write the new values into the old columns, as [`migrated/site_info.py`](../migrated/site_info.py) does. Then the other programs do not have to change.

## Step 7: Compare and explain each difference

1. Run the migrated script on the saved responses of the new API.
2. Compare its output with the saved legacy output, value by value and field by field.
3. Write an explanation for each type of difference.
4. Make a test that fails if a difference has no explanation.

Accept the migration only when the comparison meets these conditions:

- Each old value has an equivalent new value, or a written explanation tells why it does not.
- Each difference in the outputs agrees with a written explanation.
- Each person can run the comparison again from the saved files.

The [comparison report](comparison.md) of this project meets these conditions. It found 24 differences, and each has an explanation. The program [`compare/compare.py`](../compare/compare.py) makes the report.

## Step 8: Use the new code

1. Replace the old script with the migrated script in each process that uses it.
2. Tell the people who use the output about each difference and its explanation.
3. Keep the saved legacy outputs and the comparison in the repository. They are the proof that the results did not change.

## Step 9: Keep the proof correct

After the shutdown, the saved legacy outputs are the only reference. Run the migrated scripts again at regular intervals, and compare them with the saved outputs. If the live data changes, USGS changed the data or the API, and you must examine the change.

The [Scheduled check](check.md) of this project does this each Tuesday with GitHub Actions. The program [`compare/check.py`](../compare/check.py) does the check.

## Problems that this project found

| Problem | What to do |
| --- | --- |
| **The old service for continuous data sent a different window from the request.** The request was for April 1 00:00 to April 30 23:59 EDT. The service sent March 31 23:00 to April 30 22:45 EDT | Ask the new API for the window that you intend. Write an explanation for the different results on the first day and the last day. Refer to [Results](findings.md) |
| **The results come in a random sequence.** The daily records did not come in the sequence of their dates | Always put the records in sequence |
| **The values are text** | Change them to numbers in your code |
| **The times are in UTC** | Change them to the local time zone before you group them into days |
| **The new API gives more flags.** It flags 2 days that WaterServices showed only as approved | Decide which flags your script counts, and write the decision down |
| **The watershed codes have a different length**, 12 digits and not 8 | Use the first 8 digits if your output must have the old code |
| **The sequence of the coordinates changed.** GeoJSON gives the longitude first | Read the longitude from position 0 and the latitude from position 1 |
| **The coordinate datum is not in the new record** | Do not use `original_horizontal_datum` in its place. Leave the field empty, or ask USGS |

## Checklist

- [ ] I made a list of each script that uses WaterServices.
- [ ] I saved the old raw responses and outputs, with checksums, before February 22, 2027.
- [ ] I saved the new responses for the same gages and periods on the same day.
- [ ] My code sends the API key in the `X-Api-Key` header.
- [ ] My code gets all the pages.
- [ ] My code changes the text values to numbers.
- [ ] My code changes the UTC times to local time before it groups them into days.
- [ ] My code puts the records in sequence.
- [ ] My code gets the approval from `approval_status` and the other flags from `qualifier`.
- [ ] Each difference between the old outputs and the new outputs has a written explanation.
- [ ] A test fails if a difference has no explanation.
- [ ] A scheduled check compares the live results with the saved outputs.
