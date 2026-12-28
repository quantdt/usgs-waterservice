"""Build the DCAT-US 3.0 metadata record for the saved captures, and validate it.

The record (metadata/dcat-us.json) describes the saved USGS responses in
captures/ as one dataset, with one distribution for each saved file. It reads
every capture's manifest.json, so each file's size, SHA-256 checksum and
request details come from the evidence itself.

The record is validated against the DCAT-US 3.0 JSON Schema from GSA
(https://github.com/GSA/dcat-us), copied into metadata/schema/ at a pinned
commit so that the check needs no network.

    python -m metadata.build_dcat            # write metadata/dcat-us.json and validate it
    python -m metadata.build_dcat --check    # validate only; fail if the file is out of date
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parent.parent
CAPTURES = ROOT / "captures"
RECORD = ROOT / "metadata" / "dcat-us.json"
SCHEMA_DIR = ROOT / "metadata" / "schema" / "dcat-us-3.0.0" / "definitions"
DATASET_SCHEMA_ID = "https://resources.data.gov/dcat-us/3.0.0/definitions/dataset"

REPO = "https://github.com/quantdt/usgs-waterservice"
RAW = "https://raw.githubusercontent.com/quantdt/usgs-waterservice/master"
SITE = "https://quantdt.github.io/usgs-waterservice"
CONTACT = {
    "@type": "Kind",
    "fn": "Quantitative Data Technologies",
    "hasEmail": "mailto:31096766+quantdt@users.noreply.github.com",
}
PUBLISHER = {"@type": "Organization", "name": "Quantitative Data Technologies"}
MEDIA_TYPES = {".json": "application/json", ".csv": "text/csv", ".rdb": "text/plain", "": "text/plain"}
SYSTEMS = {"legacy": "USGS WaterServices", "new": "the USGS Water Data API"}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def file_distribution(capture: Path, relative: str, description: str, checksum: str | None = None) -> dict:
    path = capture / relative
    return {
        "@type": "Distribution",
        "title": f"Capture {capture.name}: {relative}",
        "description": description,
        "downloadURL": f"{RAW}/captures/{capture.name}/{relative}",
        "mediaType": MEDIA_TYPES.get(path.suffix, "text/plain"),
        "byteSize": str(path.stat().st_size),
        "checksum": {"@type": "Checksum", "algorithm": "SHA-256", "checksumValue": checksum or sha256(path)},
    }


def capture_distributions(capture: Path, manifest: dict) -> list[dict]:
    env = manifest["environment"]
    where = f"GitHub Actions ({env['github_run']})" if env.get("github_run") else "QDT's computer"
    items = [
        {
            "@type": "Distribution",
            "title": f"Capture {capture.name}: all files",
            "description": f"The folder of capture {capture.name}, made on {where} from {manifest['started_at']} to {manifest['finished_at']}.",
            "accessURL": f"{REPO}/tree/master/captures/{capture.name}",
            "mediaType": "text/html",
        },
        file_distribution(capture, "manifest.json", "How each file in the capture was obtained: URL, request time, response headers, size and SHA-256 checksum."),
        file_distribution(capture, "SHA256SUMS", "The SHA-256 checksum of each file in the capture, in the format that sha256sum -c reads."),
    ]
    for entry in manifest["files"]:
        description = f"The response of {SYSTEMS[entry['system']]} to {entry['url']} , requested at {entry['requested_at']}."
        items.append(file_distribution(capture, entry["file"], description, entry["sha256"]))
    for output in manifest["outputs"]:
        description = f"The output of {output['script']}, computed from {output['from']}: {output['rows']} rows."
        items.append(file_distribution(capture, output["file"], description, output["sha256"]))
    return items


def site_locations(capture: Path) -> list[list[float]]:
    points = []
    for path in sorted((capture / "raw").glob("new_site_*.json")):
        points.append(json.loads(path.read_bytes())["geometry"]["coordinates"])
    return points


def bounding_box(points: list[list[float]]) -> dict:
    west, east = min(p[0] for p in points), max(p[0] for p in points)
    south, north = min(p[1] for p in points), max(p[1] for p in points)
    ring = [[west, south], [east, south], [east, north], [west, north], [west, south]]
    return {"type": "Polygon", "coordinates": [[[round(x, 6), round(y, 6)] for x, y in ring]]}


def build_record() -> dict:
    captures = sorted(p for p in CAPTURES.iterdir() if (p / "manifest.json").exists())
    manifests = {c: json.loads((c / "manifest.json").read_text(encoding="utf-8")) for c in captures}
    first, last = manifests[captures[0]], manifests[captures[-1]]
    periods = first["periods"]
    continuous_start, continuous_end = periods["continuous_utc_captured"].split("/")
    distributions = [d for c in captures for d in capture_distributions(c, manifests[c])]
    activities = [
        {"@id": m["environment"]["github_run"], "@type": "Activity", "label": f"Capture {c.name}, made by GitHub Actions"}
        if m["environment"].get("github_run")
        else {"@type": "Activity", "label": f"Capture {c.name}, made on QDT's computer"}
        for c, m in manifests.items()
    ]
    return {
        "@type": "Dataset",
        "title": "Saved USGS WaterServices and Water Data API responses for three Virginia stream gages",
        "description": (
            "Responses from the old USGS WaterServices APIs and from the new USGS Water Data APIs, saved on the "
            "same day before WaterServices stops on February 22, 2027. They cover three stream gages in Virginia "
            f"({', '.join(first['sites'])}): mean daily discharge for water years 2015 to 2024, and 15-minute discharge "
            "and gage height for April 2024. Each capture also holds the outputs of three legacy scripts, a manifest "
            "with the URL, time and SHA-256 checksum of each response, and a checksum file. The files are the evidence "
            "for a comparison of the old and new systems. Built by Quantitative Data Technologies (QDT) with public "
            "USGS data. Not affiliated with or endorsed by the U.S. Geological Survey."
        ),
        "identifier": f"{REPO}/tree/master/captures",
        "contactPoint": CONTACT,
        "publisher": PUBLISHER,
        "keyword": ["USGS", "WaterServices", "Water Data API", "streamflow", "discharge", "gage height", "API migration", "Virginia"],
        "theme": ["Water"],
        "issued": first["started_at"][:10],
        "modified": last["started_at"][:10],
        "accrualPeriodicity": "asNeeded",
        "accessRights": "public",
        "landingPage": {"@id": f"{SITE}/evidence.html", "@type": "Document", "title": "The saved evidence"},
        "describedBy": {
            "@id": f"{SITE}/evidence.html",
            "@type": "Distribution",
            "title": "What a capture contains, and the fields of its manifest",
            "mediaType": "text/html",
        },
        "spatial": {"@type": "Location", "prefLabel": "Three stream gages in Virginia", "bbox": bounding_box(site_locations(captures[0]))},
        "temporal": [
            {"@type": "PeriodOfTime", "startDate": periods["daily"]["start"], "endDate": periods["daily"]["end"]},
            {"@type": "PeriodOfTime", "startDate": continuous_start[:10], "endDate": continuous_end[:10]},
        ],
        "wasGeneratedBy": activities,
        "distribution": distributions,
        "license": "https://creativecommons.org/publicdomain/mark/1.0/",
        "rights": [
            "The saved responses are USGS data, which is in the public domain. The manifests, checksum files and "
            "script outputs were made by QDT and are offered under the same terms."
        ],
        "accessRestriction": None,
        "cuiRestriction": None,
        "useRestriction": None,
    }


def validator() -> Draft202012Validator:
    resources = []
    for path in sorted(SCHEMA_DIR.glob("*.json")):
        schema = json.loads(path.read_text(encoding="utf-8"))
        resources.append((schema["$id"], Resource.from_contents(schema)))
    registry = Registry().with_resources(resources)
    dataset = registry.contents(DATASET_SCHEMA_ID)
    return Draft202012Validator(dataset, registry=registry)


def validate(record: dict) -> list[str]:
    return [f"{'/'.join(map(str, e.absolute_path)) or '(root)'}: {e.message}" for e in validator().iter_errors(record)]


def render(record: dict) -> str:
    return json.dumps(record, indent=2, ensure_ascii=False) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="validate only, and fail if metadata/dcat-us.json is out of date")
    args = parser.parse_args()
    record = build_record()
    errors = validate(record)
    for error in errors:
        print(f"invalid: {error}", file=sys.stderr)
    if args.check:
        current = RECORD.exists() and RECORD.read_text(encoding="utf-8") == render(record)
        if not current:
            print("metadata/dcat-us.json is out of date: run python -m metadata.build_dcat", file=sys.stderr)
        print(f"DCAT-US record: {len(record['distribution'])} distributions, {len(errors)} schema errors, up to date: {current}")
        return 1 if errors or not current else 0
    RECORD.write_text(render(record), encoding="utf-8", newline="\n")
    print(f"wrote {RECORD.relative_to(ROOT)}: {len(record['distribution'])} distributions, {len(errors)} schema errors")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
