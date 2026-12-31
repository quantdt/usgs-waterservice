# How to keep keys and data safe

This repository is public. So each person can read its code, history, workflow logs and workflow artifacts. The repository uses one secret, a USGS Water Data API key. This key must never be in these items.

## The API key

- **Its purpose:** the key gives a higher limit for the number of requests to the Water Data APIs each hour. The APIs also operate without a key, and WaterServices never needs a key.
- **Its location:** the environment secret `USGS_API_KEY`, in the `data` environment of this repository on GitHub. The key is not in other locations. On the computer of a developer, you can put the key in a `.env` file. Git does not keep this file. `.env.example` gives the name of the key without a value.
- **How the programs send it:** only in the `X-Api-Key` request header, and never as the `api_key` URL parameter. So the key cannot go into a saved URL, a log line or a manifest.
- **What the programs save:** only the response headers, and never the request headers. The manifest keeps a record of whether the program used a key (`api_key_used`). It does not keep the key.
- **An extra protection:** the capture tool has a function, `redact()`. Before the tool shows or saves a URL, this function replaces the value of an `api_key`, `apikey` or `key` URL parameter with `REDACTED`. This protects the key if a person puts it in a URL by mistake.
- **In a Docker image:** the file `.dockerignore` keeps `.env` out of the image. To give the key to a container, use `docker run -e USGS_API_KEY` without a value. The **Docker image** workflow makes sure that the image does not contain `.env`.

## Who can use the key

- Only workflows that run from the `master` branch can use the `data` environment.
- Only the Capture job and the Scheduled check job use `USGS_API_KEY`. The site, tests, SBOM and secret scan jobs get no keys.
- A workflow that a pull request starts never gets secrets.
- Each third-party action has a full commit ID. So if a person changes a version of an action, that version cannot run with the key.

## Checks on each change

| Check | When | What it finds |
| --- | --- | --- |
| gitleaks, full history | Each push and each pull request, and each Tuesday | Keys that a person committed in the history. `.gitleaks.toml` adds rules for federal data API keys, keys in URLs, and keys in `X-Api-Key` headers |
| Leak check on a capture or a check result | In the Capture job and the Scheduled check job, before the job commits a file | The exact value of `USGS_API_KEY`, as it is or URL-encoded, in a saved file |
| gitleaks, published site | Before the workflow publishes the documentation site | Text that is similar to a key in the published pages |
| Tests | On a computer and in CI | A saved URL that contains a key |

## If a person sees the key

1. Ask for a new key at [api.waterdata.usgs.gov/signup](https://api.waterdata.usgs.gov/signup/). Then think of the old key as public.
2. Replace `USGS_API_KEY` in the `data` environment.
3. Find the cause and correct it before the next capture or the next check.

If you write the git history again, GitHub still keeps the old commits and the cache. So a new history does not remove a key that a person pushed. A new key makes the old key safe.

## The data

All the data in this repository is public USGS data, and it is in the public domain. The project does not ask for, keep or show personal data.
