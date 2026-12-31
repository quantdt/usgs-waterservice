"""Scheduled check: rerun the migrated scripts live and compare with the saved legacy outputs.

This keeps the proof working after WaterServices shuts down. Each run:

  1. runs the three migrated scripts against the live USGS Water Data APIs;
  2. compares each output with the legacy output saved in the reference
     capture, using the same rules as compare.py; every difference must be
     explained;
  3. compares each output with the migrated output computed from the
     reference capture's saved responses; they should be identical, because
     the data is approved and should not change.

The check passes only if both hold. With --record, it writes the result to
checks/latest.json, the live outputs to checks/latest/, and a line to
checks/history.csv. With --markdown, it regenerates the status page.

    python -m compare.check                          # live check, print the result
    python -m compare.check --record --markdown docs/check.md --run-url URL
    python -m compare.check --offline                # dry run on the saved responses
"""

import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from compare import compare
from migrated import continuous, daily_flow, site_info

CHECKS = Path("checks")
HISTORY = CHECKS / "history.csv"
HISTORY_FIELDS = ["checked_at", "status", "live_matches_saved", "differences", "explained", "unexplained", "run"]
SCRIPTS = [
    ("daily_flow", daily_flow, compare.compare_daily_output, "daily_flow_summary.csv"),
    ("continuous", continuous, compare.compare_continuous_output, "continuous_daily_summary.csv"),
    ("site_info", site_info, compare.compare_site_output, "site_info.csv"),
]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def live_outputs() -> dict[str, pd.DataFrame]:
    """Run each migrated script against the live Water Data APIs."""
    return {name: module.summarize(module.parse(module.fetch())) for name, module, _, _ in SCRIPTS}


def saved_outputs(capture: Path) -> dict[str, pd.DataFrame]:
    """Run each migrated script on a capture's saved Water Data API responses."""
    raw = capture / "raw"
    return {name: module.summarize(module.parse(module.load_saved(raw))) for name, module, _, _ in SCRIPTS}


def run_check(outputs: dict[str, pd.DataFrame], capture: Path = compare.REFERENCE_CAPTURE, run_url: str | None = None, checked_at: str | None = None) -> dict:
    saved = saved_outputs(capture)
    scripts = []
    for name, _, comparer, _ in SCRIPTS:
        vs_legacy = comparer(capture, migrated=outputs[name])
        unexplained = [d for d in vs_legacy["differences"] if not d["rule"]]
        scripts.append(
            {
                "script": name,
                "rows": len(outputs[name]),
                "matches_saved": compare.as_text(outputs[name]).equals(compare.as_text(saved[name])),
                "differences": len(vs_legacy["differences"]),
                "unexplained": unexplained,
            }
        )
    differences = sum(s["differences"] for s in scripts)
    unexplained = sum(len(s["unexplained"]) for s in scripts)
    live_matches_saved = all(s["matches_saved"] for s in scripts)
    return {
        "checked_at": checked_at or utc_now(),
        "status": "pass" if unexplained == 0 and live_matches_saved else "fail",
        "reference_capture": capture.name,
        "run": run_url,
        "live_matches_saved": live_matches_saved,
        "differences": differences,
        "explained": differences - unexplained,
        "unexplained": unexplained,
        "scripts": scripts,
    }


def record(result: dict, outputs: dict[str, pd.DataFrame], checks: Path = CHECKS) -> None:
    """Write the result, the live outputs and a history line."""
    latest = checks / "latest"
    latest.mkdir(parents=True, exist_ok=True)
    for name, _, _, csv_name in SCRIPTS:
        outputs[name].to_csv(latest / csv_name, index=False, lineterminator="\n")
    (checks / "latest.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")
    history = checks / "history.csv"
    new_file = not history.exists()
    with history.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=HISTORY_FIELDS, lineterminator="\n")
        if new_file:
            writer.writeheader()
        writer.writerow({field: result[field] for field in HISTORY_FIELDS})


def read_history(checks: Path = CHECKS) -> list[dict]:
    history = checks / "history.csv"
    if not history.exists():
        return []
    with history.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def render_markdown(checks: Path = CHECKS) -> str:
    history = read_history(checks)
    latest_path = checks / "latest.json"
    lines = [
        "# Scheduled check",
        "",
        "The program [`compare/check.py`](../compare/check.py) makes this page from the files in "
        "[`checks/`](../checks/). Do not change this page.",
        "",
        "Each Tuesday, GitHub Actions runs the three [migrated scripts](migrated-scripts.md) again with the live "
        "USGS Water Data APIs. Then it does two comparisons:",
        "",
        "- **It compares the outputs with the legacy outputs.** QDT saved the legacy outputs before WaterServices "
        "stopped. Each difference must have a written explanation. The check uses the same rules as the "
        "[comparison report](comparison.md).",
        "- **It compares the outputs with the saved data from the new system.** The live outputs must be equal to "
        "the outputs from the Water Data API responses that QDT saved on the capture day. The data is approved. "
        "So a change shows that USGS changed the data or the API.",
        "",
        "A check passes only if the two comparisons pass. The workflow commits each result to this repository. "
        "So the record of checks is public, and the git history shows each change to it.",
        "",
    ]
    if not latest_path.exists():
        lines += ["## Latest result", "", "No scheduled check has run yet.", ""]
        return "\n".join(lines)

    latest = json.loads(latest_path.read_text(encoding="utf-8"))
    verdict = "**Passed.**" if latest["status"] == "pass" else "**Failed.** Read the details below."
    run = f" (GitHub Actions run {compare.run_id(latest['run'])})" if latest.get("run") else ""
    lines += [
        "## Latest result",
        "",
        f"{verdict} Time of the check: {latest['checked_at']}{run}. Reference capture: `{latest['reference_capture']}`.",
        "",
        "| Script | Rows | Same as the saved output from the new system | Differences from the legacy output | Differences without an explanation |",
        "| --- | --- | --- | --- | --- |",
    ]
    for s in latest["scripts"]:
        lines.append(f"| `{s['script']}.py` | {s['rows']} | {'yes' if s['matches_saved'] else '**no**'} | {s['differences']} | {len(s['unexplained'])} |")
    unexplained = [d for s in latest["scripts"] for d in s["unexplained"]]
    if unexplained:
        lines += ["", "### Differences without an explanation", "", "| Output | Where | Field | Legacy | Live |", "| --- | --- | --- | --- | --- |"]
        lines += [f"| {d['output']} | {d['where']} | {d['field']} | `{d['legacy']}` | `{d['migrated']}` |" for d in unexplained]
    lines += [
        "",
        "The live outputs of the latest check are in [`checks/latest/`](../checks/latest/).",
        "",
        "## History",
        "",
        "| Time of the check | Result | Same as saved | Differences | With an explanation | Without an explanation | GitHub Actions run |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in reversed(history[-52:]):
        run = compare.run_id(row["run"]) if row["run"] else ""
        same = "yes" if row["live_matches_saved"] == "True" else "no"
        lines.append(
            f"| {row['checked_at']} | {row['status']} | {same} | {row['differences']} | {row['explained']} | {row['unexplained']} | {run} |"
        )
    lines += [""]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--offline", action="store_true", help="use the reference capture's saved responses instead of the live APIs")
    parser.add_argument("--record", action="store_true", help="write the result to checks/")
    parser.add_argument("--markdown", type=Path, help="regenerate the status page")
    parser.add_argument("--run-url", help="address of the GitHub Actions run, recorded with the result")
    parser.add_argument("--system-certs", action="store_true", help="trust the operating system's certificates (needs truststore)")
    args = parser.parse_args()
    if args.system_certs:
        import truststore

        truststore.inject_into_ssl()

    outputs = saved_outputs(compare.REFERENCE_CAPTURE) if args.offline else live_outputs()
    result = run_check(outputs, run_url=args.run_url)
    if args.record:
        record(result, outputs)
    if args.markdown:
        args.markdown.write_text(render_markdown(), encoding="utf-8", newline="\n")
    print(
        f"{result['status'].upper()}: {result['differences']} differences from the legacy outputs, "
        f"{result['unexplained']} unexplained; live outputs same as saved: {result['live_matches_saved']}"
    )
    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
