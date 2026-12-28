"""Daily peaks from USGS continuous (15-minute) readings.

LEGACY EXAMPLE. This script calls the USGS WaterServices instantaneous
values service (/iv), which USGS shuts down on February 22, 2027. QDT wrote
it to represent typical analyst code from before the migration; it is not
USGS code. One change was made for this showcase: `--raw-in` reads a saved
response instead of calling the service, so the script still runs after
the shutdown.

Output: one row per gage, parameter and day, with the number of readings
and the highest and lowest reading. Days are calendar days in the gage's
local time, as WaterServices reports times with a local UTC offset.

    python -m legacy.continuous --out continuous_daily_summary.csv
"""

import argparse
import json
from pathlib import Path

import pandas as pd
import requests

SERVICE = "https://waterservices.usgs.gov/nwis/iv/"
SITES = ["01631000", "02037500", "01668000"]
PARAMETERS = ["00060", "00065"]  # discharge (ft3/s), gage height (ft)
START = "2024-04-01T00:00-04:00"  # April 2024, Eastern Daylight Time
END = "2024-04-30T23:59-04:00"


def build_request(sites=SITES, parameters=PARAMETERS, start=START, end=END):
    """Return the service URL and query parameters for continuous readings."""
    params = {
        "format": "json",
        "sites": ",".join(sites),
        "parameterCd": ",".join(parameters),
        "startDT": start,
        "endDT": end,
        "siteStatus": "all",
    }
    return SERVICE, params


def fetch(sites=SITES, parameters=PARAMETERS, start=START, end=END) -> bytes:
    url, params = build_request(sites, parameters, start, end)
    response = requests.get(url, params=params, timeout=600)
    response.raise_for_status()
    return response.content


def parse(raw: bytes) -> pd.DataFrame:
    """Turn a WaterML-JSON instantaneous values response into one row per reading."""
    doc = json.loads(raw)
    rows = []
    for series in doc["value"]["timeSeries"]:
        site = series["sourceInfo"]["siteCode"][0]["value"]
        parameter = series["variable"]["variableCode"][0]["value"]
        no_data = float(series["variable"]["noDataValue"])
        for block in series["values"]:
            method = block["method"][0]["methodID"] if block.get("method") else None
            for point in block["value"]:
                value = float(point["value"])
                rows.append(
                    {
                        "site_no": site,
                        "parameter_cd": parameter,
                        "method_id": method,
                        "datetime": point["dateTime"],
                        "value": None if value == no_data else value,
                        "qualifiers": ",".join(point["qualifiers"]),
                    }
                )
    frame = pd.DataFrame(rows)
    frame["value"] = frame["value"].astype("float64")
    return frame.sort_values(["site_no", "parameter_cd", "method_id", "datetime"], ignore_index=True)


def summarize(readings: pd.DataFrame) -> pd.DataFrame:
    """Daily count, maximum and minimum by gage, parameter and local calendar day."""
    readings = readings.copy()
    readings["date"] = readings["datetime"].str[:10]  # local date, as reported
    summary = readings.groupby(["site_no", "parameter_cd", "method_id", "date"], as_index=False).agg(
        readings=("value", "count"),
        max_value=("value", "max"),
        min_value=("value", "min"),
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", required=True, help="CSV file to write")
    parser.add_argument("--raw-in", help="read a saved response instead of calling the service")
    args = parser.parse_args()
    raw = Path(args.raw_in).read_bytes() if args.raw_in else fetch()
    summarize(parse(raw)).to_csv(args.out, index=False, lineterminator="\n")


if __name__ == "__main__":
    main()
