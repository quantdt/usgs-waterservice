"""Daily peaks from USGS continuous (15-minute) readings: migrated version.

Produces the same kind of output as legacy/continuous.py, from the USGS Water
Data API `continuous` collection instead of WaterServices /iv.

What changed in the migration:
  * one request per gage and parameter, with paging;
  * times arrive in UTC, so the window is converted to UTC for the request,
    and each reading is converted back to the gage's local time before it is
    counted toward a day;
  * the window is applied exactly: April 1, 2024 00:00 to April 30 23:59,
    Eastern time. (WaterServices returned this window one hour early; see
    docs/findings.md.)
  * series are identified by `time_series_id`; WaterServices used a numeric
    method ID, which the new API does not provide.

    python -m migrated.continuous --out continuous_daily_summary.csv
    python -m migrated.continuous --raw-dir captures/2026-12-28-actions/raw --out continuous_daily_summary.csv
"""

import argparse
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

from migrated import waterdata

SITES = ["01631000", "02037500", "01668000"]
PARAMETERS = ["00060", "00065"]  # discharge (ft3/s), gage height (ft)
# All three gages are in Virginia and observe daylight saving time
# (monitoring-location fields time_zone_abbreviation=EST, uses_daylight_savings=Y).
LOCAL = ZoneInfo("America/New_York")
START_LOCAL = datetime(2024, 4, 1, 0, 0, tzinfo=LOCAL)
END_LOCAL = datetime(2024, 4, 30, 23, 59, tzinfo=LOCAL)


def utc_window(start=START_LOCAL, end=END_LOCAL) -> tuple[pd.Timestamp, pd.Timestamp]:
    return pd.Timestamp(start).tz_convert("UTC"), pd.Timestamp(end).tz_convert("UTC")


def request_params(site: str, parameter: str) -> dict:
    start, end = utc_window()
    return {
        "monitoring_location_id": f"USGS-{site}",
        "parameter_code": parameter,
        "time": f"{start:%Y-%m-%dT%H:%M:%SZ}/{end:%Y-%m-%dT%H:%M:%SZ}",
    }


def fetch(sites=SITES, parameters=PARAMETERS) -> list[bytes]:
    pages = []
    for site in sites:
        for parameter in parameters:
            pages.extend(waterdata.get_pages("continuous", request_params(site, parameter)))
    return pages


def load_saved(raw_dir: Path) -> list[bytes]:
    return waterdata.saved_pages(raw_dir, "new_continuous_*_p*.json")


def parse(pages: list[bytes]) -> pd.DataFrame:
    """One row per reading, with its time in UTC."""
    rows = []
    for feature in waterdata.features(pages):
        p = feature["properties"]
        rows.append(
            {
                "site_no": p["monitoring_location_id"].removeprefix("USGS-"),
                "parameter_cd": p["parameter_code"],
                "time_series_id": p["time_series_id"],
                "time_utc": p["time"],
                "value": float(p["value"]) if p["value"] not in (None, "") else None,
            }
        )
    frame = pd.DataFrame(rows)
    frame["time_utc"] = pd.to_datetime(frame["time_utc"], utc=True)
    frame["value"] = frame["value"].astype("float64")
    return frame.sort_values(["site_no", "parameter_cd", "time_series_id", "time_utc"], ignore_index=True)


def summarize(readings: pd.DataFrame) -> pd.DataFrame:
    """Daily count, maximum and minimum by gage, parameter and local calendar day, within the window."""
    start, end = utc_window()
    readings = readings[(readings["time_utc"] >= start) & (readings["time_utc"] <= end)].copy()
    readings["date"] = readings["time_utc"].dt.tz_convert(LOCAL).dt.strftime("%Y-%m-%d")
    return readings.groupby(["site_no", "parameter_cd", "time_series_id", "date"], as_index=False).agg(
        readings=("value", "count"),
        max_value=("value", "max"),
        min_value=("value", "min"),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", required=True, help="CSV file to write")
    parser.add_argument("--raw-dir", type=Path, help="read saved pages from a capture's raw/ folder instead of calling the API")
    args = parser.parse_args()
    pages = load_saved(args.raw_dir) if args.raw_dir else fetch()
    summarize(parse(pages)).to_csv(args.out, index=False, lineterminator="\n")


if __name__ == "__main__":
    main()
