# The saved evidence

The comparison between the old and new systems is only as good as the record of the old system's answers. After February 22, 2027, WaterServices cannot be asked again, so the saved responses are the only proof of what it returned. This page describes what is saved, how it is protected, and how anyone can check it.

## What a capture contains

Each capture is a folder under `captures/`, named for the UTC date it was made and where it ran, for example `captures/2026-12-28-local/`.

| Item | Contents |
| --- | --- |
| `raw/legacy_dv.json` | The WaterServices daily values response read by `legacy/daily_flow.py` (WaterML-JSON) |
| `raw/legacy_iv.json` | The WaterServices instantaneous values response read by `legacy/continuous.py` (WaterML-JSON) |
| `raw/legacy_site.rdb` | The WaterServices site response read by `legacy/site_info.py` (tab-separated RDB) |
| `raw/new_daily_<gage>_p<n>.json` | Water Data API daily values for each gage, one file per page |
| `raw/new_continuous_<gage>_<parameter>_p<n>.json` | Water Data API continuous readings for each gage and parameter, one file per page |
| `raw/new_site_<gage>.json` | Water Data API monitoring-location record for each gage |
| `outputs/legacy/*.csv` | The three legacy scripts' results, computed from the saved legacy responses |
| `manifest.json` | How every file was obtained (see below) |
| `SHA256SUMS` | The SHA-256 checksum of every file, in the format `sha256sum -c` reads |

There are two captures, each holding 15 responses (3 from WaterServices, 12 from the Water Data APIs) and 3 legacy outputs:

| Capture | Made | Where | API key |
| --- | --- | --- | --- |
| `2026-12-28-local` | December 28, 2026, 03:45 UTC | QDT's computer | Not used |
| `2026-12-28-actions` | December 28, 2026, 04:07 UTC | GitHub Actions ([run log](https://github.com/quantdt/usgs-waterservice/actions/runs/52221686880)) | Used; the new API reported a limit of 1,000 requests an hour |

## The manifest

`manifest.json` records, for the capture as a whole:

- when it started and finished, in UTC;
- where it ran: Python, `requests` and `pandas` versions, the operating system, whether an API key was used, and, for a GitHub Actions capture, the link to the run and the commit it ran from;
- the gages and the periods requested.

And for every saved response:

| Field | Meaning |
| --- | --- |
| `file` | Path within the capture folder |
| `system` | `legacy` (WaterServices) or `new` (Water Data APIs) |
| `url` | The full request URL. An API key is never in it, because the key is sent in a header; any key-like parameter would be replaced with `REDACTED` |
| `requested_at` | When the request was sent, in UTC |
| `attempts` | How many tries it took. Temporary failures (rate limits, server errors, dropped connections) are retried |
| `elapsed_seconds` | How long the successful try took |
| `status` | HTTP status code |
| `headers` | Selected response headers: `Date`, `Content-Type`, `Content-Length`, `Last-Modified`, `ETag`, `Cache-Control`, and rate-limit headers if present |
| `bytes`, `sha256` | Size and checksum of the body as received |

Each legacy output records the script that made it, the saved response it was made from, its row count and its checksum.

## How the evidence is protected

- **Checksums** on every file, in two places (`manifest.json` and `SHA256SUMS`).
- **Byte-for-byte storage in git.** `.gitattributes` marks `captures/**` as `-text`, so git never converts line endings in saved responses.
- **Public history.** The captures are committed to a public repository, so their commit dates and contents can be seen by anyone, and any later change would show in the history.
- **Independent runs.** A capture made by GitHub Actions has a public run log with its own timestamps, separate from QDT's computers.
- **Tests on every change.** `tests/test_captures.py` recomputes every checksum and rebuilds every legacy output from the saved responses.

## How to verify a capture

From the repository folder, with no network access needed:

```
cd captures/2026-12-28-local
sha256sum -c SHA256SUMS
```

Every line should end in `OK`. To check the checksums and rebuild the legacy outputs:

```
python -m pytest
```

To check a file straight from GitHub, download it from `https://raw.githubusercontent.com/quantdt/usgs-waterservice/master/captures/2026-12-28-local/<file>` and compare its SHA-256 with the manifest.

## Repeatability

The two captures, made 20 minutes apart on two different machines, returned **identical data** from both systems, and the legacy outputs have identical checksums. Every difference between the files is a time stamp or a server name:

| Response | What differed |
| --- | --- |
| WaterServices JSON (`/dv`, `/iv`) | The request time, a request ID and the server name in the `queryInfo` notes |
| WaterServices RDB (`/site`) | The `# retrieved:` comment line, which gives the time and the server |
| Water Data API | The `timeStamp` field of each page. Every record was identical |

## What is not saved

- **The API key**, or any request header. Only response headers are kept.
- **Personal data.** None is requested or returned.
