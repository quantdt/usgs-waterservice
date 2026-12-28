"""The scheduled check passes on the saved data, fails on a changed value, and its page stays current."""

from pathlib import Path

import pytest

from compare import check


@pytest.fixture(scope="module")
def saved():
    return check.saved_outputs(check.compare.REFERENCE_CAPTURE)


def test_passes_on_the_saved_responses(saved):
    result = check.run_check(saved, checked_at="2026-12-28T00:00:00Z")
    assert result["status"] == "pass"
    assert result["live_matches_saved"]
    assert result["unexplained"] == 0
    assert result["differences"] == result["explained"] == 24


def test_fails_when_a_live_value_changes(saved):
    changed = {name: frame.copy() for name, frame in saved.items()}
    changed["daily_flow"].loc[0, "max_cfs"] = changed["daily_flow"].loc[0, "max_cfs"] + 1
    result = check.run_check(changed, checked_at="2026-12-28T00:00:00Z")
    assert result["status"] == "fail"
    assert not result["live_matches_saved"]
    daily = next(s for s in result["scripts"] if s["script"] == "daily_flow")
    assert [d["field"] for d in daily["unexplained"]] == ["max_cfs"]


def test_record_and_page(saved, tmp_path):
    result = check.run_check(saved, run_url="https://example.invalid/run/1", checked_at="2026-12-28T00:00:00Z")
    check.record(result, saved, checks=tmp_path)
    check.record(result, saved, checks=tmp_path)
    assert len(check.read_history(tmp_path)) == 2
    assert {p.name for p in (tmp_path / "latest").iterdir()} == {s[3] for s in check.SCRIPTS}
    page = check.render_markdown(tmp_path)
    assert "**Passed.**" in page and page.count("| 2026-12-28T00:00:00Z | pass |") == 2


def test_published_page_is_up_to_date():
    assert Path("docs/check.md").read_text(encoding="utf-8") == check.render_markdown(), (
        "docs/check.md is out of date: run python -m compare.check --offline --markdown docs/check.md"
    )
