# How to run it

## Install the project

You must have Python 3.12 or later, and git.

```
git clone https://github.com/quantdt/usgs-waterservice.git
cd usgs-waterservice
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
```

On Linux or macOS, use `.venv/bin/python` in place of `.venv/Scripts/python` in all the commands on this page.

## Run the tests

```
.venv/Scripts/python -m pytest
```

The tests do not need a network connection. They compare each saved file with its checksum. They also make each legacy output again from the saved responses.

## Run a legacy script

You can run a legacy script from a saved response at any time:

```
.venv/Scripts/python -m legacy.continuous --raw-in captures/2026-12-28-local/raw/legacy_iv.json --out continuous_daily_summary.csv
```

You can run a legacy script with the live service only until February 22, 2027:

```
.venv/Scripts/python -m legacy.continuous --out continuous_daily_summary.csv
```

## Run a migrated script

You can run a migrated script from the saved capture, or with the live Water Data APIs:

```
.venv/Scripts/python -m migrated.continuous --raw-dir captures/2026-12-28-actions/raw --out continuous_daily_summary.csv
.venv/Scripts/python -m migrated.continuous --out continuous_daily_summary.csv
```

## Run the comparison

```
.venv/Scripts/python -m compare.compare
.venv/Scripts/python -m compare.compare --markdown docs/comparison.md
```

The first command shows a summary on one line. If a difference has no explanation, the command stops with an error. The second command makes the [Comparison report](comparison.md) again. After that command, make the HTML again. To compare a different capture, add `--capture captures/<name>`. To get the full results, add `--json FILE`.

## Run the scheduled check

```
.venv/Scripts/python -m compare.check
.venv/Scripts/python -m compare.check --offline
```

The first command runs the migrated scripts with the live APIs. It compares their outputs with the saved legacy outputs. The second command does a test run on the saved responses, without a network connection. The commands do not keep a record unless you add `--record`. Usually, only GitHub Actions keeps records of the checks. If your network examines secure connections, add `--system-certs`.

## Make a capture

```
.venv/Scripts/python -m capture.capture --label local
```

This command writes a new folder, `captures/<UTC date>-local/`. It does not write over a folder that already has files. A capture takes approximately one minute, and most of that time is the wait for WaterServices.

| Option | Use |
| --- | --- |
| `--label NAME` | The location where the capture ran. The tool uses it in the name of the folder: `local` or `actions` |
| `--out FOLDER` | Writes to a different folder |
| `--legacy-only` | Saves only the WaterServices responses |
| `--system-certs` | Uses the certificates of the operating system. If your network examines secure connections, Python shows a certificate error without this option. You must also run `pip install truststore` |

To use an API key, put it in the environment variable `USGS_API_KEY` first. After each capture, run the tests.

## Run it in Docker

You can run the project in a Docker image. Then it runs the same way on each computer. You must have Docker.

```
docker build -t usgs-waterservice .
docker run --rm usgs-waterservice
docker run --rm usgs-waterservice python -m compare.compare
docker run --rm -e USGS_API_KEY usgs-waterservice python -m compare.check
```

The first command makes the image. The second command runs the tests. The third command runs the comparison. The fourth command runs the scheduled check with the live APIs.

To give the API key to the image, use `-e USGS_API_KEY` without a value. Then Docker copies the value from your environment, and the key is not in your command history. The file `.dockerignore` keeps `.env` out of the image, so the image never contains a key. The image runs as a user without administrator rights.

## Make the metadata record

```
.venv/Scripts/python -m metadata.build_dcat
```

This command makes `metadata/dcat-us.json` again from the manifests of the captures. Then it examines the record against the DCAT-US 3.0 schema. After a new capture, run this command, and commit the record with the capture. The Capture workflow does this automatically.

## Make these pages

The program `docs/build.py` makes the HTML pages from the Markdown pages in `docs/`:

```
.venv/Scripts/python docs/build.py
```

This command writes `docs/*.html` again. Commit the Markdown and the HTML together. If the HTML is not current, a test fails. To make a copy for publication in a different location, add `--out FOLDER`. The copy also gets `style.css`, `site.js` and the fonts in `docs/fonts/`.

The program adds the layout to the text of the Markdown pages:

- **The overview page** shows the main result first: the schedule of the shutdown, four key figures and the sections in tabs. The program calculates the key figures from the reference capture and from `checks/latest.json`. So the figures always agree with the evidence, and a test makes sure of this.
- **The other pages** have a list of the pages on the left. Each `##` section is a card that opens and closes. The list `PAGES` in `docs/build.py` gives the number of sections that are open at the start.
- **Without JavaScript,** all the sections and all the tabs are open. A link to a part of a closed section opens that section.
- **No links to the source code.** The repositories can become private. So a link in the Markdown to a file or a folder of the repository becomes plain text on the site. A link to a QDT page on GitHub also becomes plain text. The pages give the number of a GitHub Actions run as plain text, without a link to its log.

## Examine the text

All documents in this repository use ASD-STE100 Simplified Technical English. The rules are in [`STYLE.md`](../STYLE.md). To examine the documents, run this command from the root of the repository:

```
.venv/Scripts/python .github/actions/ste-check/ste_check.py .
```

The **Docs style** workflow does the same check on each push.

## On GitHub

| Workflow | How to run it |
| --- | --- |
| Capture | On `master`, select **Actions → Capture → Run workflow**. The workflow makes a capture on the GitHub servers with the API key, and examines it for the value of the key. Then it runs the tests and commits the capture to `master` |
| Scheduled check | It runs each Tuesday at 07:17 UTC. To start it yourself, select **Actions → Scheduled check → Run workflow**. It commits the result to `checks/` and publishes these pages again. If a public repository has no activity for 60 days, GitHub stops its scheduled workflows. If this occurs, start the workflow again on the Actions tab |
| Site | It runs on each push to `master`, and you can also start it yourself. It publishes these pages at `https://quantdt.github.io/usgs-waterservice/` |
| Secret scan, SBOM, Docs style, Tests, Docker image | They run automatically. Refer to [How it works](how-it-works.md) |

### Repository settings

This repository uses the `master` branch. The owner of the repository does these steps one time:

1. In **Settings → General → Default branch**, change the default branch to `master`.
2. In **Settings → Environments → `data`**, add `master` to the deployment branches. Then only workflows on `master` can read `USGS_API_KEY`.
3. In **Settings → Environments → `github-pages`**, replace `main` with `master`.
4. In **Settings → Pages**, set the source to **GitHub Actions**.
5. Delete the `main` branch. It holds only the first commit from the template.
