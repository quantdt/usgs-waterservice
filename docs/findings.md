# Results

These results come from captures `2026-12-28-local` and `2026-12-28-actions`. QDT made the captures on December 28, 2026. The code in the [Comparison report](comparison.md) gives each number on this page, and each person can run it again from the saved files. This page explains what the numbers mean.

## Summary

| Data | Old values | Matched in the new API | Identical | Differences |
| --- | --- | --- | --- | --- |
| Daily mean discharge, 3 gages, water years 2015–2024 | 10,959 | 10,959 | 10,959 | None |
| 15-minute discharge and gage height, 3 gages, April 2024 | 17,264 | 17,264 | 17,264 | None in the values. The old service sent a window one hour early (refer to section 1) |

**Each value that WaterServices sent has an identical value in the new API**, for the same gage, parameter and day or time. The differences are in how you ask for the data and how the systems describe it. The data does not change.

The outputs of the migrated scripts are different from the outputs of the legacy scripts in **24 places, and each difference has an explanation**:

- 12 differences come from the one-hour change of the window (refer to section 1).
- 12 differences come from how the systems write the gage descriptions. These are extra decimal places, a datum that the new API does not give, and a space before a number.

The daily flow summary is identical.

## 1. The old service sent 15-minute readings one hour early

The legacy script asks WaterServices for April 1, 2024 00:00 to April 30 23:59 Eastern Daylight Time. WaterServices sent readings from **March 31 23:00 to April 30 22:45 EDT**. That is one hour earlier at the two ends. Each reading in the 6 series has the correct `-04:00` offset. So the time of each reading is correct, but the window moved.

Each series has 2,876 to 2,878 readings, and not the 2,880 readings of thirty full days. The two systems have the same small gaps in the data:

- 2 readings are not there at 01631000 on April 10.
- 2 readings are not there at 01668000 on April 9.
- 4 readings are not there at 02037500 on April 24.

For each of the 6 series (3 gages × 2 parameters), the effect is:

- The response includes 4 readings from 23:00–23:45 on March 31, but the request did not ask for them.
- The response does not include the 4 readings from 23:00–23:45 on April 30.
- The legacy daily summary has a March 31 row with 4 readings. It has an April 30 row with 92 readings, not 96.

The request to the new API used the same window in UTC (`2024-04-01T04:00Z` to `2024-05-01T03:59Z`). The new API sent exactly that window. In total, 24 old readings are outside the intended window. 24 readings in the window are not in the old response. Each of the 17,264 old readings has an identical equivalent in the new API.

**Why it is important:** a correctly migrated script gives different peaks for March 31 and April 30 than the legacy script. Without the saved legacy outputs, this difference can look like a problem in the migration. But the old system caused the difference, and the comparison explains it.

## 2. The answers of the two systems are repeatable

QDT made two captures 20 minutes apart. It made one on QDT's computer and one on the GitHub servers. The two systems sent identical data, qualifiers and times to the two captures. Only the time stamps and the names of the servers were different. So the saved responses are a stable reference. The details are in [The saved evidence](evidence.md).

## 3. The new API gives more flags

For the 10,959 daily values:

| Flag | WaterServices | Water Data API |
| --- | --- | --- |
| Approved | All 10,959 (`A`) | All 10,959 (`approval_status: Approved`) |
| Estimated | 147 (`e`) | The same 147 days. Each has `ESTIMATED` in its `qualifier` list, and many also give a reason: `ICE` (28), `EQUIP` (4), `MAINT` (1) |
| Other flags, not estimated | None | 2: 01631000 on January 11, 2017 (`ICE`), and 02037500 on January 25, 2018 (`FORCEINTERPOLATION`) |

So the new API flags 2 days that WaterServices showed only as approved. If a migrated script counts each flag as "estimated", it counts 149 estimated days and not 147.

## 4. The records can come in any sequence

The Water Data API sent the 3,653 daily records for a gage in a random sequence. The 15-minute readings came in the sequence of their times, but you cannot be sure of this. Migrated code must put the records in sequence.

## 5. The gage descriptions have a different structure

The new monitoring-location record has a new name for each field. It gives the longitude of the coordinates first, and it gives numbers and not text. It gives a watershed code with 12 digits, but WaterServices gave 8 digits. The details are in the [Migration guide](migration-guide.md).

## How the comparison works

The comparison puts each old value with its new value. For daily values, it uses the gage and the date. For 15-minute readings, it uses the gage, the parameter and the exact time in UTC. Then it compares the values as numbers. It compares the script outputs row by row and field by field.

The code is in [`compare/compare.py`](../compare/compare.py). The tests fail if a difference does not have an explanation, or if the published report is not current.
