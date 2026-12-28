"""Save old and new USGS responses on the same day, as evidence for the migration.

For each of the three legacy scripts, this saves:
  * the raw WaterServices response the script reads (the old system), and
  * the raw USGS Water Data API responses for the same gages and periods
    (the new system),
with the request URL, request time, selected response headers, size and
SHA-256 checksum of every file, in manifest.json and SHA256SUMS. It then
runs each legacy script on its saved response and saves the output, so the
legacy results can be reproduced after WaterServices shuts down.

Set USGS_API_KEY to use a Water Data API key. The key is sent in the
X-Api-Key header, never in a URL, and is never written to disk.

    python -m capture.capture --label local
"""

import argparse
import hashlib
import json
import os
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import pandas as pd
import requests

from legacy import continuous, daily_flow, site_info

NEW_API = "https://api.waterdata.usgs.gov/ogcapi/v1"
SITES = daily_flow.SITES
# The legacy script asks for April 2024 in Eastern Daylight Time, which is
# 2024-04-01T04:00Z to 2024-05-01T03:59Z. WaterServices returned readings one
# hour earlier than asked (from 2024-03-31T23:00-04:00), so the new system is
# captured with a day's margin on each side, giving every legacy reading a
# counterpart. The comparison applies the exact windows.
CONTINUOUS_TIME_UTC = "2024-03-31T00:00:00Z/2024-05-02T00:00:00Z"
CONTINUOUS_INTENDED_UTC = "2024-04-01T04:00:00Z/2024-05-01T03:59:00Z"
KEPT_HEADERS = [
    "Date",
    "Content-Type",
    "Content-Length",
    "Last-Modified",
    "ETag",
    "Cache-Control",
    "X-RateLimit-Limit",
    "X-RateLimit-Remaining",
]
SECRET_PARAMS = {"api_key", "apikey", "key"}
TRANSIENT = {429, 500, 502, 503, 504}  # rate limits and server errors are retried
USER_AGENT = "qdt-usgs-waterservice-capture (+https://github.com/quantdt/usgs-waterservice)"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def redact(url: str) -> str:
    """Remove any API key from a URL before it is logged or saved."""
    parts = urlsplit(url)
    pairs = parse_qsl(parts.query, keep_blank_values=True)
    if not any(k.lower() in SECRET_PARAMS for k, _ in pairs):
        return url  # nothing to remove: keep the URL exactly as requested
    query = [(k, "REDACTED" if k.lower() in SECRET_PARAMS else v) for k, v in pairs]
    return urlunsplit(parts._replace(query=urlencode(query, safe=",:/")))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Recorder:
    """Makes requests, saves each response body exactly as received, and records how it was obtained."""

    def __init__(self, out_dir: Path, api_key: str | None):
        self.out_dir = out_dir
        self.raw_dir = out_dir / "raw"
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.session = requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT
        self.api_key = api_key
        self.files: list[dict] = []

    def get(self, name: str, system: str, url: str, params: dict | None = None, attempts: int = 4) -> bytes:
        headers = {"X-Api-Key": self.api_key} if (system == "new" and self.api_key) else {}
        for attempt in range(1, attempts + 1):
            requested_at = utc_now()
            started = time.monotonic()
            try:
                response = self.session.get(url, params=params, headers=headers, timeout=900)
                problem = f"HTTP {response.status_code}" if response.status_code in TRANSIENT else None
            except requests.exceptions.SSLError:
                raise  # a certificate problem will not fix itself; see README, "Running locally"
            except (requests.ConnectionError, requests.Timeout) as error:
                problem = type(error).__name__
            if problem is None:
                response.raise_for_status()  # other errors are not retried
                break
            if attempt == attempts:
                raise RuntimeError(f"{name}: {problem} after {attempts} attempts")
            wait = 30 * attempt
            print(f"  {name}: {problem}; retrying in {wait} s ({attempt}/{attempts})", flush=True)
            time.sleep(wait)
        elapsed = round(time.monotonic() - started, 2)
        suffix = ".rdb" if "format=rdb" in response.url else ".json"
        path = self.raw_dir / f"{name}{suffix}"
        path.write_bytes(response.content)
        self.files.append(
            {
                "file": path.relative_to(self.out_dir).as_posix(),
                "system": system,
                "url": redact(response.url),
                "requested_at": requested_at,
                "attempts": attempt,
                "elapsed_seconds": elapsed,
                "status": response.status_code,
                "headers": {h: response.headers[h] for h in KEPT_HEADERS if h in response.headers},
                "bytes": len(response.content),
                "sha256": hashlib.sha256(response.content).hexdigest(),
            }
        )
        print(f"  saved {path.name}: {len(response.content):,} bytes in {elapsed} s", flush=True)
        return response.content

    def get_all_pages(self, name: str, url: str, params: dict) -> None:
        """Save every page of a Water Data API query, following its `next` links."""
        page, next_url, next_params = 1, url, params
        while next_url:
            body = self.get(f"{name}_p{page}", "new", next_url, next_params)
            links = json.loads(body).get("links", [])
            next_url = next((link["href"] for link in links if link.get("rel") == "next"), None)
            next_params, page = None, page + 1


def capture_legacy(rec: Recorder) -> dict[str, Path]:
    """Save the three WaterServices responses the legacy scripts read."""
    saved = {}
    for name, module in [("legacy_dv", daily_flow), ("legacy_iv", continuous), ("legacy_site", site_info)]:
        url, params = module.build_request()
        rec.get(name, "legacy", url, params)
        saved[name] = next(rec.raw_dir.glob(f"{name}.*"))
    return saved


def capture_new(rec: Recorder) -> None:
    """Save the matching Water Data API responses."""
    for site in SITES:
        location = f"USGS-{site}"
        rec.get_all_pages(
            f"new_daily_{site}",
            f"{NEW_API}/collections/daily/items",
            {
                "f": "json",
                "monitoring_location_id": location,
                "parameter_code": "00060",
                "statistic_id": "00003",
                "time": f"{daily_flow.START}/{daily_flow.END}",
                "limit": 10000,
            },
        )
        for parameter in continuous.PARAMETERS:
            rec.get_all_pages(
                f"new_continuous_{site}_{parameter}",
                f"{NEW_API}/collections/continuous/items",
                {
                    "f": "json",
                    "monitoring_location_id": location,
                    "parameter_code": parameter,
                    "time": CONTINUOUS_TIME_UTC,
                    "limit": 10000,
                },
            )
        rec.get(f"new_site_{site}", "new", f"{NEW_API}/collections/monitoring-locations/items/{location}", {"f": "json"})


def write_legacy_outputs(out_dir: Path, saved: dict[str, Path]) -> list[dict]:
    """Run each legacy script on its saved response and keep the output."""
    outputs_dir = out_dir / "outputs" / "legacy"
    outputs_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for name, module, csv_name in [
        ("legacy_dv", daily_flow, "daily_flow_summary.csv"),
        ("legacy_iv", continuous, "continuous_daily_summary.csv"),
        ("legacy_site", site_info, "site_info.csv"),
    ]:
        frame: pd.DataFrame = module.summarize(module.parse(saved[name].read_bytes()))
        path = outputs_dir / csv_name
        frame.to_csv(path, index=False, lineterminator="\n")
        results.append(
            {
                "file": path.relative_to(out_dir).as_posix(),
                "script": f"legacy/{module.__name__.split('.')[-1]}.py",
                "from": saved[name].relative_to(out_dir).as_posix(),
                "rows": len(frame),
                "sha256": sha256(path),
            }
        )
        print(f"  wrote {csv_name}: {len(frame):,} rows", flush=True)
    return results


def environment_info(label: str) -> dict:
    info = {
        "label": label,
        "python": platform.python_version(),
        "requests": requests.__version__,
        "pandas": pd.__version__,
        "platform": platform.platform(),
        "api_key_used": bool(os.environ.get("USGS_API_KEY")),
    }
    if os.environ.get("GITHUB_ACTIONS") == "true":
        info["github_run"] = f"{os.environ['GITHUB_SERVER_URL']}/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{os.environ['GITHUB_RUN_ID']}"
        info["github_commit"] = os.environ.get("GITHUB_SHA")
    return info


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--label", required=True, help="where the capture ran, such as local or actions")
    parser.add_argument("--out", help="output folder (default: captures/<UTC date>-<label>)")
    parser.add_argument("--legacy-only", action="store_true", help="save only the WaterServices responses")
    parser.add_argument(
        "--system-certs",
        action="store_true",
        help="trust the operating system's certificates (needs `pip install truststore`); "
        "for computers whose network inspects secure connections",
    )
    args = parser.parse_args()
    if args.system_certs:
        import truststore

        truststore.inject_into_ssl()

    started = utc_now()
    out_dir = Path(args.out or f"captures/{started[:10]}-{args.label}")
    if out_dir.exists() and any(out_dir.iterdir()):
        print(f"{out_dir} already has files; choose another --out", file=sys.stderr)
        return 1
    rec = Recorder(out_dir, os.environ.get("USGS_API_KEY") or None)

    print("Old system: USGS WaterServices", flush=True)
    saved = capture_legacy(rec)
    if not args.legacy_only:
        print("New system: USGS Water Data API", flush=True)
        capture_new(rec)
    print("Legacy script outputs", flush=True)
    outputs = write_legacy_outputs(out_dir, saved)

    manifest = {
        "description": "Old (WaterServices) and new (Water Data API) USGS responses saved on the same day, with the legacy scripts' outputs.",
        "started_at": started,
        "finished_at": utc_now(),
        "environment": environment_info(args.label),
        "sites": SITES,
        "periods": {
            "daily": {"start": daily_flow.START, "end": daily_flow.END},
            "continuous_local": {"start": continuous.START, "end": continuous.END},
            "continuous_utc_intended": CONTINUOUS_INTENDED_UTC,
            "continuous_utc_captured": CONTINUOUS_TIME_UTC,
        },
        "files": rec.files,
        "outputs": outputs,
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    sums = [f"{entry['sha256']}  {entry['file']}" for entry in [*rec.files, *outputs]]
    (out_dir / "SHA256SUMS").write_text("\n".join(sums) + "\n", encoding="utf-8", newline="\n")
    print(f"Done: {len(rec.files)} responses and {len(outputs)} outputs in {out_dir}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
