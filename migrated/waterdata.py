"""A small client for the USGS Water Data APIs (OGC API - Features).

Handles what every migrated script needs: the API key in the X-Api-Key
header, retries for rate limits and server errors, and paging through
`next` links. Responses are returned as raw bytes, so a caller can save
them exactly as received.
"""

import json
import os
import time
from pathlib import Path

import requests

BASE = "https://api.waterdata.usgs.gov/ogcapi/v1"
TRANSIENT = {429, 500, 502, 503, 504}


def _session() -> requests.Session:
    session = requests.Session()
    session.headers["User-Agent"] = "qdt-usgs-waterservice (+https://github.com/quantdt/usgs-waterservice)"
    key = os.environ.get("USGS_API_KEY")
    if key:
        session.headers["X-Api-Key"] = key  # a header, never a URL parameter
    return session


def get(url: str, params: dict | None = None, session: requests.Session | None = None, attempts: int = 4) -> bytes:
    """GET one response, retrying temporary failures."""
    session = session or _session()
    for attempt in range(1, attempts + 1):
        try:
            response = session.get(url, params=params, timeout=300)
            if response.status_code not in TRANSIENT:
                response.raise_for_status()
                return response.content
            problem = f"HTTP {response.status_code}"
        except (requests.ConnectionError, requests.Timeout) as error:
            if isinstance(error, requests.exceptions.SSLError):
                raise
            problem = type(error).__name__
        if attempt == attempts:
            raise RuntimeError(f"{problem} after {attempts} attempts")
        time.sleep(30 * attempt)
    raise AssertionError("unreachable")


def get_pages(collection: str, params: dict) -> list[bytes]:
    """GET every page of a collection query, following `next` links."""
    session = _session()
    pages, url, query = [], f"{BASE}/collections/{collection}/items", {"f": "json", "limit": 10000, **params}
    while url:
        body = get(url, query, session)
        pages.append(body)
        links = json.loads(body).get("links", [])
        url = next((link["href"] for link in links if link.get("rel") == "next"), None)
        query = None  # the next link carries the whole query
    return pages


def features(pages: list[bytes]) -> list[dict]:
    """All features from a list of saved or fetched pages."""
    found = []
    for page in pages:
        doc = json.loads(page)
        found.extend(doc["features"] if "features" in doc else [doc])
    return found


def saved_pages(raw_dir: Path, pattern: str) -> list[bytes]:
    """Read saved pages from a capture's raw/ folder, in name order."""
    paths = sorted(Path(raw_dir).glob(pattern))
    if not paths:
        raise FileNotFoundError(f"no files matching {pattern} in {raw_dir}")
    return [path.read_bytes() for path in paths]
