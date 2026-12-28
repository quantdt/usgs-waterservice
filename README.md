# QDT showcase template

The starting point for every Quantitative Data Technologies (QDT) showcase repository. Each showcase is a working demo built on public U.S. government data, with its code, data pipeline and documentation in one public repository.

> Built by QDT with public data. Not affiliated with or endorsed by any government agency.

## Start a new showcase from this template

1. On GitHub, choose **Use this template → Create a new repository**, owner `quantdt`, visibility **Public**. Use a short, plain name: it becomes the demo address, `https://quantdt.github.io/<name>/`.
2. In the new repository's settings:
   - **Pages:** set **Source** to **GitHub Actions**.
   - **Environments:** create an environment named `data`. Under **Deployment branches and tags**, choose **Selected branches and tags** and add `main`. Add the showcase's API keys here as **environment secrets**, not as repository secrets.
   - **Actions → General:**
     - **Actions permissions:** choose **Allow quantdt, and select non-quantdt, actions and reusable workflows**, tick **Allow actions created by GitHub**, and allow `r-lib/actions/*` and `anchore/sbom-action@*`.
     - **Fork pull request workflows:** require approval for all external contributors.
     - **Workflow permissions:** **Read repository contents and packages permissions**.
   - **Advanced Security:** turn on secret scanning, push protection and private vulnerability reporting.
3. Delete `.github/workflows/template-selftest.yml` and the `tests/fixture-site/` folder. They test the template itself.
4. In `.github/workflows/site.yml`, set `install-command` and `build-command`, and the schedule. If the showcase loads data with API keys, follow the steps in its `load-data` example.
5. List the showcase's key names in `.env.example`, and in `.github/dependabot.yml` add the package ecosystems it uses.
6. Replace the placeholders (`SHOWCASE_NAME`, `REPOSITORY`, `YYYY-MM-DD`) in `code.json` and `manifest.yml`. Delete `manifest.yml` if the showcase has no web app.
7. On your PC, run `pip install pre-commit` once, then `pre-commit install` in the new clone, so gitleaks checks each commit.
8. Rewrite this README using the layout below.

## What runs on GitHub Actions

| Workflow | When | What it does |
| --- | --- | --- |
| `site.yml` | Push to `main`, pull requests, nightly, by hand | Calls `reusable-pages.yml`: installs, builds, checks accessibility, deploys to GitHub Pages. Pull requests build and check but do not deploy. |
| `sbom.yml` | Push to `main`, each published release, by hand | Calls `reusable-sbom.yml`: writes a CycloneDX SBOM as a workflow artifact, and attaches it to the release. |
| `secret-scan.yml` | Every push and pull request, weekly, by hand | Calls `reusable-secret-scan.yml`: scans the full git history with gitleaks. |
| `template-selftest.yml` | Template repository only | Runs `reusable-pages.yml` on a two-page fixture site without deploying, and checks that the secret checks catch planted fake keys. |

Showcase repositories call the reusable workflows from this repository (`quantdt/showcase-template/...@main`), so a fix made here reaches every showcase on its next run.

### `reusable-pages.yml` inputs

| Input | Default | Purpose |
| --- | --- | --- |
| `build-command` | required | Builds the finished static site into `site-dir` |
| `site-dir` | `_site` | Folder with the finished site; must contain `index.html` |
| `install-command` | empty | Installs dependencies before the build |
| `python-version` | `3.12` | Python to set up; empty skips it |
| `r-version` | empty | R to set up, such as `release`; empty skips it |
| `node-version` | `24` | Node.js to set up; the accessibility check needs it |
| `data-artifact` | empty | Artifact from an earlier job (such as `load-data`) to download before the build |
| `data-dir` | `data` | Where `data-artifact` is downloaded |
| `a11y-max-pages` | `50` | Most pages to check; sampled evenly, `index.html` always included; `0` turns it off |
| `deploy` | `true` | Deploy to GitHub Pages after the checks pass |

### Accessibility check

Every build serves the finished site locally and runs [pa11y-ci](https://github.com/pa11y/pa11y-ci) against it, with both the axe and HTML_CodeSniffer engines, to WCAG 2 AA. Any error fails the build, so nothing inaccessible is deployed. These automated checks support the manual DHS Trusted Tester review; they do not replace it.

## Keeping API keys private

The live demos never need a key: keys are used only by the scheduled data load, and the published site serves stored data. These controls keep it that way.

| Risk | Control |
| --- | --- |
| A key is committed | `.env` is ignored by git. gitleaks checks each commit on your PC (`.pre-commit-config.yaml`) and every push in CI (`secret-scan.yml`). `.gitleaks.toml` adds rules for federal data API keys, which GitHub push protection does not recognize. |
| The wrong code reads a key | Keys sit in the `data` environment, which only `main` can use. Only the `load-data` job names them, one by one; the build and deploy jobs get none. Secrets are never given to pull requests. Every third-party action is pinned to a full commit ID, and Dependabot updates the pins. |
| A key ends up in the data or the site | After loading, the `leak-check` action searches the data for each key's exact value, as is and URL-encoded, and fails before anything is uploaded. Before deploying, gitleaks scans the built site. |
| A key appears in a log | Logs in a public repository are public. GitHub hides a secret only when it appears exactly as stored, so data loaders never print request URLs or turn on verbose HTTP logging. Send keys in a request header where the API allows it; otherwise remove the key from any URL that is logged or saved. |
| A key reaches the browser | Nothing in a static site, a Shinylive app, or browser JavaScript can hold a key. Any key a hosted app needs live is set in the host's own settings, never in the repository or `manifest.yml`. |

If a key leaks: **revoke it with its issuer first**, then replace the secret, then clean up. Rewriting git history does not remove what GitHub has already stored or cached.

## Rules every showcase follows

- **Store, then serve.** No page calls a government API on each view. A scheduled job loads the data, and the demo reads the stored copy.
- **No secrets in git.** API keys live only in GitHub Actions secrets. Give each job only the secrets it needs.
- **Identity.** Do not use the USWDS banner "An official website of the United States government", the .gov lock notice, the USWDS identifier, or any agency seal or logo. Show the notice above on every page.
- **Accessibility.** Build to WCAG 2.1 AA and Section 508.
- **Built output stays out of git.** Sites are deployed to GitHub Pages as an Actions artifact. Commit only small, stable data outputs.

## README layout for a showcase

1. **Title** and the problem it solves, in one line.
2. **Live demo** link.
3. **What it shows:** the methods and the standards it meets (USWDS, Section 508, SBOM).
4. **Data sources,** with links and any required attribution notices.
5. **Stack** and how to run it locally.
6. **How the data is refreshed:** the scheduled job and its timing.
7. **License:** Apache 2.0 (see `LICENSE` and `NOTICE`).

## What this template contains

| File | Purpose |
| --- | --- |
| `.github/workflows/` | Reusable and caller workflows described above |
| `.github/actions/setup-gitleaks/` | Installs a pinned, checksum-verified gitleaks |
| `.github/actions/leak-check/` | Fails if files contain the value of a named secret |
| `.github/dependabot.yml` | Weekly update checks for GitHub Actions |
| `.gitleaks.toml`, `.pre-commit-config.yaml` | Secret-scanning rules, and the local commit check |
| `.env.example` | Names of the keys the showcase needs, without values |
| `tests/fixture-site/` | Test input for the template self-test; not a layout |
| `LICENSE`, `NOTICE` | Apache License 2.0 and QDT copyright notice |
| `SECURITY.md` | How to report a vulnerability |
| `code.json` | Code metadata for public-code inventories |
| `manifest.yml` | Cloud Foundry manifest, so an agency can deploy the app on cloud.gov |
| `.gitignore`, `.gitattributes` | Keeps secrets, environments and built sites out of git |

The page layout (USWDS) is not part of this template yet.

## License

Copyright 2026 Quantitative Data Technologies. Licensed under the [Apache License, Version 2.0](LICENSE).
