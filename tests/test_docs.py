"""The committed HTML documentation must match its Markdown source, and the site must be complete."""

import importlib.util
import json
import re
from pathlib import Path

import pytest

DOCS = Path("docs")
spec = importlib.util.spec_from_file_location("docs_build", DOCS / "build.py")
docs_build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(docs_build)


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    docs_build.build(out)
    return out


def pages(site):
    return {p.name: p.read_text(encoding="utf-8") for p in site.glob("*.html")}


def test_every_markdown_page_is_in_the_navigation():
    listed = {page.md for page in docs_build.PAGES}
    assert listed == {p.name for p in DOCS.glob("*.md")}


def test_committed_html_is_up_to_date(site):
    for built in sorted(site.glob("*.html")):
        committed = DOCS / built.name
        assert committed.exists(), f"{committed} is missing: run python docs/build.py"
        assert committed.read_text(encoding="utf-8") == built.read_text(encoding="utf-8"), (
            f"{committed} is out of date: run python docs/build.py"
        )


def test_the_site_has_its_styles_script_and_fonts(site):
    for name in docs_build.ASSETS:
        assert (site / name).read_bytes() == (DOCS / name).read_bytes()
    for name in docs_build.FONTS:
        assert (site / "fonts" / name).read_bytes() == (DOCS / "fonts" / name).read_bytes()


def test_no_relative_link_points_at_a_markdown_file(site):
    for name, text in pages(site).items():
        assert not re.search(r'href="(?!https?://)[^"]*\.md(#[^"]*)?"', text), name


def test_the_site_does_not_link_to_the_source_code(site):
    # No link to the repository, to a QDT page on GitHub or to the log of a GitHub Actions run.
    for name, text in pages(site).items():
        for href in re.findall(r'href="([^"]+)"', text):
            assert not href.startswith("../"), f"{name}: link to {href}"
            assert not href.startswith("https://github.com/quantdt/"), f"{name}: link to {href}"
            assert not re.match(r"https?://(www\.)?github\.com/[^/]+/[^/]+/actions\b", href), f"{name}: link to {href}"


def test_each_local_link_goes_to_a_page_and_an_id_that_exist(site):
    built = pages(site)
    ids = {name: set(re.findall(r'\bid="([^"]+)"', text)) for name, text in built.items()}
    for name, text in built.items():
        for href in re.findall(r'href="(?!https?://|mailto:)([^"]+)"', text):
            target, _, fragment = href.partition("#")
            if target and not target.endswith(".html"):
                continue  # the style sheet and the fonts; another test examines them
            target = target or name
            assert target in built, f"{name}: link to {href}"
            if fragment:
                assert fragment in ids[target], f"{name}: link to {href}"


def test_each_page_has_one_title_and_unique_ids(site):
    for name, text in pages(site).items():
        assert len(re.findall(r"<h1\b", text)) == 1, name
        found = re.findall(r'\bid="([^"]+)"', text)
        assert len(found) == len(set(found)), name


def test_the_overview_figures_agree_with_the_evidence(site):
    report = docs_build.compare.build_report(docs_build.REPO / docs_build.compare.REFERENCE_CAPTURE)
    latest = json.loads(docs_build.LATEST_CHECK.read_text(encoding="utf-8"))
    dv, cv = report["daily_values"], report["continuous_values"]
    overview = (site / "index.html").read_text(encoding="utf-8")
    figures = re.findall(r'<p class="stat-value">([^<]+)</p>', overview)
    assert figures == [
        f"{dv['legacy_values'] + cv['legacy_readings']:,}",
        f"{dv['identical'] + cv['identical']:,}",
        str(report["differences"]),
        "Passed" if latest["status"] == "pass" else "Failed",
    ]


def test_the_overview_lists_every_other_page(site):
    overview = (site / "index.html").read_text(encoding="utf-8")
    tiles = re.search(r'<div class="doc-groups">(.*?)</section>', overview, re.S).group(1)
    for page in docs_build.PAGES[1:]:
        assert f'href="{Path(page.md).with_suffix(".html").name}"' in tiles, page.md


def test_python_examples_in_the_docs_compile():
    for page in DOCS.glob("*.md"):
        for n, block in enumerate(re.findall(r"```python\n(.*?)```", page.read_text(encoding="utf-8"), re.S)):
            compile(block, f"{page.name} example {n + 1}", "exec")
