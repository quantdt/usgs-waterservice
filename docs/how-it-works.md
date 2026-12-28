# How it works

## The parts

| Part | Where | What it does |
| --- | --- | --- |
| Legacy scripts | [`legacy/`](../legacy/) | Three Python scripts written the way analysts used WaterServices: they call the old service, parse its response, and write a CSV summary. See [Legacy scripts](legacy-scripts.md). |
| Capture tool | [`capture/capture.py`](../capture/capture.py) | Calls both the old and the new service for the same gages and periods, saves every response exactly as received, records how each was obtained, and runs the legacy scripts on the saved responses. |
| Saved captures | [`captures/`](../captures/) | One folder per capture. These files are the evidence; they are never edited. See [The saved evidence](evidence.md). |
| Tests | [`tests/`](../tests/) | Prove, with no network access, that every saved file is intact and that the legacy outputs rebuild exactly from the saved responses. |
| Migrated scripts | [`migrated/`](../migrated/) | The same three scripts, rewritten for the USGS Water Data APIs, writing the same output files. See [Migrated scripts](migrated-scripts.md). |
| Comparison | [`compare/compare.py`](../compare/compare.py) | Compares legacy and migrated results value by value, explains every difference with a written rule, and generates the [Comparison report](comparison.md). Any unexplained difference fails the tests. |
| Scheduled check | [`compare/check.py`](../compare/check.py), [`checks/`](../checks/) | Every Monday, a GitHub Actions job reruns the migrated scripts against the live APIs, compares them with the saved legacy outputs, commits the result to `checks/`, and publishes the [Scheduled check](check.md) page, so the proof keeps working after WaterServices is gone. |
| Documentation | [`docs/`](../docs/) | These pages, in Markdown and HTML. |

## How data flows

1. **Capture, while both systems are up.** The capture tool sends the three legacy requests to WaterServices and the matching requests to the new Water Data APIs, on the same day. Each response body is written to disk byte for byte, and the tool records its URL, request time, selected response headers, size and SHA-256 checksum in `manifest.json`.
2. **Run the legacy scripts on the saved responses.** Each script's `parse` and `summarize` steps run on its saved response, and the results are saved as CSV files with their own checksums. From now on, the legacy results never need the old service again.
3. **Test.** The tests recompute every checksum and rebuild every legacy output from the saved responses. If either changes, the tests fail.
4. **Migrate and compare.** The migrated scripts read the new system's data. The comparison lines up each old value with its new counterpart and reports matches and differences.
5. **Keep checking.** After the shutdown, the scheduled check reruns the migrated scripts against the live new APIs and compares them with the saved legacy outputs.

## Design rules

- **Evidence is never edited.** A capture folder is written once. A new capture goes in a new folder.
- **Keep every byte.** Git is told not to change line endings in `captures/` (see `.gitattributes`), because changing even one byte would break the checksums.
- **The legacy side must work offline.** Every legacy script can read a saved response (`--raw-in`) instead of calling the service, so the comparison can be rerun after February 22, 2027.
- **Fixed, approved data.** The periods are in the past and fully approved, so differences come from the migration, not from USGS revising the data.
- **No key on disk.** The API key travels only in a request header and is never written to any file. See [Keeping keys and data safe](security.md).
- **Small and polite.** The capture makes three requests to the old service and twelve to the new one. WaterServices is already slowed down for everyone; the capture does not add load beyond what it needs.

## Repository layout

```
usgs-waterservice/
├── legacy/                 the three WaterServices scripts
│   ├── daily_flow.py       /dv: annual streamflow summary
│   ├── continuous.py       /iv: daily peaks from 15-minute readings
│   └── site_info.py        /site: gage descriptions
├── migrated/               the same scripts on the Water Data APIs
│   ├── waterdata.py        shared client: key header, retries, paging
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
├── .github/workflows/      secret scan, SBOM, documentation site
└── requirements.txt        pinned Python packages
```

## GitHub Actions workflows

| Workflow | When it runs | What it does |
| --- | --- | --- |
| Tests | Every push and pull request | Runs the offline tests: checksums, legacy outputs rebuilt from saved responses, every legacy/migrated difference explained, and the published report and HTML up to date |
| Secret scan | Every push and pull request, and weekly | Scans the whole git history for API keys with gitleaks |
| SBOM | Every push to `master`, and each release | Writes a software bill of materials |
| Site | Every push to `master` | Builds these pages, checks their accessibility and scans them for keys, then publishes them to GitHub Pages |
| Capture | By hand only | Makes an official capture on GitHub's servers, so the public run log is independent evidence of when and how the data was saved |
| Scheduled check | Every Monday, or by hand | Reruns the migrated scripts against the live APIs, compares them with the saved legacy outputs, commits the result, and starts the Site workflow to publish it. The run fails if the check fails |

The shared steps come from QDT's [showcase template](https://github.com/quantdt/showcase-template).
