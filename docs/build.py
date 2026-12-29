"""Build the documentation site from the Markdown pages in docs/.

    python docs/build.py              # writes docs/*.html next to the Markdown
    python docs/build.py --out _site  # writes a publishable copy elsewhere

The Markdown files are the source of all the text. This program adds the
layout, in the same style as the County Trends demo (USWDS colors and the
Public Sans font):

- The overview page is a dashboard: a header band with the main result, key
  figures, tabs and a list of the pages. The key figures come from the saved capture and from
  checks/latest.json, so they always agree with the evidence.
- Each other page has a header band, a list of the pages, and its sections as
  cards that open and close (docs/site.js). Without JavaScript, all sections
  are open.

The output has no timestamps, so building twice gives identical files and a
test can check that the committed HTML matches the Markdown.
"""

from __future__ import annotations

import argparse
import functools
import html
import json
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import NamedTuple

import markdown

DOCS = Path(__file__).resolve().parent
REPO = DOCS.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))  # "python docs/build.py" puts only docs/ on the path

from compare import compare  # noqa: E402

LICENSE_URL = "https://www.apache.org/licenses/LICENSE-2.0"
# A link to a file or a folder of the repository, or to a QDT repository on GitHub.
# The links to the logs of the GitHub Actions runs of this repository are not in this group.
SOURCE_LINK = re.compile(
    r'<a href="(?:\.\./[^"]*|https://github\.com/quantdt/(?!usgs-waterservice/actions/runs/)[^"]*)">(.*?)</a>',
    flags=re.S,
)
SITE_NAME = "USGS WaterServices migration, with proof"
SHORT_NAME = "USGS WaterServices migration"
NOTICE = (
    "Built by Quantitative Data Technologies (QDT) with public USGS data. "
    "Not affiliated with or endorsed by the U.S. Geological Survey."
)
SITE_NOTICE = (
    "Quantitative Data Technologies (QDT) made this demonstration with public data. "
    "This site is not a website of the United States government."
)
LATEST_CHECK = REPO / "checks" / "latest.json"
ASSETS = ["style.css", "site.js"]
FONTS = ["PublicSans-Regular.woff2", "PublicSans-Italic.woff2", "PublicSans-SemiBold.woff2", "PublicSans-Bold.woff2"]


class Page(NamedTuple):
    md: str  # Markdown file in docs/
    label: str  # name in the list of pages
    group: str  # group in the list of pages
    open: int | None  # number of sections that are open at the start; None opens all


# The list of pages, in sequence. The overview page has its own layout.
PAGES = [
    Page("index.md", "Overview", "Overview", None),
    Page("findings.md", "Results", "Overview", 1),
    Page("how-it-works.md", "How it works", "The proof", 1),
    Page("evidence.md", "The saved evidence", "The proof", 1),
    Page("comparison.md", "Comparison report", "The proof", 1),
    Page("check.md", "Scheduled check", "The proof", None),
    Page("legacy-scripts.md", "Legacy scripts", "The scripts", 0),
    Page("migrated-scripts.md", "Migrated scripts", "The scripts", 0),
    Page("migration-guide.md", "Migration guide", "Use the project", 0),
    Page("running.md", "How to run it", "Use the project", 0),
    Page("deploy.md", "How to deploy it", "Use the project", 1),
    Page("security.md", "Keys and data", "Use the project", 1),
]

# Small icons for the key figures. Each one is decoration: the label gives the meaning.
ICONS = {
    "values": '<path d="M4 20h16v-2H4zm2-4h3V9H6zm5 0h3V4h-3zm5 0h3v-5h-3z"/>',
    "same": '<path d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm-1.4 14.6-4.2-4.2 1.4-1.4 2.8 2.8 5.6-5.6 1.4 1.4z"/>',
    "list": '<path d="M4 6h2v2H4zm4 0h12v2H8zm-4 5h2v2H4zm4 0h12v2H8zm-4 5h2v2H4zm4 0h12v2H8z"/>',
    "calendar": '<path d="M7 2v2H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2h-2V2h-2v2H9V2zM5 10h14v10H5z"/>',
}

HEAD = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self'; script-src 'self'; font-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'">
<meta name="referrer" content="no-referrer">
<title>{full_title}</title>
<meta name="description" content="{description}">
<link rel="preload" href="fonts/PublicSans-Regular.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="fonts/PublicSans-Bold.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="style.css">
</head>
<body>
<a class="skip" href="#main">Skip to main content</a>
<section class="site-notice" aria-label="About this site">
<div class="container"><p>{site_notice}</p></div>
</section>
<header class="site-header">
<div class="container header-row">
<p class="site-name"><a href="index.html">{short_name}</a></p>
</div>
</header>
<main id="main">
"""

FOOT = """</main>
<footer class="site-footer">
<div class="footer-top"><div class="container"><a href="#main">Return to top</a></div></div>
<div class="container footer-body">
<p class="footer-name">Quantitative Data Technologies, LLC</p>
<p>{notice}</p>
<p>The code has the Apache License 2.0. The font is Public Sans, with the SIL Open Font License 1.1.</p>
</div>
</footer>
<script src="site.js"></script>
</body>
</html>
"""


class Section(NamedTuple):
    id: str
    heading: str  # HTML inside the h2
    body: str  # HTML after the h2


def rewrite_links(body: str) -> str:
    """Point Markdown links at the HTML pages, and remove the links to the source code.

    The site does not link to the source code, because the repositories can
    become private. A link to a file or a folder of a QDT repository becomes
    plain text. The links to the logs of the GitHub Actions runs stay, because
    they are the records of the runs. The link to LICENSE goes to the text of
    the license.
    """
    body = body.replace('href="../LICENSE"', f'href="{LICENSE_URL}"')
    body = SOURCE_LINK.sub(r"\1", body)
    return re.sub(r'href="([\w.-]+)\.md(#[^"]*)?"', lambda m: f'href="{m.group(1)}.html{m.group(2) or ""}"', body)


def to_html(text: str) -> str:
    body = markdown.markdown(text, extensions=["tables", "fenced_code", "toc"], output_format="html")
    body = rewrite_links(body)
    body = body.replace("<th>", '<th scope="col">')  # every table here has a header row
    # Each table can scroll sideways on a narrow screen (docs/site.js makes a wide one focusable).
    body = re.sub(r"<table>.*?</table>", lambda m: f'<div class="table-wrap">{m.group(0)}</div>', body, flags=re.S)
    # A note that starts with CAUTION or WARNING is a warning. Other notes are information.
    body = re.sub(
        r"<blockquote>(\s*<p><strong>(CAUTION|WARNING):)",
        r'<blockquote class="alert alert-warning">\1',
        body,
    )
    body = body.replace("<blockquote>", '<blockquote class="alert alert-info">')
    return body


def split(body: str) -> tuple[str, str, str, list[Section]]:
    """Split a page into its title, its introduction and its h2 sections."""
    h1 = re.match(r'\s*<h1 id="([^"]*)">(.*?)</h1>', body, flags=re.S)
    if not h1:
        raise ValueError("each page must start with a level 1 heading")
    parts = re.split(r'(?=<h2 id=")', body[h1.end() :])
    sections = []
    for part in parts[1:]:
        h2 = re.match(r'<h2 id="([^"]+)">(.*?)</h2>', part, flags=re.S)
        sections.append(Section(h2.group(1), h2.group(2), part[h2.end() :].strip()))
    return h1.group(1), h1.group(2), parts[0].strip(), sections


def take_lead(intro: str) -> tuple[str, str]:
    """Split the first paragraph from the rest of the introduction."""
    first = re.match(r"<p>(.*?)</p>", intro, flags=re.S)
    if not first:
        return "", intro
    return first.group(1), intro[first.end() :].strip()


def drop_notice(fragment: str) -> str:
    """The footer of each page shows the QDT notice, so the text does not need a second copy."""
    pattern = r'<blockquote class="alert alert-info">\s*<p>' + re.escape(NOTICE) + r"</p>\s*</blockquote>"
    return re.sub(pattern, "", fragment).strip()


def plain(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", fragment))).strip()


def icon(name: str) -> str:
    return (
        '<svg class="icon" viewBox="0 0 24 24" width="18" height="18" fill="currentColor" '
        f'aria-hidden="true" focusable="false">{ICONS[name]}</svg>'
    )


def long_date(stamp: str) -> str:
    when = datetime.strptime(stamp[:10], "%Y-%m-%d")
    return f"{when:%B} {when.day}, {when.year}"


@functools.lru_cache(maxsize=1)
def figures() -> dict:
    """The key figures of the overview page, from the saved capture and the latest weekly check."""
    report = compare.build_report(REPO / compare.REFERENCE_CAPTURE)
    dv, cv = report["daily_values"], report["continuous_values"]
    latest = json.loads(LATEST_CHECK.read_text(encoding="utf-8"))
    site_rows = next(o for o in report["outputs"] if o["script"] == "site_info")["rows_legacy"]
    return {
        "old": dv["legacy_values"] + cv["legacy_readings"],
        "daily": dv["legacy_values"],
        "readings": cv["legacy_readings"],
        "identical": dv["identical"] + cv["identical"],
        "different": dv["different"] + cv["different"],
        "differences": report["differences"],
        "unexplained": report["unexplained"],
        "gages": site_rows,
        "scripts": len(report["outputs"]),
        "captured": long_date(report["captured_at"]),
        "check_passed": latest["status"] == "pass",
        "check_date": long_date(latest["checked_at"]),
    }


def page_list(current: str) -> str:
    groups: dict[str, list[Page]] = {}
    for page in PAGES:
        groups.setdefault(page.group, []).append(page)
    out = []
    for n, (group, pages) in enumerate(groups.items(), start=1):
        items = "\n".join(
            f'<li><a href="{Path(p.md).with_suffix(".html").name}"'
            + (' aria-current="page"' if p.md == current else "")
            + f">{html.escape(p.label)}</a></li>"
            for p in pages
        )
        out.append(
            f'<p class="sidenav-group" id="pages-{n}">{html.escape(group)}</p>\n'
            f'<ul aria-labelledby="pages-{n}">\n{items}\n</ul>'
        )
    return (
        '<nav class="sidenav" aria-label="Pages">\n<details class="sidenav-box" open>\n'
        "<summary>Pages in this site</summary>\n"
        + "\n".join(out)
        + "\n</details>\n</nav>"
    )


def stat(name: str, label: str, value: str, note: str, kind: str = "") -> str:
    css = f"stat {kind}".strip()
    return (
        f'<li class="{css}">\n<p class="stat-label">{icon(name)}{label}</p>\n'
        f'<p class="stat-value">{value}</p>\n<p class="stat-note">{note}</p>\n</li>'
    )


def doc_tiles(section: Section) -> str | None:
    """Show the table of pages on the overview page as groups of links."""
    rows = re.findall(r'<tr>\s*<td><a href="([^"]+)">(.*?)</a></td>\s*<td>(.*?)</td>\s*</tr>', section.body, re.S)
    if not rows:
        return None
    descriptions = {href: (label, text) for href, label, text in rows}
    groups: dict[str, list[str]] = {}
    for page in PAGES:
        href = Path(page.md).with_suffix(".html").name
        if href in descriptions:
            label, text = descriptions[href]
            groups.setdefault(page.group, []).append(
                f'<li><a href="{href}">{label}</a><span>{text}</span></li>'
            )
    columns = "\n".join(
        f'<div class="doc-group">\n<h3>{html.escape(group)}</h3>\n<ul class="doc-links">\n'
        + "\n".join(items)
        + "\n</ul>\n</div>"
        for group, items in groups.items()
    )
    return (
        f'<section class="card card-wide">\n<h2 id="{section.id}">{section.heading}</h2>\n'
        f'<div class="doc-groups">\n{columns}\n</div>\n</section>'
    )


def render_overview(page: Page, h1_id: str, title: str, intro: str, sections: list[Section]) -> tuple[str, str]:
    f = figures()
    lead, rest = take_lead(intro)
    rest = drop_notice(rest)
    by_id = {s.id: s for s in sections}

    # The schedule table of "The problem" goes into the panel of the header band.
    schedule = ""
    if "the-problem" in by_id:
        problem = by_id["the-problem"]
        table = re.search(r'<div class="table-wrap">.*?</div>', problem.body, flags=re.S)
        if table:
            schedule = table.group(0)
            by_id["the-problem"] = problem._replace(body=problem.body.replace(schedule, "").strip())

    if f["different"] == 0:
        same_note = "All the old values. No value is different."
    else:
        same_note = f"{f['different']:,} values are different."
    if f["unexplained"] == 0:
        diff_note = "Each difference has a written explanation."
    else:
        diff_note = f"{f['unexplained']} differences do not have an explanation."
    check_value = "Passed" if f["check_passed"] else "Failed"
    stats = "\n".join(
        [
            stat("values", "Old values compared", f"{f['old']:,}", f"{f['daily']:,} daily values and {f['readings']:,} 15-minute readings"),
            stat("same", "Identical in the new API", f"{f['identical']:,}", same_note, "stat-good" if f["different"] == 0 else "stat-bad"),
            stat("list", "Differences in the outputs", f"{f['differences']}", diff_note, "stat-good" if f["unexplained"] == 0 else "stat-bad"),
            stat("calendar", "Weekly check", check_value, f"Last check on {f['check_date']}. The check runs each Monday.", "stat-good" if f["check_passed"] else "stat-bad"),
        ]
    )

    # The other sections are tabs in one card (docs/site.js). Without JavaScript, they are one after the other.
    panels, tiles, fine_print = [], "", ""
    for s in sections:
        s = by_id[s.id]
        if s.id == "the-documentation":
            tiles = doc_tiles(s) or ""
            if tiles:
                continue
        if s.id == "license":
            fine_print = f'<div class="fine-print">\n<h2 id="{s.id}">{s.heading}</h2>\n{s.body}\n</div>'
            continue
        panels.append(f'<section class="tab-panel" id="{s.id}--panel">\n<h2 id="{s.id}">{s.heading}</h2>\n{s.body}\n</section>')

    panel = ""
    if schedule:
        panel = (
            '<div class="hero-panel">\n<p class="panel-title">The WaterServices schedule</p>\n'
            '<p class="panel-note">USGS makes the old service slower in steps. The dates can change.</p>\n'
            f"{schedule}\n</div>"
        )
    facts = (
        f'<ul class="facts">\n<li><strong>{f["gages"]}</strong> stream gages in Virginia</li>\n'
        f'<li><strong>{f["scripts"]}</strong> legacy scripts</li>\n'
        f'<li>Capture of <strong>{f["captured"]}</strong></li>\n</ul>'
    )
    body = f"""<div class="hero hero-home">
<div class="container hero-grid">
<div class="hero-text">
<p class="eyebrow">Data migration with proof</p>
<h1 id="{h1_id}">{title}</h1>
<p class="lead">{lead}</p>
{facts}
<p class="hero-actions"><a class="button" href="migration-guide.html">Read the migration guide</a><a class="button button-outline" href="findings.html">Read the results</a></p>
</div>
{panel}
</div>
</div>
<div class="container page-body">
{rest}
<ul class="stats" aria-label="Key figures">
{stats}
</ul>
<div class="card tabs" data-label="About this project">
{chr(10).join(panels)}
</div>
{tiles}
{fine_print}
</div>
"""
    return body, plain(lead)


def render_doc(page: Page, h1_id: str, title: str, intro: str, sections: list[Section]) -> tuple[str, str]:
    lead, rest = take_lead(intro)
    rest = drop_notice(rest)
    open_count = len(sections) if page.open is None else page.open
    blocks = []
    if rest:
        blocks.append(f'<div class="card intro">\n{rest}\n</div>')
    if len(sections) > 1:
        blocks.append('<div class="toolbar"><button type="button" class="link-button js-toggle-all" hidden>Open all sections</button></div>')
    for n, s in enumerate(sections):
        state = "true" if n < open_count else "false"
        blocks.append(
            f'<section class="card section" data-open="{state}">\n'
            f'<h2 class="section-title" id="{s.id}">{s.heading}</h2>\n'
            f'<div class="section-body" id="{s.id}--content">\n{s.body}\n</div>\n</section>'
        )
    lead_html = f'<p class="lead">{lead}</p>\n' if lead else ""
    blocks_html = "\n".join(blocks)
    body = f"""<div class="hero">
<div class="container">
<nav class="crumbs" aria-label="Breadcrumb"><ol><li><a href="index.html">Overview</a></li><li><span aria-current="page">{html.escape(page.label)}</span></li></ol></nav>
<h1 id="{h1_id}">{title}</h1>
{lead_html}</div>
</div>
<div class="container page-body layout">
{page_list(page.md)}
<div class="content">
{blocks_html}
</div>
</div>
"""
    return body, plain(lead)


def render(md_name: str) -> str:
    page = next(p for p in PAGES if p.md == md_name)
    text = (DOCS / md_name).read_text(encoding="utf-8")
    h1_id, title, intro, sections = split(to_html(text))
    renderer = render_overview if md_name == "index.md" else render_doc
    body, description = renderer(page, h1_id, title, intro, sections)
    title_text = plain(title)
    full_title = title_text if title_text == SITE_NAME else f"{title_text} | {SITE_NAME}"
    if len(description) > 200:
        description = description[:197].rsplit(" ", 1)[0] + "..."
    head = HEAD.format(
        full_title=html.escape(full_title),
        description=html.escape(description),
        site_notice=SITE_NOTICE,
        short_name=html.escape(SHORT_NAME),
    )
    foot = FOOT.format(notice=NOTICE)
    return head + body + foot


def build(out: Path) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for page in PAGES:
        target = out / Path(page.md).with_suffix(".html").name
        target.write_text(render(page.md), encoding="utf-8", newline="\n")
        written.append(target)
    if out.resolve() != DOCS:
        for name in ASSETS:
            shutil.copyfile(DOCS / name, out / name)
        (out / "fonts").mkdir(exist_ok=True)
        for name in FONTS:
            shutil.copyfile(DOCS / "fonts" / name, out / "fonts" / name)
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=DOCS, help="folder to write the HTML to (default: docs/)")
    args = parser.parse_args()
    for path in build(args.out):
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
