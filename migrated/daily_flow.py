"""Annual streamflow summary from USGS daily values: migrated version.

Produces the same output as legacy/daily_flow.py, from the USGS Water Data
API `daily` collection instead of WaterServices /dv.

What changed in the migration:
  * one request per gage (`monitoring_location_id=USGS-<gage>`), with paging;
  * each day is its own GeoJSON feature, with the value as text;
  * records can arrive in any order, so they are sorted;
  * approval comes from `approval_status`, not the qualifier code `A`.

    python -m migrated.daily_flow --out daily_flow_summary.csv
    python -m migrated.daily_flow --raw-dir captures/2026-12-28-actions/raw --out daily_flow_summary.csv
"""

import argparse
from pathlib import Path

import pandas as pd

from migrated import waterdata

SITES = ["01631000", "02037500", "01668000"]
START = "2014-10-01"
END = "2024-09-30"


def request_params(site: str, start: str = START, end: str = END) -> dict:
    return {
        "monitoring_location_id": f"USGS-{site}",
        "parameter_code": "00060",  # discharge, cubic feet per second
        "statistic_id": "00003",  # daily mean
        "time": f"{start}/{end}",
    }


def fetch(sites=SITES) -> list[bytes]:
    pages = []
    for site in sites:
        pages.extend(waterdata.get_pages("daily", request_params(site)))
    return pages


def load_saved(raw_dir: Path) -> list[bytes]:
    return waterdata.saved_pages(raw_dir, "new_daily_*_p*.json")


def parse(pages: list[bytes]) -> pd.DataFrame:
    """One row per gage and day."""
    rows = []
    for feature in waterdata.features(pages):
        p = feature["properties"]
        rows.append(
            {
                "site_no": p["monitoring_location_id"].removeprefix("USGS-"),
                "date": p["time"],
                "discharge_cfs": float(p["value"]) if p["value"] not in (None, "") else None,
                "approved": p["approval_status"] == "Approved",
                "qualifier": ",".join(p["qualifier"] or []),
            }
        )
    frame = pd.DataFrame(rows)
    frame["date"] = pd.to_datetime(frame["date"])
    frame["discharge_cfs"] = frame["discharge_cfs"].astype("float64")
    return frame.sort_values(["site_no", "date"], ignore_index=True)


def summarize(days: pd.DataFrame) -> pd.DataFrame:
    """Summarize daily discharge by gage and water year (same rules as the legacy script)."""
    days = days.copy()
    days["water_year"] = days["date"].dt.year + (days["date"].dt.month >= 10).astype(int)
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
    parser.add_argument("--raw-dir", type=Path, help="read saved pages from a capture's raw/ folder instead of calling the API")
    args = parser.parse_args()
    pages = load_saved(args.raw_dir) if args.raw_dir else fetch()
    summarize(parse(pages)).to_csv(args.out, index=False, lineterminator="\n")


if __name__ == "__main__":
    main()
