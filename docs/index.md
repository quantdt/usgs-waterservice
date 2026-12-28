# USGS WaterServices migration, with proof

This project is a worked example. It moves code from the USGS WaterServices APIs to the new USGS Water Data APIs, and it **proves that the results stay the same**. USGS stops WaterServices on **February 22, 2027**.

> Built by Quantitative Data Technologies (QDT) with public USGS data. Not affiliated with or endorsed by the U.S. Geological Survey.

## The problem

For more than ten years, scripts in government, universities and industry got streamflow data and water-level data from USGS WaterServices (`waterservices.usgs.gov`). USGS made and tested new APIs to replace it, but [users must migrate their own code](https://waterdata.usgs.gov/blog/api-waterservices-decom). Before USGS stops the old service, it makes the service slower in steps. This is the [schedule](https://waterdata.usgs.gov/blog/wdfn-waterservices-degradation/). USGS says that the schedule can change.

| Date | What occurs to WaterServices |
| --- | --- |
| November 16, 2026 | 2-second delay on each request |
| January 11, 2027 | The delay increases to 10 seconds |
| January 25, 2027 | The delay increases to 30 seconds |
| January 27, 2027 | First planned outage, approximately 24 hours |
| February 1, 2027 | The delay increases to 60 seconds |
| February 15, 2027 | Second planned outage, approximately 48 hours |
| February 22, 2027 | Shutdown |

The migration is more than a change to a URL. The [USGS migration guide](https://api.waterdata.usgs.gov/docs/ogcapi/migration/) gives these changes:

- Some fields have new names, and USGS removed some fields.
- Times are in UTC.
- Each observation is a separate record.
- One query can get a maximum of three years of continuous data.

**A migrated script can run without errors and still give different numbers.** The only way to know is to compare the old results with the new results. But after February 22, nobody can get the old results again.

## What this project does

1. **It saves the outputs of the old system before the system stops.** Three typical legacy scripts use WaterServices. The project saves each response with its URL, time and SHA-256 checksum. Refer to [The saved evidence](evidence.md).
2. **It migrates the scripts** to the new APIs, and the outputs stay the same. Refer to [Migrated scripts](migrated-scripts.md).
3. **It compares the old results with the new results.** It counts the values that agree, and it explains each difference. This is the main deliverable. Refer to the [Comparison report](comparison.md), and to [Results](findings.md) for what it shows.
4. **It gives a migration runbook** that other persons can use again. Refer to the [Migration guide](migration-guide.md).
5. **It keeps the proof correct after the shutdown.** Each week, a check runs the migrated scripts with the live APIs. It compares their outputs with the saved legacy outputs. Refer to [Scheduled check](check.md).

## Status

| Deliverable | Status |
| --- | --- |
| Legacy scripts (`/dv`, `/iv`, `/site`), in Python | Complete |
| Old outputs and new outputs saved on QDT's computer | Complete: capture `2026-12-28-local` |
| Old outputs and new outputs saved with GitHub Actions | Complete: capture `2026-12-28-actions` ([run log](https://github.com/quantdt/usgs-waterservice/actions/runs/52221686880)) |
| Migrated scripts | Complete |
| Comparison report | Complete: all the values agree, and each of the 24 differences in the outputs has an explanation |
| Migration runbook | Complete: the [Migration guide](migration-guide.md) |
| Scheduled check | Complete: it runs each Monday. The results are on the [Scheduled check](check.md) page |
| DCAT-US 3.0 metadata record | Complete: [`metadata/dcat-us.json`](../metadata/dcat-us.json), examined against the GSA schema |
| Docker image | Complete: the [`Dockerfile`](../Dockerfile) runs the project the same way on each computer |

## Gages and periods

The project uses three stream gages in Virginia: one on a small river, one on a medium river and one on a large river.

| Gage | Name | Drainage area |
| --- | --- | --- |
| 01631000 | South Fork Shenandoah River at Front Royal, VA | 1,634 sq mi |
| 02037500 | James River near Richmond, VA | 6,753 sq mi |
| 01668000 | Rappahannock River near Fredericksburg, VA | 1,595 sq mi |

- **Daily values:** mean daily discharge for water years 2015–2024 (October 1, 2014 to September 30, 2024). That is 3,653 days for each gage.
- **15-minute readings:** discharge and gage height for April 2024, in Eastern Daylight Time.

The two periods are in the past, and USGS approved all the values in them. So USGS will not change the data. If you get the data again later, you should get the same numbers.

## The documentation

| Page | Contents |
| --- | --- |
| [How it works](how-it-works.md) | The parts of the project, how the data moves through them, and the layout of the repository |
| [The saved evidence](evidence.md) | What a capture contains, how the project keeps it safe, and how each person can examine it |
| [Legacy scripts](legacy-scripts.md) | The three WaterServices scripts: their requests, how they read the responses, and their outputs |
| [Migrated scripts](migrated-scripts.md) | The same three scripts for the Water Data APIs, and what changed |
| [Comparison report](comparison.md) | A page that a program makes: each value and each difference in the outputs, with its explanation |
| [Scheduled check](check.md) | A page that a program makes: the latest weekly check and the history of the checks |
| [Results](findings.md) | What the comparison found, and why it is important |
| [Migration guide](migration-guide.md) | The runbook: nine steps to migrate a script, the new requests and fields, the problems to look for, and a checklist |
| [Keys and data](security.md) | How the project keeps the API key safe, and the checks on each push |
| [How to run it](running.md) | How to run the tests, make a capture and make these pages, and the settings on GitHub |
| [How to deploy it](deploy.md) | The live deployment, how to deploy a copy or use a different web server, and the demo on the QDT website |

## License

Copyright 2026 Quantitative Data Technologies. Code under the [Apache License, Version 2.0](../LICENSE). USGS data is in the public domain.
