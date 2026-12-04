#!/usr/bin/env python3
"""Search the exercise types Strava publishes in its upload documentation.

Usage: exercises.py [term ...]   every term must appear in the identifier; no term lists all.
Output: one "Category<TAB>IDENTIFIER" line per match. Standard library and curl.
"""
import html
import re
import subprocess
import sys

URL = "https://developers.strava.com/docs/uploads/"


def load():
    # curl uses the system certificates, which some Python installs don't
    page = subprocess.run(["curl", "-fsSL", "--max-time", "30", URL], capture_output=True, text=True, check=True).stdout
    start = [m.start() for m in re.finditer("Supported Exercises", page)]
    if not start:
        sys.exit(f"the exercise list is no longer on {URL}")
    text = html.unescape(re.sub(r"<[^>]+>", "\n", page[start[-1]:]))
    found, category = [], None
    for line in (line.strip() for line in text.split("\n")):
        if re.fullmatch(r"[A-Z][A-Za-z ]+:", line):
            category = line[:-1]
        elif category and re.fullmatch(r"[A-Z0-9_]+(, *[A-Z0-9_]+)*,?", line):
            found += [(category, name.strip()) for name in line.split(",") if name.strip()]
    if not found:
        sys.exit(f"could not read the exercise list on {URL}")
    return found


if __name__ == "__main__":
    terms = [term.upper().replace(" ", "_") for term in sys.argv[1:]]
    for category, name in load():
        if all(term in name for term in terms):
            print(f"{category}\t{name}")
