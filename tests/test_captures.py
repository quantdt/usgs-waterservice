"""Checks on every saved capture in captures/.

These tests need no network: they prove the saved files are intact and that
the legacy scripts' outputs can be rebuilt from the saved responses, so the
proof keeps working after WaterServices shuts down.
"""

import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest

from legacy import continuous, daily_flow, site_info

CAPTURES = sorted(p for p in Path("captures").glob("*") if (p / "manifest.json").exists())
SCRIPTS = {
    "legacy/daily_flow.py": daily_flow,
    "legacy/continuous.py": continuous,
    "legacy/site_info.py": site_info,
}


def load(capture: Path) -> dict:
    return json.loads((capture / "manifest.json").read_text(encoding="utf-8"))


def test_there_is_a_capture():
    assert CAPTURES, "no capture with a manifest.json under captures/"


@pytest.mark.parametrize("capture", CAPTURES, ids=lambda p: p.name)
def test_every_file_matches_its_checksum(capture):
    manifest = load(capture)
    for entry in [*manifest["files"], *manifest["outputs"]]:
        data = (capture / entry["file"]).read_bytes()
        assert hashlib.sha256(data).hexdigest() == entry["sha256"], entry["file"]


@pytest.mark.parametrize("capture", CAPTURES, ids=lambda p: p.name)
def test_sha256sums_lists_every_file(capture):
    manifest = load(capture)
    listed = dict(reversed(line.split("  ", 1)) for line in (capture / "SHA256SUMS").read_text().splitlines())
    expected = {e["file"]: e["sha256"] for e in [*manifest["files"], *manifest["outputs"]]}
    assert listed == expected


@pytest.mark.parametrize("capture", CAPTURES, ids=lambda p: p.name)
def test_no_api_key_in_saved_urls(capture):
    for entry in load(capture)["files"]:
        assert "api_key=" not in entry["url"].lower() or "api_key=REDACTED" in entry["url"]


@pytest.mark.parametrize("capture", CAPTURES, ids=lambda p: p.name)
def test_legacy_outputs_rebuild_from_saved_responses(capture):
    for output in load(capture)["outputs"]:
        module = SCRIPTS[output["script"]]
        rebuilt = module.summarize(module.parse((capture / output["from"]).read_bytes()))
        saved = pd.read_csv(capture / output["file"], dtype=str, keep_default_na=False)
        rebuilt_text = rebuilt.to_csv(index=False, lineterminator="\n")
        assert rebuilt_text == (capture / output["file"]).read_text(encoding="utf-8"), output["file"]
        assert len(saved) == output["rows"]


@pytest.mark.parametrize("capture", CAPTURES, ids=lambda p: p.name)
def test_legacy_daily_values_are_complete_and_approved(capture):
    manifest = load(capture)
    raw = next(e for e in manifest["files"] if e["file"].startswith("raw/legacy_dv"))
    days = daily_flow.parse((capture / raw["file"]).read_bytes())
    assert sorted(days["site_no"].unique()) == sorted(manifest["sites"])
    assert (days.groupby("site_no").size() == 3653).all()  # water years 2015-2024
    assert days["qualifiers"].str.split(",").apply(lambda q: "A" in q).all(), "provisional data found"
