"""The committed HTML documentation must match its Markdown source."""

import importlib.util
import re
from pathlib import Path

DOCS = Path("docs")
spec = importlib.util.spec_from_file_location("docs_build", DOCS / "build.py")
docs_build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(docs_build)


def test_every_markdown_page_is_in_the_navigation():
    listed = {name for name, _ in docs_build.PAGES}
    assert listed == {p.name for p in DOCS.glob("*.md")}


def test_committed_html_is_up_to_date(tmp_path):
    for built in docs_build.build(tmp_path):
        committed = DOCS / built.name
        assert committed.exists(), f"{committed} is missing: run python docs/build.py"
        assert committed.read_text(encoding="utf-8") == built.read_text(encoding="utf-8"), (
            f"{committed} is out of date: run python docs/build.py"
        )


def test_no_relative_link_points_at_a_markdown_file(tmp_path):
    for built in docs_build.build(tmp_path):
        text = built.read_text(encoding="utf-8")
        assert not re.search(r'href="(?!https?://)[^"]*\.md(#[^"]*)?"', text), built.name


def test_python_examples_in_the_docs_compile():
    for page in DOCS.glob("*.md"):
        for n, block in enumerate(re.findall(r"```python\n(.*?)```", page.read_text(encoding="utf-8"), re.S)):
            compile(block, f"{page.name} example {n + 1}", "exec")
