# How it works

## The parts

| Part | Location | What it does |
| --- | --- | --- |
| Legacy scripts | [`legacy/`](../legacy/) | Three Python scripts that use WaterServices as analysts did. They send a request to the old service, read its response, and write a summary in a CSV file. Refer to [Legacy scripts](legacy-scripts.md). |
| Capture tool | [`capture/capture.py`](../capture/capture.py) | Sends requests to the old service and to the new service for the same gages and periods. It saves each response exactly as it got it, and it keeps a record of how it got each one. Then it runs the legacy scripts on the saved responses. |
| Saved captures | [`captures/`](../captures/) | One folder for each capture. These files are the evidence. Nobody changes them. Refer to [The saved evidence](evidence.md). |
| Tests | [`tests/`](../tests/) | Prove, without a network connection, that each saved file has no changes. They also prove that the saved responses give exactly the same legacy outputs again. |
| Migrated scripts | [`migrated/`](../migrated/) | The same three scripts, written again for the USGS Water Data APIs. They write the same output files. Refer to [Migrated scripts](migrated-scripts.md). |
| Comparison | [`compare/compare.py`](../compare/compare.py) | Compares each legacy value and each legacy result with its migrated equivalent. It explains each difference with a written rule, and it makes the [Comparison report](comparison.md). If a difference has no explanation, the tests fail. |
| Scheduled check | [`compare/check.py`](../compare/check.py), [`checks/`](../checks/) | Each Monday, a GitHub Actions job runs the migrated scripts again with the live APIs. It compares the results with the saved legacy outputs and commits the result to `checks/`. Then it publishes the [Scheduled check](check.md) page. So the proof stays correct after WaterServices stops. |
| Documentation | [`docs/`](../docs/) | These pages, in Markdown and HTML. |

## How the data moves

1. **The capture tool saves the data while the two systems operate.** On one day, it sends the three legacy requests to WaterServices. It sends the equivalent requests to the new Water Data APIs.
2. **The tool writes each response body to the disk, byte for byte.** In `manifest.json`, it keeps the URL, time, selected headers, size and SHA-256 checksum.
3. **The legacy scripts run on the saved responses.** The `parse` step and the `summarize` step of each script read the saved response. The tool saves the results as CSV files with their own checksums. After this, the legacy results do not need the old service again.
4. **The tests examine the saved files.** They calculate each checksum again. They also make each legacy output again from the saved responses. If a checksum or an output changes, the tests fail.
5. **The migrated scripts read the data from the new system.** Then the comparison puts each old value next to its new equivalent. It shows where the values agree and where they are different.
6. **The scheduled check continues each week.** After the shutdown, it runs the migrated scripts with the live new APIs. It compares their outputs with the saved legacy outputs.

## Design rules

- **Nobody changes the evidence.** The tool writes a capture folder one time. A new capture goes into a new folder.
- **Keep each byte.** The file `.gitattributes` tells Git not to change the line endings in `captures/`. A change to one byte makes the checksums incorrect.
- **The legacy side must operate without a network connection.** Each legacy script can read a saved response (`--raw-in`). It does not have to send a request to the service. So you can do the comparison again after February 22, 2027.
- **Fixed, approved data.** The periods are in the past, and USGS approved all their data. So the differences come from the migration, and not from changes to the data.
- **No key on the disk.** The API key goes only in a request header. No program writes it to a file. Refer to [Keys and data](security.md).
- **Small and polite.** The capture sends three requests to the old service and twelve requests to the new service. WaterServices is already slower for all users. The capture does not add more load than it must.

## Repository layout

```
usgs-waterservice/
├── legacy/                 the three WaterServices scripts
│   ├── daily_flow.py       /dv: annual streamflow summary
│   ├── continuous.py       /iv: daily peaks from 15-minute readings
│   └── site_info.py        /site: gage descriptions
├── migrated/               the same scripts on the Water Data APIs
│   ├── waterdata.py        shared client: key header, retries, pages
│   ├── daily_flow.py
│   ├── continuous.py
│   └── site_info.py
├── compare/
│   ├── compare.py          compares and explains; writes docs/comparison.md
│   └── check.py            the weekly live check; writes docs/check.md
├── checks/                 results of the weekly check: latest.json, latest/, history.csv
├── capture/
│   └── capture.py          saves old and new responses on the same day
├── captures/
│   └── 2026-12-28-local/   one saved capture
│       ├── raw/            responses exactly as received
│       ├── outputs/legacy/ legacy script results
│       ├── manifest.json   how each file was obtained
│       └── SHA256SUMS      checksums, in the standard format
├── tests/                  offline checks: captures, comparison, docs
├── docs/                   this documentation (Markdown, and HTML built from it)
├── .github/workflows/      tests, secret scan, SBOM, docs style, site, capture, check
├── STYLE.md                the STE writing rules
└── requirements.txt        pinned Python packages
```

## GitHub Actions workflows

| Workflow | When it runs | What it does |
| --- | --- | --- |
| Tests | Each push and each pull request | Runs the tests that do not need a network connection. They examine the checksums and make the legacy outputs again from the saved responses. They make sure that each difference has an explanation, and that the published report and HTML are current. |
| Docs style | Each push and each pull request | Examines the Markdown and HTML documents against the STE writing rules in [`STYLE.md`](../STYLE.md). An error stops the workflow. |
| Secret scan | Each push and each pull request, and each week | Scans the full git history for API keys with gitleaks |
| SBOM | Each push to `master`, and each release | Writes a software bill of materials |
| Site | Each push to `master` | Makes these pages, examines their accessibility and scans them for keys. Then it publishes them to GitHub Pages. |
| Capture | Only when you start it | Makes an official capture on the GitHub servers. The public run log is independent evidence of when and how QDT saved the data. |
| Scheduled check | Each Monday, or when you start it | Runs the migrated scripts again with the live APIs, and compares their outputs with the saved legacy outputs. It commits the result, and starts the Site workflow to publish it. If the check fails, the run fails. |

The shared steps come from the QDT [showcase template](https://github.com/quantdt/showcase-template).
