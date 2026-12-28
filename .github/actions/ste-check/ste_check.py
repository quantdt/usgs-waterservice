"""Check Markdown and HTML text against the QDT STE writing rules.

The rules come from ASD-STE100 Simplified Technical English (STE). STYLE.md
gives them in short form. This script checks only the rules that a program
can measure. A person must check word choice against the STE dictionary.

Usage:
    python ste_check.py [--strict] [--config FILE] PATH [PATH ...]

PATH is a file or a folder. In a folder, the script checks all .md, .qmd and
.html files. Exit status: 0 = no errors, 1 = errors (or warnings with
--strict), 2 = incorrect use.
"""

from __future__ import annotations

import argparse
import fnmatch
import html
import os
import re
import sys
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10 and earlier
    tomllib = None

PROCEDURE_LIMIT = 20  # words in a sentence of a procedure step
DESCRIPTIVE_LIMIT = 25  # words in a sentence of descriptive text
PARAGRAPH_LIMIT = 6  # sentences in a paragraph

SUFFIXES = {".md", ".markdown", ".qmd", ".html", ".htm"}
SKIP_DIRS = {
    ".git", ".venv", "venv", "node_modules", "_site", "_freeze", ".quarto",
    ".pytest_cache", "__pycache__", "site-packages",
}
DEFAULT_EXCLUDES = ["**/LICENSE*", "**/CHANGELOG*"]

# Text in bold (UI labels and names, as they show on screen) is between these
# marks. The word checks do not look at it. The word count does.
LABEL_START, LABEL_END = "\x01", "\x02"
LABEL_SPAN = re.compile("\x01[^\x02]*\x02")

# Words that end in "ing" but are not verb forms. "meaning", "opening" and
# "warning" are nouns in the STE dictionary.
ING_OK = {
    "anything", "bring", "ceiling", "cling", "during", "evening", "everything",
    "fling", "king", "lightning", "meaning", "morning", "nothing", "offspring",
    "opening", "ping", "ring", "sibling", "sing", "sling", "something", "spring",
    "sting", "string", "swing", "thing", "viking", "warning", "wing", "wring",
    "wyoming",
}

# Phrasal verbs. STE uses one verb for one action.
PHRASAL = [
    "back up", "backed up", "boil down", "break down", "bring up",
    "carry on", "carry out", "carried out", "check out", "clean up",
    "come back", "comes back", "end up", "ends up", "fall back", "falls back",
    "figure out", "fill in", "fill out", "find out", "finds out", "get rid of",
    "give up", "go through", "goes through", "hand off", "keep up",
    "leave out", "left out", "lock down", "locked down", "log in", "logged in",
    "log out", "look into", "look up", "make up", "pass on", "pick up",
    "point out", "roll back", "set up", "sets up", "show up", "shut down",
    "sign in", "signed in", "sign up", "signed up", "sort out", "spin up",
    "start up", "sum up", "switch off", "switch on", "take over", "tear down",
    "throw away", "try out", "turn off", "turns off", "turned off", "turn on",
    "turns on", "turned on", "wrap up", "write down",
]
PHRASAL_RE = re.compile(r"\b(" + "|".join(re.escape(p) for p in PHRASAL) + r")\b", re.I)

# House word list: words to replace. See STYLE.md.
AVOID = {
    "a lot": "many, or much",
    "actually": "delete it",
    "and/or": "write the two cases",
    "basically": "delete it",
    "commence": "start",
    "ensure": "make sure",
    "ensures": "makes sure",
    "facilitate": "help",
    "going to": "will",
    "hence": "so",
    "in order to": "to",
    "just": "only, or delete it",
    "leverage": "use",
    "lots of": "many, or much",
    "numerous": "many",
    "please": "delete it",
    "prior to": "before",
    "quite": "delete it",
    "really": "delete it",
    "simply": "delete it",
    "subsequently": "then, or after",
    "terminate": "stop",
    "thus": "so",
    "utilize": "use",
    "utilizes": "uses",
    "utilized": "used",
    "via": "through, with or by",
    "whilst": "while",
    "will be able to": "can",
}
AVOID_RE = re.compile(
    r"(?<![\w/-])(" + "|".join(re.escape(w) for w in sorted(AVOID, key=len, reverse=True)) + r")(?![\w/-])",
    re.I,
)

CONTRACTION_RE = re.compile(
    r"\b(?:[a-z]+n['\u2019]t|(?:it|that|there|here|what|who|where|let|he|she)['\u2019]s"
    r"|[a-z]+['\u2019](?:re|ve|ll|d|m))\b",
    re.I,
)
LATIN_RE = re.compile(
    r"(?<![\w.])(e\.\s?g\.?|i\.\s?e\.?|etc\.?|et\s+al\.?|viz\.|cf\.|vs\.?|n\.\s?b\.|a\.k\.a\.?)(?![\w])",
    re.I,
)
PARTICIPLE = (
    r"(?:\w+ed|\w+en|made|set|sent|kept|put|run|built|held|found|given|shown|done|known"
    r"|read|written|taken|seen|paid|told|cut|shut|sold|bought|brought|caught|taught"
    r"|thought|left|lost|met|led|fed|hit|let|lit|spent|split|spread|struck|stuck|won)"
)
BE = r"(?:is|are|was|were|be|been|being)(?:\s+not)?"
PASSIVE_BY_RE = re.compile(rf"\b{BE}\s+(?:\w+ly\s+)?{PARTICIPLE}\s+by\b", re.I)
PASSIVE_RE = re.compile(rf"\b{BE}\s+(?:\w+ly\s+)?{PARTICIPLE}\b", re.I)
ING_RE = re.compile(r"\b([A-Za-z]+ing)s?\b")
ABBREV = {"Inc", "No", "Dr", "Mr", "Ms", "Mrs", "St", "Jr", "Sr", "Co", "Ltd", "Corp", "Fig", "Vol"}


@dataclass
class Block:
    kind: str  # step, item, para, cell or heading
    line: int
    text: str


@dataclass
class Finding:
    level: str  # error or warning
    code: str
    path: str
    line: int
    message: str


# ---------------------------------------------------------------- Markdown

CODE_SPAN = re.compile(r"(`+)(.+?)\1")
IMAGE = re.compile(r"!\[([^\]]*)\]\([^)]*\)")
LINK = re.compile(r"\[([^\]]+)\]\([^)]*\)")
REF_LINK = re.compile(r"\[([^\]]+)\]\[[^\]]*\]")
AUTOLINK = re.compile(r"<(?:https?://|mailto:)[^>]+>")
URL = re.compile(r"\bhttps?://[^\s<>()\]]+")
HTML_TAG = re.compile(r"</?[A-Za-z][^>]*>")
BOLD = re.compile(r"(\*\*|__)(.+?)\1")
ATTRS = re.compile(r"\s*\{[^}]*\}\s*$")


def clean_inline(text: str) -> str:
    text = CODE_SPAN.sub(" CODE ", text)
    text = IMAGE.sub(r"\1", text)
    text = LINK.sub(r"\1", text)
    text = REF_LINK.sub(r"\1", text)
    text = AUTOLINK.sub(" URL ", text)
    text = URL.sub(lambda m: "URL" + m.group(0)[len(m.group(0).rstrip(".,:")):], text)
    text = HTML_TAG.sub(" ", text)
    text = BOLD.sub(lambda m: LABEL_START + m.group(2) + LABEL_END, text)
    text = text.replace("*", "")
    text = html.unescape(text)
    return " ".join(text.split())


def markdown_blocks(source: str) -> list[Block]:
    lines = source.splitlines()
    start = 0
    if lines and lines[0].strip() == "---":
        for j in range(1, len(lines)):
            if lines[j].strip() in ("---", "..."):
                start = j + 1
                break
    blocks: list[Block] = []
    current: Block | None = None
    fence = None
    in_comment = False

    def flush() -> None:
        nonlocal current
        if current is not None:
            current.text = clean_inline(current.text)
            if current.text:
                blocks.append(current)
        current = None

    for n in range(start, len(lines)):
        line, lineno = lines[n], n + 1
        stripped = line.strip()
        if fence:
            if stripped.startswith(fence):
                fence = None
            continue
        fence_match = re.match(r"(`{3,}|~{3,})", stripped)
        if fence_match:
            flush()
            fence = fence_match.group(1)
            continue
        if in_comment:
            if "-->" not in line:
                continue
            in_comment = False
            line = line.split("-->", 1)[1]
        while "<!--" in line:
            before, _, after = line.partition("<!--")
            if "-->" in after:
                line = before + after.split("-->", 1)[1]
            else:
                line, in_comment = before, True
        stripped = line.strip()
        while stripped.startswith(">"):
            stripped = stripped[1:].strip()
        if not stripped:
            flush()
            continue
        if stripped.startswith("#"):
            flush()
            blocks.append(Block("heading", lineno, clean_inline(ATTRS.sub("", stripped.lstrip("#")))))
            continue
        if stripped.startswith("|"):
            flush()
            cells = [c.strip() for c in re.split(r"(?<!\\)\|", stripped.strip("|"))]
            if all(re.fullmatch(r":?-{3,}:?", c) for c in cells if c):
                continue
            for cell in cells:
                text = clean_inline(cell)
                if text:
                    blocks.append(Block("cell", lineno, text))
            continue
        step = re.match(r"\d+[.)]\s+(.*)", stripped)
        item = re.match(r"[-*+]\s+(.*)", stripped)
        if step:
            flush()
            current = Block("step", lineno, step.group(1))
        elif item:
            flush()
            current = Block("item", lineno, item.group(1))
        elif current is None:
            current = Block("para", lineno, stripped)
        else:
            current.text += " " + stripped
    flush()
    return blocks


# -------------------------------------------------------------------- HTML

BLOCK_TAGS = {
    "address", "article", "aside", "blockquote", "body", "caption", "dd", "div",
    "dl", "dt", "figcaption", "figure", "footer", "form", "h1", "h2", "h3", "h4",
    "h5", "h6", "header", "label", "legend", "li", "main", "nav", "p", "section",
    "summary", "table", "tbody", "td", "tfoot", "th", "thead", "title", "tr",
}
SKIP_TAGS = {"script", "style", "pre", "svg", "noscript", "template", "math"}
CODE_TAGS = {"code", "kbd", "samp", "var"}
LABEL_TAGS = {"strong", "b"}


class HTMLBlocks(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocks: list[Block] = []
        self.buffer: list[str] = []
        self.kind = "para"
        self.line = 1
        self.skip = 0
        self.code = 0
        self.lists: list[str] = []

    def flush(self) -> None:
        text = " ".join("".join(self.buffer).split())
        if text:
            self.blocks.append(Block(self.kind, self.line, text))
        self.buffer = []

    def handle_starttag(self, tag, attrs):
        if tag in SKIP_TAGS:
            self.skip += 1
            return
        if self.skip:
            return
        if tag in CODE_TAGS:
            self.code += 1
            self.buffer.append(" CODE ")
        elif tag in LABEL_TAGS:
            self.buffer.append(LABEL_START)
        elif tag == "br":
            self.buffer.append(" ")
        elif tag in ("ol", "ul"):
            self.flush()
            self.lists.append(tag)
        elif tag in BLOCK_TAGS:
            self.flush()
            if tag == "li":
                self.kind = "step" if self.lists and self.lists[-1] == "ol" else "item"
            elif tag in ("td", "th"):
                self.kind = "cell"
            elif tag in ("h1", "h2", "h3", "h4", "h5", "h6", "title"):
                self.kind = "heading"
            else:
                self.kind = "para"

    def handle_endtag(self, tag):
        if tag in SKIP_TAGS:
            self.skip = max(0, self.skip - 1)
            return
        if self.skip:
            return
        if tag in CODE_TAGS:
            self.code = max(0, self.code - 1)
        elif tag in LABEL_TAGS:
            self.buffer.append(LABEL_END)
        elif tag in ("ol", "ul"):
            self.flush()
            if self.lists:
                self.lists.pop()
            self.kind = "para"
        elif tag in BLOCK_TAGS:
            self.flush()
            self.kind = "para"

    def handle_data(self, data):
        if self.skip or self.code:
            return
        if not "".join(self.buffer).strip() and data.strip():
            self.line = self.getpos()[0] + data[: len(data) - len(data.lstrip())].count("\n")
        self.buffer.append(data)


def html_blocks(source: str) -> list[Block]:
    parser = HTMLBlocks()
    parser.feed(source)
    parser.close()
    parser.flush()
    for block in parser.blocks:
        block.text = " ".join(URL.sub("URL", block.text).split())
    return parser.blocks


# ------------------------------------------------------------------ checks

def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])[\"')\]\u201d\x02]*\s+", text)
    sentences: list[str] = []
    for part in parts:
        if sentences and ends_with_abbreviation(sentences[-1]):
            sentences[-1] += " " + part
        else:
            sentences.append(part)
    return [s for s in sentences if count_words(s)]


def ends_with_abbreviation(sentence: str) -> bool:
    words = strip_labels(sentence).split()
    if not words or not words[-1].endswith("."):
        return False
    word = words[-1].rstrip(".")
    # A single capital letter is not an abbreviation here: "R." ends a sentence
    # about the R language more often than it is an initial.
    return word in ABBREV or re.fullmatch(r"(?:[A-Za-z]\.)+[A-Za-z]", word) is not None


def strip_labels(text: str) -> str:
    return text.replace(LABEL_START, "").replace(LABEL_END, "")


def count_words(sentence: str) -> int:
    return sum(1 for token in strip_labels(sentence).split() if re.search(r"[A-Za-z0-9]", token))


def preview(sentence: str, words: int = 8) -> str:
    tokens = strip_labels(sentence).split()
    text = " ".join(tokens[:words])
    return text + (" ..." if len(tokens) > words else "")


def remove_names(text: str, names: list[re.Pattern]) -> str:
    text = LABEL_SPAN.sub(" ", text)
    for pattern in names:
        text = pattern.sub(" ", text)
    return text


def check_block(block: Block, path: str, names: list[re.Pattern]) -> list[Finding]:
    found: list[Finding] = []

    def add(level: str, code: str, message: str) -> None:
        found.append(Finding(level, code, path, block.line, message))

    plain = strip_labels(block.text)
    if ";" in plain:
        add("error", "STE-SEMI", f'Do not use a semicolon. Write two sentences: "{preview(plain)}"')
    for match in CONTRACTION_RE.finditer(plain):
        add("error", "STE-CONTR", f'Do not use contractions: "{match.group(0)}"')
    for match in LATIN_RE.finditer(plain):
        add("error", "STE-LATIN", f'Do not use Latin abbreviations: "{match.group(0).strip()}"')

    sentences = split_sentences(block.text)
    if block.kind != "heading":
        limit = PROCEDURE_LIMIT if block.kind == "step" else DESCRIPTIVE_LIMIT
        kind = "a procedure step" if block.kind == "step" else "descriptive text"
        for sentence in sentences:
            words = count_words(sentence)
            if words > limit:
                add("error", "STE-LEN",
                    f'Sentence has {words} words. The limit for {kind} is {limit}: "{preview(sentence)}"')
        if len(sentences) > PARAGRAPH_LIMIT:
            add("warning", "STE-PARA",
                f"Paragraph has {len(sentences)} sentences. The limit is {PARAGRAPH_LIMIT}.")

    words_text = remove_names(block.text, names)
    for match in ING_RE.finditer(words_text):
        word = match.group(1)
        if word.lower() not in ING_OK and len(word) > 4:
            add("warning", "STE-ING",
                f'Use an "-ing" word only in a technical name: "{match.group(0)}"')
    for match in PHRASAL_RE.finditer(words_text):
        add("warning", "STE-PHRASAL", f'Do not use a phrasal verb: "{match.group(0)}"')
    for match in AVOID_RE.finditer(words_text):
        word = match.group(0)
        add("warning", "STE-WORD", f'Replace "{word}" ({AVOID[word.lower()]}).')
    for match in PASSIVE_BY_RE.finditer(words_text):
        add("warning", "STE-PASSIVE", f'Use the active voice. Make the doer the subject: "{match.group(0)}"')
    if block.kind == "step":
        for match in PASSIVE_RE.finditer(words_text):
            if not PASSIVE_BY_RE.match(words_text, match.start()):
                add("warning", "STE-PASSIVE", f'Use the active voice in a procedure: "{match.group(0)}"')
    return found


# ------------------------------------------------------------------- files

def load_config(path: str | None, use_config: bool = True) -> tuple[list[str], list[re.Pattern]]:
    if not use_config:
        return [], []
    if path is None:
        path = ".ste.toml" if Path(".ste.toml").is_file() else None
    if path is None:
        return [], []
    if tomllib is None:
        sys.exit(f"ste_check: Python 3.11 or later is necessary to read {path}")
    with open(path, "rb") as handle:
        data = tomllib.load(handle)
    excludes = [str(p) for p in data.get("exclude", [])]
    names = [
        re.compile(r"(?<![\w-])" + re.escape(str(n)) + r"(?![\w-])", re.I)
        for n in sorted(data.get("technical_names", []), key=len, reverse=True)
    ]
    return excludes, names


def excluded(rel: str, patterns: list[str]) -> bool:
    for pattern in patterns:
        if fnmatch.fnmatch(rel, pattern):
            return True
        if pattern.startswith("**/") and fnmatch.fnmatch(rel, pattern[3:]):
            return True
    return False


def find_files(paths: list[str], patterns: list[str]) -> list[Path]:
    files: list[Path] = []
    for raw in paths:
        root = Path(raw)
        if root.is_file():
            candidates = [root]
        elif root.is_dir():
            candidates = []
            for folder, dirs, names in os.walk(root):
                dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
                candidates += [Path(folder) / n for n in sorted(names)]
        else:
            sys.exit(f"ste_check: {raw} does not exist")
        for path in candidates:
            if path.suffix.lower() in SUFFIXES and not excluded(display(path), patterns):
                files.append(path)
    return files


def display(path: Path) -> str:
    try:
        return path.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def report(finding: Finding, style: str) -> None:
    message = f"{finding.code}: {finding.message}"
    if style == "github" or (style == "auto" and os.environ.get("GITHUB_ACTIONS") == "true"):
        print(f"::{finding.level} file={finding.path},line={finding.line}::{message}")
    else:
        print(f"{finding.path}:{finding.line}: {finding.level}: {message}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check documents against the QDT STE writing rules.")
    parser.add_argument("paths", nargs="+", help="files or folders to check")
    parser.add_argument("--strict", action="store_true", help="fail on warnings too")
    parser.add_argument("--config", help="settings file (default: .ste.toml, if it exists)")
    parser.add_argument("--no-config", action="store_true", help="do not read a settings file")
    parser.add_argument("--format", choices=["auto", "github", "plain"], default="auto",
                        help="github: workflow annotations; plain: path:line lines; auto: github in GitHub Actions")
    args = parser.parse_args(argv)

    excludes, names = load_config(args.config, not args.no_config)
    files = find_files(args.paths, DEFAULT_EXCLUDES + excludes)
    errors = warnings = 0
    for path in files:
        source = path.read_text(encoding="utf-8", errors="replace")
        blocks = html_blocks(source) if path.suffix.lower() in (".html", ".htm") else markdown_blocks(source)
        for block in blocks:
            for finding in check_block(block, display(path), names):
                report(finding, args.format)
                if finding.level == "error":
                    errors += 1
                else:
                    warnings += 1
    print(f"STE check: {len(files)} files, {errors} errors, {warnings} warnings.")
    return 1 if errors or (args.strict and warnings) else 0


if __name__ == "__main__":
    sys.exit(main())
