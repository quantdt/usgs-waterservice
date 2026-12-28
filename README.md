# USGS WaterServices migration, with proof

This repository is a worked example. It moves code from the USGS WaterServices APIs to the new [USGS Water Data APIs](https://api.waterdata.usgs.gov/), and it shows that the results stay the same. USGS stops WaterServices on **February 22, 2027**.

> Built by Quantitative Data Technologies (QDT) with public USGS data. Not affiliated with or endorsed by the U.S. Geological Survey.

USGS made and tested the new APIs, but [users must migrate their own code](https://waterdata.usgs.gov/blog/api-waterservices-decom). The migration is more than a change to a URL. The new APIs use different field names and give times in UTC. Each observation is a separate record. A migrated script can run without errors and still give different numbers. This repository shows the work that a user must do, and the evidence that the numbers are the same.

**Status:** QDT saved the old WaterServices outputs on December 28, 2026. It saved them on QDT's computer, and again with [GitHub Actions](https://github.com/quantdt/usgs-waterservice/actions/runs/52221686880). The two sets of data are identical. The migrated scripts, the comparison report, the weekly scheduled check, the migration runbook, the DCAT-US metadata record and the Docker image are complete.

**Documentation:** [docs/](docs/index.md). The documentation is also on the web at <https://quantdt.github.io/usgs-waterservice/>. QDT lists this demo on the [Demos page](https://www.quantdt.com/demos/) of its website. To deploy the demo, refer to [`docs/deploy.md`](docs/deploy.md).

## Contents

| Path | Contents |
| --- | --- |
| `legacy/` | Three legacy scripts that use WaterServices: daily values (`daily_flow.py`, `/dv`), 15-minute readings (`continuous.py`, `/iv`), and gage descriptions (`site_info.py`, `/site`). QDT wrote them as examples of typical analyst code. They are not USGS code. |
| `migrated/` | The same three scripts for the USGS Water Data APIs. They write the same output files. |
| `compare/compare.py` | Compares each legacy value and each legacy result with its migrated equivalent. Gives a written explanation for each difference, and makes [docs/comparison.md](docs/comparison.md). |
| `compare/check.py`, `checks/` | The weekly scheduled check. It runs the migrated scripts again with the live APIs and compares the results with the saved legacy outputs. It keeps each result in `checks/`. |
| `capture/capture.py` | Saves the responses of the old and the new systems on the same day. It keeps the request URL, time, response headers and SHA-256 checksum of each response. Then it runs each legacy script on its saved response. |
| `captures/<date>-<where>/` | Each saved capture: `raw/` responses, `outputs/legacy/` script results, `manifest.json` and `SHA256SUMS`. These files are the evidence. Nobody changes them. |
| `tests/` | Tests that each saved file agrees with its checksum. They also make the legacy outputs again from the saved responses, without a network connection, and they compare the HTML pages with their Markdown. |
| `metadata/` | A DCAT-US 3.0 metadata record for the saved captures (`dcat-us.json`), and the program that makes it and examines it against the GSA schema. |
| `Dockerfile` | Runs the scripts, the tests and the checks the same way on each computer. |
| `docs/` | Detailed documentation in Markdown. The program `docs/build.py` makes the HTML pages from it. |

## Gages and periods

| Gage | Name |
| --- | --- |
| 01631000 | South Fork Shenandoah River at Front Royal, VA |
| 02037500 | James River near Richmond, VA |
| 01668000 | Rappahannock River near Fredericksburg, VA |

- **Daily values:** mean daily discharge for water years 2015–2024 (October 1, 2014 to September 30, 2024). All the values are approved, so USGS will not change them.
- **15-minute readings:** discharge and gage height for April 2024, in Eastern Daylight Time.

## Results

These results come from the saved captures. The details are in [`docs/findings.md`](docs/findings.md).

- **All the values are the same.** WaterServices sent 10,959 daily values and 17,264 15-minute readings. Each of these has an identical value in the new API.
- **Each difference in the outputs has an explanation.** The outputs of the migrated scripts are different from the legacy outputs in 24 places. Each difference has a written explanation. The daily flow summary is identical. Refer to the [comparison report](docs/comparison.md).
- **The old service sent 15-minute readings one hour earlier than the request.** The request was for April 1 00:00 to April 30 23:59 EDT. WaterServices sent March 31 23:00 to April 30 22:45 EDT. So a correctly migrated script gives different results for the first day and the last day.
- **The new API gives more flags.** It flags the same 147 estimated days, and gives a reason, for example ice or equipment. It also flags 2 days that WaterServices showed only as approved.
- **Other changes:** the records can come in a random sequence. The watershed codes have 12 digits instead of 8. The coordinates show the longitude first.

## How to run it

```
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # on Linux or macOS: .venv/bin/python
.venv/Scripts/python -m pytest
```

To run the project in Docker, run `docker build -t usgs-waterservice .` and then `docker run --rm usgs-waterservice`.

To make a new capture, run `python -m capture.capture --label local`. To use a Water Data API key, put it in the environment variable `USGS_API_KEY`. The program sends the key in the `X-Api-Key` header and does not save it. If your network examines secure connections, run `pip install truststore` and add `--system-certs`.

## Writing rules

All documents in this repository use ASD-STE100 Simplified Technical English. The rules are in [STYLE.md](STYLE.md).

## License

Copyright 2026 Quantitative Data Technologies. Code under the [Apache License, Version 2.0](LICENSE). USGS data is in the public domain.
