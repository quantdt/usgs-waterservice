# Comparison report

The program [`compare/compare.py`](../compare/compare.py) makes this page from capture `2026-12-28-actions`. [GitHub Actions](https://github.com/quantdt/usgs-waterservice/actions/runs/52221686880) made this capture at 2026-12-28T04:07:06Z. Do not change this page. To make it again, run `python -m compare.compare --markdown docs/comparison.md`.

**There is an explanation for each of the 24 differences between the legacy outputs and the migrated outputs.**

## Values

This table compares each value that WaterServices sent with the value in the Water Data API response. QDT saved the two responses on the same day.

| Data | WaterServices values | Matched in the new API | Identical | Different |
| --- | --- | --- | --- | --- |
| Daily mean discharge | 10,959 | 10,959 | 10,959 | 0 |
| 15-minute readings | 17,264 | 17,264 | 17,264 | 0 |

- Daily values that only WaterServices has: 0. Daily values that only the new API has: 0.
- The request for 15-minute readings was for April 1, 2024 00:00 to April 30 23:59 EDT (2024-04-01T04:00Z to 2024-05-01T03:59Z). WaterServices sent readings from 2024-03-31T23:00:00.000-04:00 to 2024-04-30T22:45:00.000-04:00. 24 of its readings are outside the requested window. 24 readings in the window are not in its response.

### Data-quality flags (daily values)

| Flag | WaterServices | Water Data API |
| --- | --- | --- |
| Approved | 10,959 (`A`) | 10,959 (`approval_status: Approved`) |
| Estimated | 147 (`e`) | 147 (`ESTIMATED`). Same days: yes |
| Other flags, not estimated | none | 2 |

The new API flags these days. WaterServices showed them only as approved:

- 01631000 on 2017-01-11: `ICE`
- 02037500 on 2018-01-25: `FORCEINTERPOLATION`

### Gaps in the 15-minute data

In the requested window, the new API does not have 16 of the expected 15-minute readings in the 6 series. WaterServices also does not have these readings. So these are gaps in the data, and not differences between the two systems.

## Script outputs

This table compares the saved output of each legacy script with the output of the migrated script. The migrated script used the saved Water Data API responses.

| Script | Legacy rows | Migrated rows | Differences | With an explanation | Without an explanation |
| --- | --- | --- | --- | --- | --- |
| `daily_flow.py` | 30 | 30 | 0 | 0 | 0 |
| `continuous.py` | 186 | 180 | 12 | 12 | 0 |
| `site_info.py` | 3 | 3 | 12 | 12 | 0 |

- The comparison does not compare the series identifiers. WaterServices gives a numeric `method_id`, and the new API gives a `time_series_id`.

## All differences

| Output | Where | Field | Legacy | Migrated | Explanation |
| --- | --- | --- | --- | --- | --- |
| continuous | 01631000, 00060, 2024-03-31 | (row) | `4 readings` | `no row` | `window_start_early` |
| continuous | 01631000, 00060, 2024-04-30 | readings | `92` | `96` | `window_end_early` |
| continuous | 01631000, 00065, 2024-03-31 | (row) | `4 readings` | `no row` | `window_start_early` |
| continuous | 01631000, 00065, 2024-04-30 | readings | `92` | `96` | `window_end_early` |
| continuous | 01668000, 00060, 2024-03-31 | (row) | `4 readings` | `no row` | `window_start_early` |
| continuous | 01668000, 00060, 2024-04-30 | readings | `92` | `96` | `window_end_early` |
| continuous | 01668000, 00065, 2024-03-31 | (row) | `4 readings` | `no row` | `window_start_early` |
| continuous | 01668000, 00065, 2024-04-30 | readings | `92` | `96` | `window_end_early` |
| continuous | 02037500, 00060, 2024-03-31 | (row) | `4 readings` | `no row` | `window_start_early` |
| continuous | 02037500, 00060, 2024-04-30 | readings | `92` | `96` | `window_end_early` |
| continuous | 02037500, 00065, 2024-03-31 | (row) | `4 readings` | `no row` | `window_start_early` |
| continuous | 02037500, 00065, 2024-04-30 | readings | `92` | `96` | `window_end_early` |
| site_info | 01631000 | dec_lat_va | `38.91400059` | `38.9140005900266` | `coordinate_precision` |
| site_info | 01631000 | dec_long_va | `-78.21083388` | `-78.2108338816366` | `coordinate_precision` |
| site_info | 01631000 | dec_coord_datum_cd | `NAD83` | (empty) | `datum_not_provided` |
| site_info | 01631000 | alt_va | ` 468.69` | `468.69` | `whitespace` |
| site_info | 01668000 | dec_lat_va | `38.30846178` | `38.308461783556` | `coordinate_precision` |
| site_info | 01668000 | dec_long_va | `-77.52915268` | `-77.5291526801222` | `coordinate_precision` |
| site_info | 01668000 | dec_coord_datum_cd | `NAD83` | (empty) | `datum_not_provided` |
| site_info | 01668000 | alt_va | ` 63.69` | `63.69` | `whitespace` |
| site_info | 02037500 | dec_lat_va | `37.5632022` | `37.5632022122318` | `coordinate_precision` |
| site_info | 02037500 | dec_long_va | `-77.5469314` | `-77.5469314070127` | `coordinate_precision` |
| site_info | 02037500 | dec_coord_datum_cd | `NAD83` | (empty) | `datum_not_provided` |
| site_info | 02037500 | alt_va | ` 98.04` | `98.04` | `whitespace` |

## Explanations

- `coordinate_precision`: The new API gives more decimal places. If you round the new value to the decimal places that WaterServices gave, the two values are equal.
- `datum_not_provided`: The new API does not give a datum for its coordinates. So the migrated output does not give a value for `dec_coord_datum_cd`. It does not guess a value.
- `whitespace`: WaterServices added spaces to the value. Without these spaces, the two values are equal.
- `window_end_early`: WaterServices stopped at 22:45 EDT on April 30. That is one hour before the end of the request, 23:59. So the legacy output does not have a maximum of 4 readings from that day. The migrated output has them.
- `window_start_early`: WaterServices sent readings from 23:00 EDT on March 31. That is one hour before the start of the request, April 1 at 00:00. So the legacy output has a row for March 31. The migrated output uses the requested window, so it correctly has no row for that day.

## How to make this page again

```
python -m compare.compare --markdown docs/comparison.md
```

The program does not need a network connection. The tests fail if a difference does not have an explanation. They also fail if this page is not current.
