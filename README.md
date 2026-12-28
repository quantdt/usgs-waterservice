# USGS WaterServices migration, with proof

A worked example of moving code off the USGS WaterServices APIs, which USGS shuts down on **February 22, 2027**, to the new [USGS Water Data APIs](https://api.waterdata.usgs.gov/), and proving the results still match.

> Built by Quantitative Data Technologies (QDT) with public USGS data. Not affiliated with or endorsed by the U.S. Geological Survey.

USGS built and tested the new APIs, but [users must migrate their own code](https://waterdata.usgs.gov/blog/api-waterservices-decom). The migration is more than a URL change: fields are renamed, times are in UTC, and each observation is its own record. A migrated script can run without errors and still give different numbers. This repository shows that user-side work, and the evidence that the numbers still agree.

**Status:** the old WaterServices outputs are saved (December 28, 2026), on QDT's computer and again by [GitHub Actions](https://github.com/quantdt/usgs-waterservice/actions/runs/52221686880), with identical data. The migrated scripts, the comparison report and the weekly scheduled check are done; the runbook is in draft.

**Documentation:** [docs/](docs/index.md), also published at <https://quantdt.github.io/usgs-waterservice/>.

## What is here

| Path | What it is |
| --- | --- |
| `legacy/` | Three legacy scripts that call WaterServices: daily values (`daily_flow.py`, `/dv`), continuous 15-minute readings (`continuous.py`, `/iv`), and gage descriptions (`site_info.py`, `/site`). QDT wrote them to represent typical analyst code; they are not USGS code. |
| `migrated/` | The same three scripts on the USGS Water Data APIs, writing the same output files. |
| `compare/compare.py` | Compares legacy and migrated results value by value, explains every difference with a written rule, and generates [docs/comparison.md](docs/comparison.md). |
| `compare/check.py`, `checks/` | The weekly scheduled check: reruns the migrated scripts against the live APIs, compares them with the saved legacy outputs, and records each result in `checks/`. |
| `capture/capture.py` | Saves the old and new systems' responses on the same day, with request URLs, times, response headers and SHA-256 checksums, then runs each legacy script on its saved response. |
| `captures/<date>-<where>/` | Each saved capture: `raw/` responses, `outputs/legacy/` script results, `manifest.json` and `SHA256SUMS`. These files are the evidence and are never edited. |
| `tests/` | Checks that every saved file matches its checksum, that the legacy outputs rebuild from the saved responses with no network access, and that the HTML docs match their Markdown. |
| `docs/` | Detailed documentation in Markdown, and HTML built from it by `docs/build.py`. |

## Gages and periods

| Gage | Name |
| --- | --- |
| 01631000 | South Fork Shenandoah River at Front Royal, VA |
| 02037500 | James River near Richmond, VA |
| 01668000 | Rappahannock River near Fredericksburg, VA |

- **Daily values:** mean daily discharge, water years 2015–2024 (October 1, 2014 to September 30, 2024). All values are approved, so they will not be revised.
- **Continuous readings:** 15-minute discharge and gage height for April 2024, Eastern Daylight Time.

## Findings so far

From the saved captures (details in [docs/findings.md](docs/findings.md)):

- **Every value matches.** All 10,959 daily values and all 17,264 continuous readings that WaterServices returned have identical values in the new API.
- **Every output difference is explained.** The migrated scripts' outputs differ from the legacy outputs in 24 places, each matched to a written explanation; the daily flow summary is identical. See the [comparison report](docs/comparison.md).
- **The old continuous service returned readings one hour earlier than asked** (March 31 23:00 to April 30 22:45 EDT, for a request of April 1 00:00 to April 30 23:59 EDT). A correctly migrated script will therefore report different results for the first and last days than the legacy script did.
- **The new API flags more**: the same 147 estimated days, with reasons such as ice or equipment, plus 2 days WaterServices showed as plainly approved.
- **Records can arrive unsorted**, watershed codes grew from 8 to 12 digits, and coordinates come longitude first.

## Running it

```
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # on Linux or macOS: .venv/bin/python
.venv/Scripts/python -m pytest
```

To make a new capture: `python -m capture.capture --label local`. Set `USGS_API_KEY` to use a Water Data API key; it is sent in the `X-Api-Key` header and never saved. On a network that inspects secure connections, `pip install truststore` and add `--system-certs`.

## License

Copyright 2026 Quantitative Data Technologies. Code under the [Apache License, Version 2.0](LICENSE). USGS data is in the public domain.
