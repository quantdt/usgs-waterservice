"""Compare legacy and migrated results, value by value, and explain every difference.

Works entirely from a saved capture, so it can be rerun after WaterServices
shuts down. Two levels are compared:

  * values: every value WaterServices returned, matched with its counterpart
    in the Water Data API responses saved the same day;
  * outputs: each legacy script's saved output, matched with the migrated
    script's output computed from the saved Water Data API responses.

Every difference must match one of the written explanations in RULES. Any
difference that does not is reported as unexplained, and the tests fail.

    python -m compare.compare                       # print a summary
    python -m compare.compare --markdown docs/comparison.md --json comparison.json
"""

import argparse
import json
from datetime import timedelta
from pathlib import Path

import pandas as pd

from legacy import continuous as legacy_continuous
from legacy import daily_flow as legacy_daily
from migrated import continuous as migrated_continuous
from migrated import daily_flow as migrated_daily
from migrated import site_info as migrated_site

REFERENCE_CAPTURE = Path("captures/2026-12-28-actions")

RULES = {
    "window_start_early": (
        "WaterServices sent readings from 23:00 EDT on March 31. That is one hour before the start "
        "of the request, April 1 at 00:00. So the legacy output has a row for March 31. The migrated "
        "output uses the requested window, so it correctly has no row for that day."
    ),
    "window_end_early": (
        "WaterServices stopped at 22:45 EDT on April 30. That is one hour before the end of the request, "
        "23:59. So the legacy output does not have a maximum of 4 readings from that day. The migrated "
        "output has them."
    ),
    "coordinate_precision": (
        "The new API gives more decimal places. If you round the new value to the decimal places that "
        "WaterServices gave, the two values are equal."
    ),
    "datum_not_provided": (
        "The new API does not give a datum for its coordinates. So the migrated output does not give a "
        "value for `dec_coord_datum_cd`. It does not guess a value."
    ),
    "whitespace": "WaterServices added spaces to the value. Without these spaces, the two values are equal.",
}


def read_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def legacy_output(capture: Path, name: str) -> pd.DataFrame:
    return read_csv(capture / "outputs" / "legacy" / name)


def as_text(frame: pd.DataFrame) -> pd.DataFrame:
    """Render a frame the way it is written to CSV, so values compare as the files would."""
    from io import StringIO

    return pd.read_csv(StringIO(frame.to_csv(index=False, lineterminator="\n")), dtype=str, keep_default_na=False)


def difference(output, where, field, legacy, migrated, rule):
    return {"output": output, "where": where, "field": field, "legacy": legacy, "migrated": migrated, "rule": rule}


# --- Value level -------------------------------------------------------------


def compare_daily_values(capture: Path) -> dict:
    raw = capture / "raw"
    old = legacy_daily.parse((raw / "legacy_dv.json").read_bytes())
    new = migrated_daily.parse(migrated_daily.load_saved(raw))
    merged = old.merge(new, on=["site_no", "date"], how="outer", indicator=True)
    both = merged[merged["_merge"] == "both"]
    old_estimated = old["qualifiers"].str.split(",").apply(lambda q: "e" in q)
    new_flags = new.set_index(["site_no", "date"])["qualifier"]
    flagged = both.assign(old_e=both["qualifiers"].str.split(",").apply(lambda q: "e" in q),
                          new_est=both["qualifier"].str.split(",").apply(lambda q: "ESTIMATED" in q))
    extra = flagged[(flagged["qualifier"] != "") & ~flagged["new_est"]]
    return {
        "legacy_values": len(old),
        "new_values": len(new),
        "matched": len(both),
        "identical": int((both["discharge_cfs_x"] == both["discharge_cfs_y"]).sum()),
        "different": int((both["discharge_cfs_x"] != both["discharge_cfs_y"]).sum()),
        "legacy_only": int((merged["_merge"] == "left_only").sum()),
        "new_only": int((merged["_merge"] == "right_only").sum()),
        "legacy_approved": int(old["qualifiers"].str.split(",").apply(lambda q: "A" in q).sum()),
        "new_approved": int(new["approved"].sum()),
        "legacy_estimated": int(old_estimated.sum()),
        "new_estimated": int(new_flags.str.split(",").apply(lambda q: "ESTIMATED" in q).sum()),
        "estimated_same_days": bool((flagged["old_e"] == flagged["new_est"]).all()),
        "new_flags_not_estimated": [
            {"site_no": r.site_no, "date": r.date.strftime("%Y-%m-%d"), "legacy": r.qualifiers, "new": r.qualifier}
            for r in extra.itertuples()
        ],
    }


def compare_continuous_values(capture: Path) -> dict:
    raw = capture / "raw"
    old = legacy_continuous.parse((raw / "legacy_iv.json").read_bytes())
    old["time_utc"] = pd.to_datetime(old["datetime"], utc=True)
    new = migrated_continuous.parse(migrated_continuous.load_saved(raw))
    start, end = migrated_continuous.utc_window()
    keys = ["site_no", "parameter_cd", "time_utc"]
    merged = old.merge(new, on=keys, how="left", suffixes=("_old", "_new"))
    in_window_new = new[(new["time_utc"] >= start) & (new["time_utc"] <= end)]
    missing = in_window_new.merge(old[keys], on=keys, how="left", indicator=True)
    missing = missing[missing["_merge"] == "left_only"]
    outside = old[(old["time_utc"] < start) | (old["time_utc"] > end)]

    shared_gaps = []
    grid = pd.date_range(start.ceil("15min"), end.floor("15min"), freq="15min")
    for (site, parameter), series in in_window_new.groupby(["site_no", "parameter_cd"]):
        for moment in grid.difference(pd.DatetimeIndex(series["time_utc"])):
            in_old = bool(((old["site_no"] == site) & (old["parameter_cd"] == parameter) & (old["time_utc"] == moment)).any())
            shared_gaps.append({"site_no": site, "parameter_cd": parameter, "time_utc": moment.strftime("%Y-%m-%dT%H:%MZ"), "in_legacy": in_old})

    return {
        "legacy_readings": len(old),
        "matched": int(merged["value_new"].notna().sum()),
        "identical": int((merged["value_old"] == merged["value_new"]).sum()),
        "different": int(((merged["value_old"] != merged["value_new"]) & merged["value_new"].notna()).sum()),
        "legacy_first": old["datetime"].min(),
        "legacy_last": old["datetime"].max(),
        "requested_window_utc": f"{start:%Y-%m-%dT%H:%MZ} to {end:%Y-%m-%dT%H:%MZ}",
        "legacy_outside_window": len(outside),
        "window_missing_from_legacy": len(missing),
        "new_in_window": len(in_window_new),
        "series": int(old.groupby(["site_no", "parameter_cd"]).ngroups),
        "shared_gaps": shared_gaps,
    }


# --- Output level ------------------------------------------------------------


def compare_daily_output(capture: Path, migrated: pd.DataFrame | None = None) -> dict:
    """Compare the saved legacy output with a migrated output (by default, one computed from the saved responses)."""
    old = legacy_output(capture, "daily_flow_summary.csv")
    if migrated is None:
        migrated = migrated_daily.summarize(migrated_daily.parse(migrated_daily.load_saved(capture / "raw")))
    new = as_text(migrated)
    diffs = []
    merged = old.merge(new, on=["site_no", "water_year"], how="outer", suffixes=("_old", "_new"), indicator="side")
    for row in merged.itertuples():
        where = f"{row.site_no}, water year {row.water_year}"
        if row.side != "both":
            diffs.append(difference("daily_flow", where, "(row)", "present" if row.side == "left_only" else "", "present" if row.side == "right_only" else "", None))
            continue
        for field in [c for c in old.columns if c not in ("site_no", "water_year")]:
            a, b = getattr(row, f"{field}_old"), getattr(row, f"{field}_new")
            if a != b:
                diffs.append(difference("daily_flow", where, field, a, b, None))
    return {"script": "daily_flow", "rows_legacy": len(old), "rows_migrated": len(new), "differences": diffs}


def compare_continuous_output(capture: Path, migrated: pd.DataFrame | None = None) -> dict:
    """Compare the saved legacy output with a migrated output (by default, one computed from the saved responses)."""
    old = legacy_output(capture, "continuous_daily_summary.csv")
    if migrated is None:
        migrated = migrated_continuous.summarize(migrated_continuous.parse(migrated_continuous.load_saved(capture / "raw")))
    new = as_text(migrated)
    day_before = (migrated_continuous.START_LOCAL - timedelta(days=1)).strftime("%Y-%m-%d")
    last_day = migrated_continuous.END_LOCAL.strftime("%Y-%m-%d")
    keys = ["site_no", "parameter_cd", "date"]
    merged = old.merge(new, on=keys, how="outer", suffixes=("_old", "_new"), indicator="side")
    diffs = []
    for row in merged.itertuples():
        where = f"{row.site_no}, {row.parameter_cd}, {row.date}"
        if row.side == "left_only":
            rule = "window_start_early" if row.date == day_before and int(row.readings_old) <= 4 else None
            diffs.append(difference("continuous", where, "(row)", f"{row.readings_old} readings", "no row", rule))
            continue
        if row.side == "right_only":
            diffs.append(difference("continuous", where, "(row)", "no row", f"{row.readings_new} readings", None))
            continue
        short = int(row.readings_new) - int(row.readings_old)
        for field in ("readings", "max_value", "min_value"):
            a, b = getattr(row, f"{field}_old"), getattr(row, f"{field}_new")
            if a != b:
                rule = "window_end_early" if row.date == last_day and 0 < short <= 4 else None
                diffs.append(difference("continuous", where, field, a, b, rule))
    return {
        "script": "continuous",
        "rows_legacy": len(old),
        "rows_migrated": len(new),
        "differences": diffs,
        "note": "The comparison does not compare the series identifiers. WaterServices gives a numeric `method_id`, and the new API gives a `time_series_id`.",
    }


def decimals(text: str) -> int:
    return len(text.split(".")[1]) if "." in text else 0


def compare_site_output(capture: Path, migrated: pd.DataFrame | None = None) -> dict:
    """Compare the saved legacy output with a migrated output (by default, one computed from the saved responses)."""
    old = legacy_output(capture, "site_info.csv")
    if migrated is None:
        migrated = migrated_site.summarize(migrated_site.parse(migrated_site.load_saved(capture / "raw")))
    new = as_text(migrated)
    merged = old.merge(new, on="site_no", how="outer", suffixes=("_old", "_new"), indicator="side")
    diffs = []
    for row in merged.itertuples():
        if row.side != "both":
            diffs.append(difference("site_info", row.site_no, "(row)", str(row.side == "left_only"), str(row.side == "right_only"), None))
            continue
        for field in [c for c in old.columns if c != "site_no"]:
            a, b = getattr(row, f"{field}_old"), getattr(row, f"{field}_new")
            if a == b:
                continue
            rule = None
            if field in ("dec_lat_va", "dec_long_va") and b and round(float(b), decimals(a)) == float(a):
                rule = "coordinate_precision"
            elif field == "dec_coord_datum_cd" and a and not b:
                rule = "datum_not_provided"
            elif a.strip() == b.strip():
                rule = "whitespace"
            diffs.append(difference("site_info", row.site_no, field, a, b, rule))
    return {"script": "site_info", "rows_legacy": len(old), "rows_migrated": len(new), "differences": diffs}


# --- Report ------------------------------------------------------------------


def build_report(capture: Path = REFERENCE_CAPTURE) -> dict:
    manifest = json.loads((capture / "manifest.json").read_text(encoding="utf-8"))
    outputs = [compare_daily_output(capture), compare_continuous_output(capture), compare_site_output(capture)]
    all_diffs = [d for o in outputs for d in o["differences"]]
    return {
        "capture": capture.name,
        "captured_at": manifest["started_at"],
        "github_run": manifest["environment"].get("github_run"),
        "daily_values": compare_daily_values(capture),
        "continuous_values": compare_continuous_values(capture),
        "outputs": outputs,
        "differences": len(all_diffs),
        "explained": sum(1 for d in all_diffs if d["rule"]),
        "unexplained": sum(1 for d in all_diffs if not d["rule"]),
    }


def run_id(url: str) -> str:
    """Give the number of a GitHub Actions run from its address. The pages show the number as plain text."""
    return url.rstrip("/").rsplit("/", 1)[-1]


def fmt(n: int) -> str:
    return f"{n:,}"


def render_markdown(report: dict) -> str:
    dv, cv = report["daily_values"], report["continuous_values"]
    verdict = (
        f"**There is an explanation for each of the {fmt(report['differences'])} differences between the legacy outputs and the migrated outputs.**"
        if report["unexplained"] == 0
        else f"**{fmt(report['unexplained'])} of the {fmt(report['differences'])} differences do not have an explanation.**"
    )
    made = f"GitHub Actions run {run_id(report['github_run'])} made this capture at {report['captured_at']}. " if report["github_run"] else ""
    lines = [
        "# Comparison report",
        "",
        f"The program [`compare/compare.py`](../compare/compare.py) makes this page from capture `{report['capture']}`. "
        f"{made}Do not change this page. To make it again, run `python -m compare.compare --markdown docs/comparison.md`.",
        "",
        verdict,
        "",
        "## Values",
        "",
        "This table compares each value that WaterServices sent with the value in the Water Data API response. "
        "QDT saved the two responses on the same day.",
        "",
        "| Data | WaterServices values | Matched in the new API | Identical | Different |",
        "| --- | --- | --- | --- | --- |",
        f"| Daily mean discharge | {fmt(dv['legacy_values'])} | {fmt(dv['matched'])} | {fmt(dv['identical'])} | {fmt(dv['different'])} |",
        f"| 15-minute readings | {fmt(cv['legacy_readings'])} | {fmt(cv['matched'])} | {fmt(cv['identical'])} | {fmt(cv['different'])} |",
        "",
        f"- Daily values that only WaterServices has: {fmt(dv['legacy_only'])}. Daily values that only the new API has: {fmt(dv['new_only'])}.",
        f"- The request for 15-minute readings was for April 1, 2024 00:00 to April 30 23:59 EDT ({cv['requested_window_utc']}). "
        f"WaterServices sent readings from {cv['legacy_first']} to {cv['legacy_last']}. "
        f"{fmt(cv['legacy_outside_window'])} of its readings are outside the requested window. "
        f"{fmt(cv['window_missing_from_legacy'])} readings in the window are not in its response.",
        "",
        "### Data-quality flags (daily values)",
        "",
        "| Flag | WaterServices | Water Data API |",
        "| --- | --- | --- |",
        f"| Approved | {fmt(dv['legacy_approved'])} (`A`) | {fmt(dv['new_approved'])} (`approval_status: Approved`) |",
        f"| Estimated | {fmt(dv['legacy_estimated'])} (`e`) | {fmt(dv['new_estimated'])} (`ESTIMATED`). Same days: {'yes' if dv['estimated_same_days'] else 'no'} |",
        f"| Other flags, not estimated | none | {len(dv['new_flags_not_estimated'])} |",
        "",
    ]
    if dv["new_flags_not_estimated"]:
        lines += ["The new API flags these days. WaterServices showed them only as approved:", ""]
        lines += [f"- {f['site_no']} on {f['date']}: `{f['new']}`" for f in dv["new_flags_not_estimated"]]
        lines += [""]
    gaps = cv["shared_gaps"]
    shared = sum(not g["in_legacy"] for g in gaps)
    lines += [
        "### Gaps in the 15-minute data",
        "",
        f"In the requested window, the new API does not have {len(gaps)} of the expected 15-minute readings "
        f"in the {cv['series']} series. "
        + ("WaterServices also does not have these readings." if shared == len(gaps) else f"WaterServices also does not have {shared} of these readings.")
        + " So these are gaps in the data, and not differences between the two systems.",
        "",
        "## Script outputs",
        "",
        "This table compares the saved output of each legacy script with the output of the migrated script. "
        "The migrated script used the saved Water Data API responses.",
        "",
        "| Script | Legacy rows | Migrated rows | Differences | With an explanation | Without an explanation |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for o in report["outputs"]:
        n = len(o["differences"]); e = sum(1 for d in o["differences"] if d["rule"])
        lines.append(f"| `{o['script']}.py` | {o['rows_legacy']} | {o['rows_migrated']} | {n} | {e} | {n - e} |")
    lines += [""]
    lines += [f"- {o['note']}" for o in report["outputs"] if o.get("note")]
    lines += ["", "## All differences", ""]
    if report["differences"]:
        lines += ["| Output | Where | Field | Legacy | Migrated | Explanation |", "| --- | --- | --- | --- | --- | --- |"]
        for o in report["outputs"]:
            for d in o["differences"]:
                legacy = f"`{d['legacy']}`" if d["legacy"] else "(empty)"
                migrated = f"`{d['migrated']}`" if d["migrated"] else "(empty)"
                rule = f"`{d['rule']}`" if d["rule"] else "**none**"
                lines.append(f"| {d['output']} | {d['where']} | {d['field']} | {legacy} | {migrated} | {rule} |")
    else:
        lines += ["There are no differences."]
    used = sorted({d["rule"] for o in report["outputs"] for d in o["differences"] if d["rule"]})
    lines += ["", "## Explanations", ""]
    lines += [f"- `{rule}`: {RULES[rule]}" for rule in used]
    lines += [
        "",
        "## How to make this page again",
        "",
        "```",
        "python -m compare.compare --markdown docs/comparison.md",
        "```",
        "",
        "The program does not need a network connection. The tests fail if a difference does not have an explanation. "
        "They also fail if this page is not current.",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--capture", type=Path, default=REFERENCE_CAPTURE)
    parser.add_argument("--markdown", type=Path, help="write the report as Markdown")
    parser.add_argument("--json", type=Path, help="write the report as JSON")
    args = parser.parse_args()
    report = build_report(args.capture)
    if args.markdown:
        args.markdown.write_text(render_markdown(report), encoding="utf-8", newline="\n")
    if args.json:
        args.json.write_text(json.dumps(report, indent=2, default=str) + "\n", encoding="utf-8", newline="\n")
    print(f"{report['capture']}: {report['differences']} differences, {report['explained']} explained, {report['unexplained']} unexplained")
    return 1 if report["unexplained"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
