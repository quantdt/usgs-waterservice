"""Gage descriptions from the USGS Water Data API: migrated version.

Produces the same columns as legacy/site_info.py, with the WaterServices
field names that downstream reports expect, from the `monitoring-locations`
collection instead of WaterServices /site.

What changed in the migration:
  * one request per gage (`monitoring-locations/items/USGS-<gage>`);
  * every field is renamed (mapping in FIELD_MAP and docs/migration-guide.md);
  * coordinates come from the GeoJSON geometry, longitude first;
  * numbers arrive as numbers, not text;
  * the watershed code is 12 digits; the first 8 are kept, to match the
    8-digit `huc_cd` that downstream reports use;
  * no datum is given for the coordinates, so `dec_coord_datum_cd` is empty.

    python -m migrated.site_info --out site_info.csv
    python -m migrated.site_info --raw-dir captures/2026-12-28-actions/raw --out site_info.csv
"""

import argparse
from pathlib import Path

import pandas as pd

from migrated import waterdata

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
# WaterServices field -> Water Data API field, for fields that map one to one.
FIELD_MAP = {
    "site_no": "monitoring_location_number",
    "station_nm": "monitoring_location_name",
    "state_cd": "state_code",
    "county_cd": "county_code",
    "alt_datum_cd": "vertical_datum",
}


def fetch(sites=SITES) -> list[bytes]:
    return [waterdata.get(f"{waterdata.BASE}/collections/monitoring-locations/items/USGS-{site}", {"f": "json"}) for site in sites]


def load_saved(raw_dir: Path) -> list[bytes]:
    return waterdata.saved_pages(raw_dir, "new_site_*.json")


def number(value) -> str:
    """Write a number the way WaterServices did: no trailing '.0'."""
    return "" if value is None else f"{value:g}"


def parse(pages: list[bytes]) -> pd.DataFrame:
    rows = []
    for feature in waterdata.features(pages):
        p = feature["properties"]
        longitude, latitude = feature["geometry"]["coordinates"]  # GeoJSON: longitude first
        row = {old: p[new] or "" for old, new in FIELD_MAP.items()}
        row.update(
            {
                "dec_lat_va": repr(latitude),
                "dec_long_va": repr(longitude),
                "dec_coord_datum_cd": "",  # not provided by the new API
                "huc_cd": (p["hydrologic_unit_code"] or "")[:8],
                "drain_area_va": number(p["drainage_area"]),
                "alt_va": number(p["altitude"]),
            }
        )
        rows.append(row)
    return pd.DataFrame(rows).sort_values("site_no", ignore_index=True)


def summarize(sites: pd.DataFrame) -> pd.DataFrame:
    return sites[FIELDS]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", required=True, help="CSV file to write")
    parser.add_argument("--raw-dir", type=Path, help="read saved responses from a capture's raw/ folder instead of calling the API")
    args = parser.parse_args()
    pages = load_saved(args.raw_dir) if args.raw_dir else fetch()
    summarize(parse(pages)).to_csv(args.out, index=False, lineterminator="\n")


if __name__ == "__main__":
    main()
