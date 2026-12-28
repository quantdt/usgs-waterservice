# USGS WaterServices migration, with proof

A worked example of moving code off the USGS WaterServices APIs, which USGS shuts down on **February 22, 2027**, to the new [USGS Water Data APIs](https://api.waterdata.usgs.gov/), and proving the results still match.

> Built by Quantitative Data Technologies (QDT) with public USGS data. Not affiliated with or endorsed by the U.S. Geological Survey.

USGS built and tested the new APIs, but [users must migrate their own code](https://waterdata.usgs.gov/blog/api-waterservices-decom). The migration is more than a URL change: fields are renamed, times are in UTC, and each observation is its own record. A migrated script can run without errors and still give different numbers. This repository shows that user-side work, and the evidence that the numbers still agree.

**Status:** the old WaterServices outputs are saved (December 28, 2026). The migrated scripts, the comparison report, the runbook and the scheduled check are in progress.

## What is here

| Path | What it is |
| --- | --- |
| `legacy/` | Three legacy scripts that call WaterServices: daily values (`daily_flow.py`, `/dv`), continuous 15-minute readings (`continuous.py`, `/iv`), and gage descriptions (`site_info.py`, `/site`). QDT wrote them to represent typical analyst code; they are not USGS code. |
| `capture/capture.py` | Saves the old and new systems' responses on the same day, with request URLs, times, response headers and SHA-256 checksums, then runs each legacy script on its saved response. |
| `captures/<date>-<where>/` | Each saved capture: `raw/` responses, `outputs/legacy/` script results, `manifest.json` and `SHA256SUMS`. These files are the evidence and are never edited. |
| `tests/` | Checks that every saved file matches its checksum, and that the legacy outputs rebuild from the saved responses with no network access. |

## Gages and periods

| Gage | Name |
| --- | --- |
| 01631000 | South Fork Shenandoah River at Front Royal, VA |
| 02037500 | James River near Richmond, VA |
| 01668000 | Rappahannock River near Fredericksburg, VA |

- **Daily values:** mean daily discharge, water years 2015–2024 (October 1, 2014 to September 30, 2024). All values are approved, so they will not be revised.
- **Continuous readings:** 15-minute discharge and gage height for April 2024, Eastern Daylight Time.

## Findings so far

- **The old continuous service returns readings one hour earlier than asked.** Asked for April 1, 2024 00:00 to April 30 23:59 EDT, WaterServices returned March 31 23:00 to April 30 22:45 EDT. The new API, given the same window in UTC, returns exactly that window. Both return 2,878 readings per series, so a migrated script that looks right can still shift a day's peak.
- Two captures made minutes apart returned identical data from WaterServices. Only the request time, request ID and server name changed.

## Running it

```
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # on Linux or macOS: .venv/bin/python
.venv/Scripts/python -m pytest
```

To make a new capture: `python -m capture.capture --label local`. Set `USGS_API_KEY` to use a Water Data API key; it is sent in the `X-Api-Key` header and never saved. On a network that inspects secure connections, `pip install truststore` and add `--system-certs`.

## License

Copyright 2026 Quantitative Data Technologies. Code under the [Apache License, Version 2.0](LICENSE). USGS data is in the public domain.
