# How to deploy it

This demo does not need a server. GitHub Pages serves the documentation site, and GitHub Actions runs the capture, the tests and the weekly check. This page tells how the live deployment operates, how to deploy a copy, and how to put the site on a different web server.

## The live deployment

| Item | Address |
| --- | --- |
| Documentation site | <https://quantdt.github.io/usgs-waterservice/> |
| Demos page on the QDT website | <https://www.quantdt.com/demos/> |

Each push to `master` starts the **Site** workflow. The workflow makes the HTML pages from `docs/`, and it examines their accessibility and scans them for keys. If all the checks pass, it publishes the pages to GitHub Pages. If a check fails, the workflow stops, and the live site does not change.

To deploy the site without a push, do these steps:

1. On GitHub, open the repository and select **Actions**.
2. Select **Site**, and then select **Run workflow** on the `master` branch.
3. When the run is complete, open the documentation site and examine the changes.

The **Scheduled check** workflow also publishes the site after each weekly check.

## Deploy a copy in a different GitHub account

An agency or a partner can deploy a copy of the demo in its own GitHub account. The copy keeps the saved captures, so the comparison and the weekly check operate after WaterServices stops.

> **CAUTION:** Do not put an API key in a file in the repository. The repository is public, and each person who can see a key can use it.

1. Make a copy of the repository on GitHub, for example with **Fork** or **Use this template**.
2. In **Settings → General → Default branch**, make sure that the default branch is `master`.
3. In **Settings → Pages**, set the source to **GitHub Actions**.
4. In **Settings → Environments**, make an environment with the name `data`.
5. In the `data` environment, add `master` to the deployment branches.
6. In the `data` environment, add the secret `USGS_API_KEY` with your Water Data API key.
7. In **Settings → Environments → `github-pages`**, make sure that `master` can deploy.
8. Change the addresses and the contact in the files that the next table shows.
9. Push the changes to `master`, and make sure that each workflow is successful.

| File | What to change |
| --- | --- |
| `docs/build.py`, `tests/test_docs.py` | The account name `quantdt` in `SOURCE_LINK` and in `test_the_site_does_not_link_to_the_source_code`: the name of your GitHub account. Then the site shows each link to your repository as plain text |
| `metadata/build_dcat.py` | `REPO`, `RAW`, `SITE` and `CONTACT`: your addresses and your contact |
| `capture/capture.py`, `migrated/waterdata.py` | The `User-Agent` text that the programs send with each request |
| `.github/workflows/capture.yml`, `.github/workflows/check.yml` | The `user.name` and `user.email` of the commits that the workflows make |

After you change `metadata/build_dcat.py`, run `python -m metadata.build_dcat` to make the metadata record again. After you change `docs/build.py`, run `python docs/build.py` to make the HTML pages again.

## Deploy the site on a different web server

The documentation site is a set of static files. Each web server that can serve static files can serve it. To make the files, run this command:

```
python docs/build.py --out _site
```

Then copy the contents of the `_site` folder to the web server. The pages use relative links, so they operate in each folder.

For example, cloud.gov can serve static files with its static file buildpack:

```
cf push usgs-waterservice-docs -p _site -b staticfile_buildpack
```

QDT did not test the deployment on cloud.gov.

## Run the weekly check on a different computer

You can run the check on a computer that you control, for example with Docker and a scheduler. This command runs the check with the live APIs:

```
docker run --rm -e USGS_API_KEY usgs-waterservice python -m compare.check
```

The command shows the result, and it stops with an error if the check fails. It does not commit a result. To keep a record of the results, use the **Scheduled check** workflow on GitHub. Refer to [How to run it](running.md) to make the image.

## The demo on the QDT website

QDT shows this demo on the [Demos page](https://www.quantdt.com/demos/) of its website. That page gives the problem, the NAICS codes, the PSC code and a link to the live demo. It also gives the results, the standards, the data and the technology. It does not link to the source code. When the demo changes, QDT also changes that page.
