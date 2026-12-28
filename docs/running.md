# Running it

## Set up

You need Python 3.12 or later and git.

```
git clone https://github.com/quantdt/usgs-waterservice.git
cd usgs-waterservice
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
```

On Linux or macOS, use `.venv/bin/python` in place of `.venv/Scripts/python` throughout.

## Run the tests

```
.venv/Scripts/python -m pytest
```

The tests need no network access. They check every saved file against its checksum and rebuild every legacy output from the saved responses.

## Run a legacy script

From a saved response, which works at any time:

```
.venv/Scripts/python -m legacy.continuous --raw-in captures/2026-12-28-local/raw/legacy_iv.json --out continuous_daily_summary.csv
```

Against the live service, which works only until February 22, 2027:

```
.venv/Scripts/python -m legacy.continuous --out continuous_daily_summary.csv
```

## Run a migrated script

From the saved capture, or live against the Water Data APIs:

```
.venv/Scripts/python -m migrated.continuous --raw-dir captures/2026-12-28-actions/raw --out continuous_daily_summary.csv
.venv/Scripts/python -m migrated.continuous --out continuous_daily_summary.csv
```

## Run the comparison

```
.venv/Scripts/python -m compare.compare
.venv/Scripts/python -m compare.compare --markdown docs/comparison.md
```

The first prints a one-line summary; it exits with an error if any difference is unexplained. The second regenerates the [Comparison report](comparison.md); rebuild the HTML afterwards. Add `--capture captures/<name>` to compare another capture, and `--json FILE` for the full results.

## Run the scheduled check

```
.venv/Scripts/python -m compare.check
.venv/Scripts/python -m compare.check --offline
```

The first runs the migrated scripts against the live APIs and compares them with the saved legacy outputs; the second does a dry run on the saved responses, with no network. Neither records anything unless you add `--record`; recorded results normally come only from GitHub Actions. Add `--system-certs` on a network that inspects secure connections.

## Make a capture

```
.venv/Scripts/python -m capture.capture --label local
```

This writes a new folder, `captures/<UTC date>-local/`, and refuses to overwrite one that already has files. A capture takes about a minute, most of it waiting on WaterServices.

| Option | Use |
| --- | --- |
| `--label NAME` | Where the capture ran, used in the folder name: `local` or `actions` |
| `--out FOLDER` | Write somewhere else |
| `--legacy-only` | Save only the WaterServices responses |
| `--system-certs` | Trust the operating system's certificates. Needed on networks that inspect secure connections, where Python otherwise reports a certificate error. Requires `pip install truststore` |

To use an API key, set `USGS_API_KEY` in the environment first. Run the tests after every capture.

## Build these pages

The HTML pages are built from the Markdown pages in `docs/`:

```
.venv/Scripts/python docs/build.py
```

This rewrites `docs/*.html`. Commit the Markdown and HTML together; a test fails if the HTML is out of date. To build a copy for publishing elsewhere, add `--out FOLDER`.

## On GitHub

| Workflow | How to run it |
| --- | --- |
| Capture | **Actions → Capture → Run workflow**, on `master`. It makes a capture on GitHub's servers with the API key, checks it for the key's value, runs the tests, and commits it to `master` |
| Scheduled check | Runs every Monday at 07:17 UTC, or by hand: **Actions → Scheduled check → Run workflow**. Commits the result to `checks/` and republishes these pages. GitHub pauses scheduled workflows in a public repository after 60 days without activity; if that happens, re-enable it on the Actions tab |
| Site | Runs on every push to `master`, or by hand. Publishes these pages at `https://quantdt.github.io/usgs-waterservice/` |
| Secret scan, SBOM | Run on their own; see [How it works](how-it-works.md) |

### One-time repository settings

This repository works on the `master` branch. These settings are needed once, by the repository owner:

1. **Settings → General → Default branch:** switch to `master`.
2. **Settings → Environments → `data`:** under deployment branches, add `master`. Only workflows on `master` can then read `USGS_API_KEY`.
3. **Settings → Environments → `github-pages`:** replace `main` with `master`.
4. **Settings → Pages:** source **GitHub Actions**.
5. Delete the `main` branch, which holds only the template's first commit.
