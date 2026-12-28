# Keeping keys and data safe

This repository is public, so its code, history, workflow logs and workflow artifacts can be read by anyone. The one secret it uses, a USGS Water Data API key, must never appear in any of them.

## The API key

- **What it is for:** the key raises the Water Data APIs' hourly request limit. The APIs also work without it, and WaterServices never needs one.
- **Where it lives:** as the environment secret `USGS_API_KEY` in this repository's `data` environment on GitHub, and nowhere else. On a developer's computer it can be set in a `.env` file, which git ignores; `.env.example` lists the name without a value.
- **How it is sent:** only in the `X-Api-Key` request header, never as the `api_key` URL parameter. So it cannot end up in a saved URL, a log line or a manifest.
- **What is saved:** response headers only, never request headers. The manifest records whether a key was used (`api_key_used`), not the key.
- **Defense in depth:** the capture tool's `redact()` replaces any `api_key`, `apikey` or `key` URL parameter with `REDACTED` before a URL is printed or saved, in case a key is ever passed that way by mistake.

## Who can use the key

- Only workflows running from the `master` branch can use the `data` environment.
- Only the Capture and Scheduled check jobs name `USGS_API_KEY`. The site, tests, SBOM and secret-scan jobs get no keys.
- Workflows started by pull requests never receive secrets.
- Every third-party action is pinned to a full commit ID, so a hijacked action version cannot run with access to the key.

## Checks on every change

| Check | When | What it catches |
| --- | --- | --- |
| gitleaks, full history | Every push and pull request, and weekly | Keys committed anywhere in the history. `.gitleaks.toml` adds rules for federal data API keys, keys in URLs, and keys in `X-Api-Key` headers |
| Leak check on a capture or check result | In the Capture and Scheduled check jobs, before anything is committed | The exact value of `USGS_API_KEY`, as is or URL-encoded, in any saved file |
| gitleaks, built site | Before the documentation site is published | Anything that looks like a key in the published pages |
| Tests | Locally and in CI | A saved URL containing a key |

## If the key leaks

1. Ask for a new key at [api.waterdata.usgs.gov/signup](https://api.waterdata.usgs.gov/signup/); the old one should then be treated as public.
2. Replace `USGS_API_KEY` in the `data` environment.
3. Find and fix the cause before the next capture or check runs.

Rewriting git history does not remove a pushed key, because GitHub keeps old commits and caches. Replacing the key is what makes a leak harmless.

## The data

All data in this repository is public USGS data, which is in the public domain. No personal data is requested, stored or shown.
