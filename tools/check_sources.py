#!/usr/bin/env python3
"""Fail when a rule in a sourced guide names no source.

    python3 tools/check_sources.py [--root DIR] [--json]

The ledger is skills/system-design/references/sources.md. In each guide listed in GUIDES,
every paragraph, list item and table row must carry a tag in square brackets: one or more
source IDs from the ledger, or one of the words mechanics, setting, example.

It also checks that every ledger entry says who published it, where it is, how much of it
was read and what it gives. Read-only. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

LEDGER = "skills/system-design/references/sources.md"
GUIDES = (
    "skills/system-design/references/grounding.md",
    "skills/system-design/references/major-decisions.md",
    "skills/system-design/references/desktop-and-games.md",
    "skills/system-design/references/provider-checks.md",
    "skills/product-shaping/references/product-method.md",
    "skills/project-memory/references/project-memory.md",
)
WORDS = ("mechanics", "setting", "example")
DEPTHS = ("Full", "Part", "Extracts")
ENTRY = re.compile(r"^### ([A-Z]\d+) (.+)$")
FIELD = re.compile(r"^- (By|Address|Read|Gives): ?(.*)$")
TAG = re.compile(r"\[([A-Za-z0-9, ]+)\](?!\()")
SOURCE_ID = re.compile(r"^[A-Z]\d+$")
ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
RULE_LINE = re.compile(r"^\|?\s*:?-{2,}")


def _utf8_console() -> None:
    """Print UTF-8 everywhere: piped output on Windows otherwise uses a legacy code page and fails on some characters."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def read_lines(path: str) -> list:
    with open(path, encoding="utf-8") as fh:
        return fh.read().splitlines()


def read_ledger(path: str):
    """Return ({id: {title, By, Address, Read, Gives, line}}, problems)."""
    entries, problems, current = {}, [], None
    for number, line in enumerate(read_lines(path), 1):
        match = ENTRY.match(line)
        if match:
            current = match.group(1)
            if current in entries:
                problems.append((number, f"{current} is defined twice"))
            entries[current] = {"title": match.group(2).strip(), "line": number}
            continue
        if line.startswith("#"):
            current = None
            continue
        field = FIELD.match(line)
        if field and current:
            entries[current][field.group(1)] = field.group(2).strip()
    for key, entry in entries.items():
        for name in ("By", "Address", "Read", "Gives"):
            if not entry.get(name):
                problems.append((entry["line"], f"{key} has no '{name}' line"))
        address = entry.get("Address", "")
        if address and not address.startswith(("https://", "none")):
            problems.append((entry["line"], f"{key}: the address should start with https:// (or say 'none' and why)"))
        if entry.get("Read") and not entry["Read"].startswith(DEPTHS):
            problems.append((entry["line"], f"{key}: 'Read' should start with one of {', '.join(DEPTHS)}"))
    return entries, problems


def blocks(lines: list):
    """Yield (first line number, text) for every paragraph, list item and table row that states something."""
    fence, skipping, table_row, buffer, start = None, False, 0, [], 0

    def flush():
        nonlocal buffer, start
        if buffer:
            yield start, " ".join(buffer)
        buffer, start = [], 0

    for number, raw in enumerate(lines, 1):
        stripped = raw.strip()
        if fence:
            if stripped.startswith(fence):
                fence = None
            continue
        if stripped.startswith(("```", "~~~")):
            yield from flush()
            fence = stripped[:3]
            continue
        if stripped.startswith("#"):
            yield from flush()
            skipping = stripped.lstrip("#").strip().lower() == "contents"
            table_row = 0
            continue
        if skipping:
            continue
        if not stripped or stripped.startswith("<!--"):
            yield from flush()
            table_row = 0
            continue
        if stripped.startswith("|"):
            yield from flush()
            table_row += 1
            if table_row > 2 or (table_row == 2 and not RULE_LINE.match(stripped)):
                yield number, stripped
            continue
        table_row = 0
        if ITEM.match(raw):
            yield from flush()
        if not buffer:
            start = number
        buffer.append(stripped)
    yield from flush()


def check_guide(path: str, entries: dict):
    """Return (rules, problems, used ids, rules resting only on extracts)."""
    rules, problems, used, thin = 0, [], set(), []
    for number, text in blocks(read_lines(path)):
        rules += 1
        plain = re.sub(r"`[^`]*`", " ", text)
        valid, cited = False, []
        for group in TAG.findall(plain):
            tokens = [t.strip() for t in group.split(",") if t.strip()]
            if not tokens:
                continue
            unknown = [t for t in tokens if SOURCE_ID.match(t) and t not in entries]
            if unknown:
                problems.append((number, f"cites {', '.join(unknown)}, which the ledger does not define"))
            if all(t in entries or t in WORDS for t in tokens):
                valid = True
                cited += [t for t in tokens if t in entries]
        if not valid:
            problems.append((number, "names no source: " + text[:70]))
        used.update(cited)
        if cited and all(entries[c].get("Read", "").startswith("Extracts") for c in cited):
            thin.append(number)
    return rules, problems, used, thin


def main() -> int:
    _utf8_console()
    parser = argparse.ArgumentParser(description="Fail when a rule in a sourced guide names no source.")
    parser.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    ledger = os.path.join(args.root, *LEDGER.split("/"))
    entries, ledger_problems = read_ledger(ledger)
    report = {"sources": len(entries), "guides": [], "problems": [], "unused": []}
    for number, message in ledger_problems:
        report["problems"].append({"file": LEDGER, "line": number, "message": message})
    used = set()
    for guide in GUIDES:
        path = os.path.join(args.root, *guide.split("/"))
        if not os.path.exists(path):
            report["problems"].append({"file": guide, "line": 0, "message": "the guide is missing"})
            continue
        rules, problems, cited, thin = check_guide(path, entries)
        used |= cited
        report["guides"].append({"file": guide, "rules": rules, "extracts_only": thin})
        for number, message in problems:
            report["problems"].append({"file": guide, "line": number, "message": message})
    report["unused"] = sorted(set(entries) - used, key=lambda k: (k[0], int(k[1:])))

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for guide in report["guides"]:
            note = f", {len(guide['extracts_only'])} resting only on sources read as extracts" if guide["extracts_only"] else ""
            print(f"{guide['file']}: {guide['rules']} rules{note}")
        for problem in report["problems"]:
            print(f"PROBLEM {problem['file']}:{problem['line']}: {problem['message']}")
        if report["unused"]:
            print("in the ledger but cited by no rule: " + ", ".join(report["unused"]))
        total = sum(g["rules"] for g in report["guides"])
        print(f"{len(entries)} sources, {len(report['guides'])} guides, {total} rules, {len(report['problems'])} problems")
    return 1 if report["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
