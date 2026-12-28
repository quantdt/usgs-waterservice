"""Fail if any file contains the value of a secret environment variable.

Reads LEAK_PATHS (files or folders) and LEAK_ENV_NAMES (names of environment
variables that hold secrets), both separated by whitespace. Each value is
searched for as is and URL-encoded. Findings name the file and the variable,
never the value.
"""

import os
import sys
import urllib.parse
from pathlib import Path

MIN_LENGTH = 8  # shorter values would match by chance


def needles_for(value: str) -> set[bytes]:
    forms = {
        value,
        urllib.parse.quote(value, safe=""),
        urllib.parse.quote_plus(value),
    }
    return {form.encode() for form in forms}


def files_under(path: Path):
    if path.is_file():
        yield path
    elif path.is_dir():
        yield from (p for p in path.rglob("*") if p.is_file())


def main() -> int:
    names = os.environ.get("LEAK_ENV_NAMES", "").split()
    paths = [Path(p) for p in os.environ.get("LEAK_PATHS", "").split()]
    if not names or not paths:
        print("::error::leak-check needs both paths and env-names")
        return 1

    needles: dict[str, set[bytes]] = {}
    for name in names:
        value = os.environ.get(name, "")
        if not value:
            print(f"::warning::{name} is not set or empty, so it was not checked")
        elif len(value) < MIN_LENGTH:
            print(f"::warning::{name} is shorter than {MIN_LENGTH} characters, so it was not checked")
        else:
            needles[name] = needles_for(value)

    findings = 0
    checked = 0
    for root in paths:
        if not root.exists():
            print(f"::warning::{root} does not exist, so it was not checked")
            continue
        for file in files_under(root):
            checked += 1
            data = file.read_bytes()
            for name, forms in needles.items():
                if any(form in data for form in forms):
                    findings += 1
                    print(f"::error file={file}::{file} contains the value of {name}")

    print(f"Checked {checked} file(s) for {len(needles)} secret(s): {findings} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
