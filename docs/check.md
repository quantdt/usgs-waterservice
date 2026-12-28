# Scheduled check

The program [`compare/check.py`](../compare/check.py) makes this page from the files in [`checks/`](../checks/). Do not change this page.

Each Monday, GitHub Actions runs the three [migrated scripts](migrated-scripts.md) again with the live USGS Water Data APIs. Then it does two comparisons:

- **It compares the outputs with the legacy outputs.** QDT saved the legacy outputs before WaterServices stopped. Each difference must have a written explanation. The check uses the same rules as the [comparison report](comparison.md).
- **It compares the outputs with the saved data from the new system.** The live outputs must be equal to the outputs from the Water Data API responses that QDT saved on the capture day. The data is approved. So a change shows that USGS changed the data or the API.

A check passes only if the two comparisons pass. The workflow commits each result to this repository. So the record of checks is public, and the git history shows each change to it.

## Latest result

**Passed.** Time of the check: 2026-12-28T17:44:52Z ([run log](https://github.com/quantdt/usgs-waterservice/actions/runs/52350456568)). Reference capture: `2026-12-28-actions`.

| Script | Rows | Same as the saved output from the new system | Differences from the legacy output | Differences without an explanation |
| --- | --- | --- | --- | --- |
| `daily_flow.py` | 30 | yes | 0 | 0 |
| `continuous.py` | 180 | yes | 12 | 0 |
| `site_info.py` | 3 | yes | 12 | 0 |

The live outputs of the latest check are in [`checks/latest/`](../checks/latest/).

## History

| Time of the check | Result | Same as saved | Differences | With an explanation | Without an explanation | Run |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-28T17:44:52Z | pass | yes | 24 | 24 | 0 | [log](https://github.com/quantdt/usgs-waterservice/actions/runs/52350456568) |
| 2026-12-28T04:35:14Z | pass | yes | 24 | 24 | 0 | [log](https://github.com/quantdt/usgs-waterservice/actions/runs/52225170737) |
