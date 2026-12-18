#!/usr/bin/env python3
"""Build a plain-language glossary from the technical terms a design document actually uses.

    glossary.py docs/architecture/<slug>/DESIGN.md --write      # insert or refresh the glossary appendix
    glossary.py docs/architecture/<slug>/DESIGN.md --list       # show which terms were found
    glossary.py SOME.md --also OTHER.md                         # print a glossary table for any files

Terms and definitions come from assets/glossary.json. A sibling RUNBOOK.md is scanned as well,
so the one glossary in DESIGN.md covers both documents. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_GLOSSARY = os.path.join(os.path.dirname(HERE), "assets", "glossary.json")
START, END = "<!-- glossary:start -->", "<!-- glossary:end -->"
INTRO = "_Plain-language meanings of the technical terms used in this document and in the operating guide._"


def load_terms(path: str) -> list:
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    return data["terms"] if isinstance(data, dict) else data


def strip_noise(text: str) -> str:
    """Remove the existing glossary, code blocks, comments and link targets before matching."""
    text = re.sub(re.escape(START) + r".*?" + re.escape(END), " ", text, flags=re.S)
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.S)
    text = re.sub(r"\]\([^)]*\)", "]", text)
    return text


def find_terms(text: str, terms: list) -> list:
    found = []
    for entry in terms:
        count, best, best_n = 0, None, 0
        for alias in entry.get("aliases") or [entry["term"]]:
            flags = 0 if any(ch.isupper() for ch in alias) else re.I
            n = len(re.findall(r"(?<![\w-])" + re.escape(alias) + r"(?![\w-])", text, flags))
            count += n
            if n > best_n:
                best, best_n = alias, n
        if count:
            found.append((dict(entry, _seen=best), count))
    return sorted(found, key=lambda item: item[0]["term"].lower())


def render(found: list) -> str:
    lines = [START, INTRO, "", "| Term | In plain words |", "|---|---|"]
    for entry, _ in found:
        label = f"**{entry['term']}**"
        seen = entry.get("_seen")
        # When the document uses a different word for the idea, show that word so the reader can find the row.
        if seen and seen.lower().rstrip("s") not in entry["term"].lower():
            label += f' (here: "{seen}")'
        lines.append(f"| {label} | {entry['plain']} |")
    lines.append(END)
    return "\n".join(lines)


def insert(doc: str, block: str) -> str:
    if START in doc and END in doc:
        return re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: block, doc, count=1, flags=re.S)
    heading = re.search(r"^## .*glossary.*$", doc, flags=re.I | re.M)
    if heading:
        rest = doc[heading.end():]
        nxt = re.search(r"^## ", rest, flags=re.M)
        tail = rest[nxt.start():] if nxt else ""
        return doc[:heading.end()] + "\n\n" + block + "\n\n" + tail
    return doc.rstrip() + "\n\n## Appendix: Glossary\n\n" + block + "\n"


def _utf8_console() -> None:
    """Print UTF-8 everywhere: piped output on Windows otherwise uses a legacy code page and fails on some characters."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def main(argv=None) -> int:
    _utf8_console()
    ap = argparse.ArgumentParser(description="Generate a plain-language glossary for a design document.")
    ap.add_argument("doc", help="the design document (DESIGN.md)")
    ap.add_argument("--also", nargs="*", default=[], help="other files whose terms should be included")
    ap.add_argument("--glossary", default=DEFAULT_GLOSSARY, help="term bank (default: assets/glossary.json)")
    ap.add_argument("--write", action="store_true", help="write the glossary into the document")
    ap.add_argument("--list", action="store_true", help="list matched terms with counts")
    args = ap.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        with open(args.doc, encoding="utf-8", newline="") as fh:
            raw = fh.read()
        terms = load_terms(args.glossary)
    except (OSError, ValueError, KeyError) as exc:
        print(f"glossary.py: {exc}", file=sys.stderr)
        return 2
    newline = "\r\n" if "\r\n" in raw else "\n"  # the document keeps its own line endings when it is written back
    doc = raw.replace("\r\n", "\n")
    extra = list(args.also)
    sibling = os.path.join(os.path.dirname(os.path.abspath(args.doc)), "RUNBOOK.md")
    if os.path.exists(sibling) and os.path.abspath(sibling) != os.path.abspath(args.doc):
        extra.append(sibling)
    text = strip_noise(doc)
    for path in extra:
        try:
            with open(path, encoding="utf-8") as fh:
                text += "\n" + strip_noise(fh.read())
        except OSError as exc:
            print(f"glossary.py: skipping {path}: {exc}", file=sys.stderr)
    found = find_terms(text, terms)
    if args.list:
        for entry, count in found:
            print(f"{count:4d}  {entry['term']}")
    block = render(found)
    if args.write:
        with open(args.doc, "w", encoding="utf-8", newline=newline) as fh:
            fh.write(insert(doc, block))
        print(f"glossary.py: wrote {len(found)} term(s) to {args.doc}")
    elif not args.list:
        print(block)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except UnicodeDecodeError as exc:  # say it plainly; a traceback helps nobody here
        sys.exit(f"{os.path.basename(__file__)}: a file it had to read is not UTF-8 text ({exc.reason}, byte {exc.start}). Save it as UTF-8 and run this again.")
    except OSError as exc:
        sys.exit(f"{os.path.basename(__file__)}: could not read or write {exc.filename or 'a file'}: {exc.strerror or exc}.")
