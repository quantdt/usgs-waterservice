"""The migration is accepted only if every difference is explained."""

from pathlib import Path

import pytest

from compare import compare

CAPTURES = sorted(p for p in Path("captures").glob("*") if (p / "manifest.json").exists())


@pytest.fixture(scope="module", params=CAPTURES, ids=lambda p: p.name)
def report(request):
    return compare.build_report(request.param)


def test_every_difference_is_explained(report):
    unexplained = [d for o in report["outputs"] for d in o["differences"] if not d["rule"]]
    assert not unexplained, unexplained


def test_every_legacy_value_has_an_identical_new_value(report):
    daily, continuous = report["daily_values"], report["continuous_values"]
    assert daily["matched"] == daily["identical"] == daily["legacy_values"]
    assert continuous["matched"] == continuous["identical"] == continuous["legacy_readings"]


def test_daily_flow_output_is_unchanged(report):
    daily = next(o for o in report["outputs"] if o["script"] == "daily_flow")
    assert daily["differences"] == []


def test_every_explanation_used_is_written_down(report):
    used = {d["rule"] for o in report["outputs"] for d in o["differences"] if d["rule"]}
    assert used <= set(compare.RULES)


def test_published_report_is_up_to_date():
    expected = compare.render_markdown(compare.build_report(compare.REFERENCE_CAPTURE))
    assert Path("docs/comparison.md").read_text(encoding="utf-8") == expected, (
        "docs/comparison.md is out of date: run python -m compare.compare --markdown docs/comparison.md"
    )
