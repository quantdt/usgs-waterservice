"""Gage descriptions from the USGS site service.

LEGACY EXAMPLE. This script calls the USGS WaterServices site service
(/site), which USGS shuts down on February 22, 2027. QDT wrote it to
represent typical analyst code from before the migration; it is not USGS
code. One change was made for this showcase: `--raw-in` reads a saved
response instead of calling the service, so the script still runs after
the shutdown.

Output: one row per gage with its name, location, drainage area and
watershed code, using the WaterServices field names.

    python -m legacy.site_info --out site_info.csv
"""

import argparse
import io
from pathlib import Path

import pandas as pd
import requests

SERVICE = "https://waterservices.usgs.gov/nwis/site/"
SITES = ["01631000", "02037500", "01668000"]
FIELDS = [
    "site_no",
    "station_nm",
    "dec_lat_va",
    "dec_long_va",
    "dec_coord_datum_cd",
    "state_cd",
    "county_cd",
    "huc_cd",
    "drain_area_va",
    "alt_va",
    "alt_datum_cd",
]


def build_request(sites=SITES):
    """Return the service URL and query parameters for expanded site descriptions."""
    params = {
        "format": "rdb",
        "sites": ",".join(sites),
        "siteOutput": "expanded",
        "siteStatus": "all",
    }
    return SERVICE, params


def fetch(sites=SITES) -> bytes:
    url, params = build_request(sites)
    response = requests.get(url, params=params, timeout=600)
    response.raise_for_status()
    return response.content


def parse(raw: bytes) -> pd.DataFrame:
    """Read a tab-separated RDB response: comment lines, a header line, a format line, then data."""
    lines = [line for line in raw.decode("utf-8").splitlines() if line and not line.startswith("#")]
    header, data = lines[0], lines[2:]  # lines[1] gives column widths and types
    frame = pd.read_csv(io.StringIO("\n".join([header, *data])), sep="\t", dtype=str, keep_default_na=False)
    return frame.sort_values("site_no", ignore_index=True)


def summarize(sites: pd.DataFrame) -> pd.DataFrame:
    """Keep the fields the downstream reports use."""
    return sites[FIELDS]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", required=True, help="CSV file to write")
    parser.add_argument("--raw-in", help="read a saved response instead of calling the service")
    args = parser.parse_args()
    raw = Path(args.raw_in).read_bytes() if args.raw_in else fetch()
    summarize(parse(raw)).to_csv(args.out, index=False, lineterminator="\n")


if __name__ == "__main__":
    main()
