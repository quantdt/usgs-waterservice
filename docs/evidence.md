# The saved evidence

The comparison between the old system and the new system needs a correct record of the answers from the old system. After February 22, 2027, nobody can send a request to WaterServices. Then the saved responses are the only proof of what it sent. This page tells what the project saves, how it keeps the files safe, and how each person can examine them.

## What a capture contains

Each capture is a folder in `captures/`. The name of the folder gives the UTC date of the capture and where it ran, for example `captures/2026-12-28-local/`.

| Item | Contents |
| --- | --- |
| `raw/legacy_dv.json` | The WaterServices daily values response that `legacy/daily_flow.py` reads (WaterML-JSON) |
| `raw/legacy_iv.json` | The WaterServices instantaneous values response that `legacy/continuous.py` reads (WaterML-JSON) |
| `raw/legacy_site.rdb` | The WaterServices site response that `legacy/site_info.py` reads (tab-separated RDB) |
| `raw/new_daily_<gage>_p<n>.json` | Water Data API daily values for each gage, one file for each page |
| `raw/new_continuous_<gage>_<parameter>_p<n>.json` | Water Data API 15-minute readings for each gage and parameter, one file for each page |
| `raw/new_site_<gage>.json` | Water Data API monitoring-location record for each gage |
| `outputs/legacy/*.csv` | The results of the three legacy scripts, from the saved legacy responses |
| `manifest.json` | How the tool got each file (refer to the next section) |
| `SHA256SUMS` | The SHA-256 checksum of each file, in the format that `sha256sum -c` reads |

There are two captures. Each capture has 15 responses (3 from WaterServices, 12 from the Water Data APIs) and 3 legacy outputs:

| Capture | Date and time | Location | API key |
| --- | --- | --- | --- |
| `2026-12-28-local` | December 28, 2026, 03:45 UTC | QDT's computer | Not used |
| `2026-12-28-actions` | December 28, 2026, 04:07 UTC | GitHub Actions ([run log](https://github.com/quantdt/usgs-waterservice/actions/runs/52221686880)) | Used. The new API gave a limit of 1,000 requests each hour |

## The manifest

For the full capture, `manifest.json` keeps a record of:

- The time when the capture started and stopped, in UTC.
- Where the capture ran: the versions of Python, `requests` and `pandas`, the operating system, and if it used an API key. For a GitHub Actions capture, it also keeps the link to the run and the commit that the run used.
- The gages and the periods of the requests.

For each saved response, it keeps these fields:

| Field | Meaning |
| --- | --- |
| `file` | The path in the capture folder |
| `system` | `legacy` (WaterServices) or `new` (Water Data APIs) |
| `url` | The full request URL. The URL never contains an API key, because the key goes in a header. If a parameter is similar to a key, the tool replaces its value with `REDACTED` |
| `requested_at` | The time of the request, in UTC |
| `attempts` | The number of tries. If a failure is temporary (rate limits, server errors or lost connections), the tool tries again |
| `elapsed_seconds` | The time that the successful try took |
| `status` | The HTTP status code |
| `headers` | Selected response headers: `Date`, `Content-Type`, `Content-Length`, `Last-Modified`, `ETag`, `Cache-Control`, and the rate-limit headers if the response has them |
| `bytes`, `sha256` | The size and the checksum of the body, exactly as the tool got it |

For each legacy output, the manifest gives the script that made it, the saved response that it used, the number of rows and the checksum.

## How the project keeps the evidence safe

- **Checksums** for each file, in two places (`manifest.json` and `SHA256SUMS`).
- **Git keeps each byte.** The file `.gitattributes` marks `captures/**` as `-text`. So Git does not change the line endings in the saved responses.
- **Public history.** QDT commits the captures to a public repository. So each person can see their commit dates and contents, and the history shows each later change.
- **Independent runs.** A GitHub Actions capture has a public run log with its own times. This log is separate from the computers of QDT.
- **Tests on each change.** `tests/test_captures.py` calculates each checksum again. It also makes each legacy output again from the saved responses.

## How to examine a capture

You do not need a network connection. Go to the repository folder, and run these commands:

```
cd captures/2026-12-28-local
sha256sum -c SHA256SUMS
```

Each line must end with `OK`. To examine the checksums and make the legacy outputs again, run this command:

```
python -m pytest
```

To examine a file directly from GitHub, download it from `https://raw.githubusercontent.com/quantdt/usgs-waterservice/master/captures/2026-12-28-local/<file>`. Then compare its SHA-256 checksum with the manifest.

## Repeatability

QDT made the two captures 20 minutes apart, on two different computers. The two systems sent **identical data** to the two captures, and the legacy outputs have identical checksums. Each difference between the files is a time stamp or the name of a server:

| Response | Difference |
| --- | --- |
| WaterServices JSON (`/dv`, `/iv`) | The request time, a request ID and the name of the server in the `queryInfo` notes |
| WaterServices RDB (`/site`) | The `# retrieved:` comment line, which gives the time and the server |
| Water Data API | The `timeStamp` field of each page. Each record was identical |

## The metadata record

The file [`metadata/dcat-us.json`](../metadata/dcat-us.json) describes the saved captures in the DCAT-US 3.0 format. DCAT-US is the metadata standard for federal data catalogs, for example data.gov. The record gives the title, contact, coverage in space and time, and license of the data. It has one distribution for each saved file, with its download URL, size and SHA-256 checksum.

The program [`metadata/build_dcat.py`](../metadata/build_dcat.py) makes the record from the manifests of the captures. So the record and the evidence always agree. The program also examines the record against the [DCAT-US 3.0 JSON Schema](https://github.com/GSA/dcat-us) from GSA. A copy of the schema is in [`metadata/schema/`](../metadata/schema/). The tests fail if the record does not agree with the schema, or if it is not current.

To make the record again after a new capture, run this command:

```
python -m metadata.build_dcat
```

## What the project does not save

- **The API key**, or a request header. The tool keeps only the response headers.
- **Personal data.** The requests do not ask for personal data, and the responses do not contain it.
