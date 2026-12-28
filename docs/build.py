"""Build the HTML documentation from the Markdown pages in docs/.

    python docs/build.py              # writes docs/*.html next to the Markdown
    python docs/build.py --out _site  # writes a publishable copy elsewhere

The output has no timestamps, so building twice gives identical files and a
test can check that the committed HTML matches the Markdown.
"""

import argparse
import html
import re
import shutil
from pathlib import Path

import markdown

DOCS = Path(__file__).resolve().parent
REPO_URL = "https://github.com/quantdt/usgs-waterservice"
BRANCH = "master"
SITE_NAME = "USGS WaterServices migration, with proof"

# Navigation order: (Markdown file, label)
PAGES = [
    ("index.md", "Overview"),
    ("how-it-works.md", "How it works"),
    ("evidence.md", "The saved evidence"),
    ("legacy-scripts.md", "Legacy scripts"),
    ("migrated-scripts.md", "Migrated scripts"),
    ("comparison.md", "Comparison report"),
    ("check.md", "Scheduled check"),
    ("findings.md", "Results"),
    ("migration-guide.md", "Migration guide"),
    ("security.md", "Keys and data"),
    ("running.md", "How to run it"),
    ("deploy.md", "How to deploy it"),
]

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{full_title}</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<a class="skip" href="#main">Skip to main content</a>
<header>
<p class="site"><a href="index.html">{site}</a></p>
<nav aria-label="Documentation">
<ul>
{nav}
</ul>
</nav>
</header>
<main id="main">
{body}
</main>
<footer>
<p>Built by Quantitative Data Technologies (QDT) with public USGS data. Not affiliated with or endorsed by the U.S. Geological Survey.</p>
<p>The source of this page is <a href="{source}"><code>docs/{md}</code></a>. The code is in <a href="{repo}">{repo_name}</a>, with the Apache License 2.0.</p>
</footer>
</body>
</html>
"""


def rewrite_links(body: str) -> str:
    """Point Markdown links at the HTML pages, and repository paths at GitHub."""

    def fix(match: re.Match) -> str:
        href = match.group(1)
        if re.match(r"^[\w.-]+\.md(#.*)?$", href):
            href = re.sub(r"\.md(?=#|$)", ".html", href)
        elif href.startswith("../"):
            path = href[3:]
            kind = "tree" if path.endswith("/") else "blob"  # folders are written with a trailing slash
            href = f"{REPO_URL}/{kind}/{BRANCH}/{path.rstrip('/')}"
        return f'href="{href}"'

    return re.sub(r'href="([^"]+)"', fix, body)


def render(md_name: str) -> str:
    text = (DOCS / md_name).read_text(encoding="utf-8")
    body = markdown.markdown(text, extensions=["tables", "fenced_code", "toc"], output_format="html")
    body = rewrite_links(body)
    body = re.sub(r"<th>", '<th scope="col">', body)  # every table here has a header row
    title_match = re.search(r"^# (.+)$", text, flags=re.M)
    title = title_match.group(1).strip() if title_match else md_name
    nav = "\n".join(
        f'<li><a href="{Path(name).with_suffix(".html").name}"'
        + (' aria-current="page"' if name == md_name else "")
        + f">{html.escape(label)}</a></li>"
        for name, label in PAGES
    )
    full_title = title if title == SITE_NAME else f"{title} | {SITE_NAME}"
    return PAGE.format(
        full_title=html.escape(full_title),
        site=html.escape(SITE_NAME),
        nav=nav,
        body=body.strip(),
        md=md_name,
        source=f"{REPO_URL}/blob/{BRANCH}/docs/{md_name}",
        repo=REPO_URL,
        repo_name="quantdt/usgs-waterservice",
    )


def build(out: Path) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for md_name, _ in PAGES:
        target = out / Path(md_name).with_suffix(".html").name
        target.write_text(render(md_name), encoding="utf-8", newline="\n")
        written.append(target)
    if out.resolve() != DOCS:
        shutil.copyfile(DOCS / "style.css", out / "style.css")
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=DOCS, help="folder to write the HTML to (default: docs/)")
    args = parser.parse_args()
    for path in build(args.out):
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
