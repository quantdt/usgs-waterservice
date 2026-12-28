# USGS WaterServices migration, with proof

This project is a worked example of moving code off the USGS WaterServices APIs, which USGS shuts down on **February 22, 2027**, to the new USGS Water Data APIs, and of **proving that the results still match**.

> Built by Quantitative Data Technologies (QDT) with public USGS data. Not affiliated with or endorsed by the U.S. Geological Survey.

## The problem

For more than a decade, scripts across government, academia and industry have pulled streamflow and water-level data from USGS WaterServices (`waterservices.usgs.gov`). USGS has built and tested replacement APIs, but [users must migrate their own code](https://waterdata.usgs.gov/blog/api-waterservices-decom). USGS is slowing the old service down in steps before it shuts it off ([schedule](https://waterdata.usgs.gov/blog/wdfn-waterservices-degradation/), which USGS says may change):

| Date | What happens to WaterServices |
| --- | --- |
| November 16, 2026 | 2-second delay on every request |
| January 11, 2027 | Delay rises to 10 seconds |
| January 25, 2027 | Delay rises to 30 seconds |
| January 27, 2027 | First planned outage, about 24 hours |
| February 1, 2027 | Delay rises to 60 seconds |
| February 15, 2027 | Second planned outage, about 48 hours |
| February 22, 2027 | Shutdown |

The migration is more than a URL change. Under the [USGS migration guide](https://api.waterdata.usgs.gov/docs/ogcapi/migration/), fields are renamed or removed, times are in UTC, each observation is its own record, and continuous data is limited to three years per query. **A migrated script can run without errors and still give different numbers.** The only way to know is to compare old and new results, and the old side of that comparison disappears on February 22.

## What this project does

1. **Saves the old system's outputs before it goes away.** Three typical legacy scripts are run against WaterServices, and every response is saved with its URL, time and SHA-256 checksum. See [The saved evidence](evidence.md).
2. **Migrates the scripts** to the new APIs. *(In progress.)*
3. **Compares old and new results**, counting the values that match and explaining every difference. This is the main deliverable. *(In progress; early findings are in [Findings](findings.md).)*
4. **Writes a migration runbook** that others can reuse. A draft is in [Migration guide](migration-guide.md).
5. **Keeps the proof working after the shutdown** with a scheduled check that reruns the migrated scripts against the saved outputs. *(Planned.)*

## Status

| Deliverable | Status |
| --- | --- |
| Legacy scripts (`/dv`, `/iv`, `/site`), in Python | Done |
| Old and new outputs saved, on QDT's computer | Done: capture `2026-12-28-local` |
| Old and new outputs saved, by GitHub Actions | Done: capture `2026-12-28-actions` ([run log](https://github.com/quantdt/usgs-waterservice/actions/runs/52221686880)) |
| Migrated scripts | Next |
| Comparison report | Early findings only |
| Migration runbook | Draft |
| Scheduled check | Planned |

## Gages and periods

Three Virginia stream gages, chosen to cover a small, a medium and a large river:

| Gage | Name | Drainage area |
| --- | --- | --- |
| 01631000 | South Fork Shenandoah River at Front Royal, VA | 1,634 sq mi |
| 02037500 | James River near Richmond, VA | 6,753 sq mi |
| 01668000 | Rappahannock River near Fredericksburg, VA | 1,595 sq mi |

- **Daily values:** mean daily discharge for water years 2015–2024 (October 1, 2014 to September 30, 2024), 3,653 days per gage.
- **Continuous readings:** 15-minute discharge and gage height for April 2024, Eastern Daylight Time.

Both periods are in the past and every value in them is approved by USGS, so the data will not be revised. A later rerun should return the same numbers.

## The documentation

| Page | What it covers |
| --- | --- |
| [How it works](how-it-works.md) | The parts of the project, how data flows through them, and the repository layout |
| [The saved evidence](evidence.md) | What a capture contains, how it is protected, and how anyone can verify it |
| [Legacy scripts](legacy-scripts.md) | The three WaterServices scripts: requests, parsing and outputs |
| [Migration guide](migration-guide.md) | Draft runbook: how WaterServices requests and fields map to the new APIs, and the pitfalls |
| [Findings](findings.md) | What the comparison has found so far |
| [Keeping keys and data safe](security.md) | How the API key is protected, and the checks on every push |
| [Running it](running.md) | Running the tests, making a capture, building these pages, and the GitHub setup |

## License

Copyright 2026 Quantitative Data Technologies. Code under the [Apache License, Version 2.0](../LICENSE). USGS data is in the public domain.
