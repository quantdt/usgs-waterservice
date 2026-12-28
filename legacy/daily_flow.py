"""Annual streamflow summary from USGS daily values.

LEGACY EXAMPLE. This script calls the USGS WaterServices daily values
service (/dv), which USGS shuts down on February 22, 2027. QDT wrote it to
represent typical analyst code from before the migration; it is not USGS
code. One change was made for this showcase: `--raw-in` reads a saved
response instead of calling the service, so the script still runs after
the shutdown.

Output: one row per gage and water year (October to September), with the
mean, maximum, and lowest 7-day mean discharge.

    python -m legacy.daily_flow --out daily_flow_summary.csv
"""

import argparse
import json
from pathlib import Path

import pandas as pd
import requests

SERVICE = "https://waterservices.usgs.gov/nwis/dv/"
SITES = ["01631000", "02037500", "01668000"]
START = "2014-10-01"
END = "2024-09-30"


def build_request(sites=SITES, start=START, end=END):
    """Return the service URL and query parameters for mean daily discharge."""
    params = {
        "format": "json",
        "sites": ",".join(sites),
        "parameterCd": "00060",  # discharge, cubic feet per second
        "statCd": "00003",  # daily mean
        "startDT": start,
        "endDT": end,
        "siteStatus": "all",
    }
    return SERVICE, params


def fetch(sites=SITES, start=START, end=END) -> bytes:
    url, params = build_request(sites, start, end)
    response = requests.get(url, params=params, timeout=600)
    response.raise_for_status()
    return response.content


def parse(raw: bytes) -> pd.DataFrame:
    """Turn a WaterML-JSON daily values response into one row per day."""
    doc = json.loads(raw)
    rows = []
    for series in doc["value"]["timeSeries"]:
        site = series["sourceInfo"]["siteCode"][0]["value"]
        no_data = float(series["variable"]["noDataValue"])
        for block in series["values"]:
            for point in block["value"]:
                value = float(point["value"])
                rows.append(
                    {
                        "site_no": site,
                        "date": point["dateTime"][:10],
                        "discharge_cfs": None if value == no_data else value,
                        "qualifiers": ",".join(point["qualifiers"]),
                    }
                )
    frame = pd.DataFrame(rows)
    frame["date"] = pd.to_datetime(frame["date"])
    frame["discharge_cfs"] = frame["discharge_cfs"].astype("float64")
    return frame.sort_values(["site_no", "date"], ignore_index=True)


def summarize(days: pd.DataFrame) -> pd.DataFrame:
    """Summarize daily discharge by gage and water year."""
    days = days.copy()
    days["water_year"] = days["date"].dt.year + (days["date"].dt.month >= 10).astype(int)
    days["approved"] = days["qualifiers"].str.split(",").apply(lambda codes: "A" in codes)
    days["mean_7day_cfs"] = days.groupby(["site_no", "water_year"])["discharge_cfs"].transform(
        lambda q: q.rolling(7).mean()
    )
    summary = days.groupby(["site_no", "water_year"], as_index=False).agg(
        days=("discharge_cfs", "count"),
        mean_cfs=("discharge_cfs", "mean"),
        max_cfs=("discharge_cfs", "max"),
        min_7day_mean_cfs=("mean_7day_cfs", "min"),
        percent_approved=("approved", "mean"),
    )
    summary["mean_cfs"] = summary["mean_cfs"].round(1)
    summary["min_7day_mean_cfs"] = summary["min_7day_mean_cfs"].round(1)
    summary["percent_approved"] = (summary["percent_approved"] * 100).round(1)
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
