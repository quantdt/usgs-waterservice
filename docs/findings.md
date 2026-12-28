# Findings

These findings come from captures `2026-12-28-local` and `2026-12-28-actions`, made on December 28, 2026. Every number here is produced by code in the [Comparison report](comparison.md), which anyone can rerun from the saved files. This page explains what the numbers mean.

## Summary

| Data | Old values | Matched in the new API | Identical | Differences |
| --- | --- | --- | --- | --- |
| Daily mean discharge, 3 gages, water years 2015–2024 | 10,959 | 10,959 | 10,959 | None |
| 15-minute discharge and gage height, 3 gages, April 2024 | 17,264 | 17,264 | 17,264 | None in the values; the old service returned a window one hour early (below) |

**Every value WaterServices returned has an identical value in the new API**, for the same gage, parameter and day or moment. The differences are in how data is requested and described, not in the data.

At the level of the scripts' outputs, the migrated scripts differ from the legacy scripts in **24 places, and every one is explained**: 12 come from the one-hour window shift below, and 12 from how gage descriptions are written (extra decimal places, a datum the new API does not give, and a leading space). The daily flow summary is identical.

## 1. The old continuous service returned readings one hour early

The legacy script asks WaterServices for April 1, 2024 00:00 to April 30 23:59 Eastern Daylight Time. WaterServices returned readings from **March 31 23:00 to April 30 22:45 EDT**: one hour earlier at both ends. Every reading in all 6 series carries the correct `-04:00` offset, so each reading's own time is right; it is the window that moved.

Each series holds 2,876 to 2,878 readings rather than the 2,880 of thirty full days, because of a few short gaps that both systems share: 2 missing readings at 01631000 on April 10, 2 at 01668000 on April 9, and 4 at 02037500 on April 24.

Effect, for each of the 6 series (3 gages × 2 parameters):

- 4 readings from 23:00–23:45 on March 31 are included, though they were not asked for.
- 4 readings from 23:00–23:45 on April 30 are missing.
- The legacy daily summary has a March 31 row with 4 readings, and an April 30 row with 92 readings instead of 96.

The new API, asked for the same window in UTC (`2024-04-01T04:00Z` to `2024-05-01T03:59Z`), returned exactly that window. In total, 24 old readings fall outside the intended window, and 24 readings inside it are missing from the old response. Every one of the 17,264 old readings has an identical counterpart in the new API.

**Why it matters:** a correctly migrated script will report different peaks for March 31 and April 30 than the legacy script did. Without the saved legacy outputs, that would look like a migration bug. It is a difference in the old system's behavior, and the comparison explains it.

## 2. Both systems' answers are repeatable

Two captures 20 minutes apart, one on QDT's computer and one on GitHub's servers, returned identical data, qualifiers and times from both systems. Only time stamps and server names differed. This supports using the saved responses as a stable reference. Details are in [The saved evidence](evidence.md).

## 3. Flags are richer in the new API

Of the 10,959 daily values:

| Flag | WaterServices | Water Data API |
| --- | --- | --- |
| Approved | All 10,959 (`A`) | All 10,959 (`approval_status: Approved`) |
| Estimated | 147 (`e`) | The same 147 days, each with `ESTIMATED` in its `qualifier` list, often with a reason: `ICE` (28), `EQUIP` (4), `MAINT` (1) |
| Other flags, not estimated | None | 2: 01631000 on January 11, 2017 (`ICE`), and 02037500 on January 25, 2018 (`FORCEINTERPOLATION`) |

So the new API flags 2 days that WaterServices showed as plainly approved. A migrated script that treats any flag as "estimated" would count 149 estimated days instead of 147.

## 4. Records can arrive in any order

The Water Data API returned the 3,653 daily records for a gage in no date order. The continuous readings happened to arrive in time order. Migrated code must sort.

## 5. Gage descriptions changed shape

The new monitoring-location record renames every field, gives coordinates longitude first, returns numbers instead of text, and gives a 12-digit watershed code where WaterServices gave 8 digits. Details are in the [Migration guide](migration-guide.md).

## How these were checked

Old and new values were matched on gage and date (daily) or on gage, parameter and the exact moment in UTC (continuous), and compared as numbers. Script outputs were matched row by row and field by field. The code is in [`compare/compare.py`](../compare/compare.py); the tests fail if any difference lacks an explanation, or if the published report is out of date.
