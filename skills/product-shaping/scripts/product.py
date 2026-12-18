#!/usr/bin/env python3
"""Start and check the product brief: what is being built first, and what is not.

    product.py init --name "Loaf" [--dir docs/product] [--date YYYY-MM-DD]
    product.py check [--dir docs/product] [--root .] [--today YYYY-MM-DD] [--json]

`init` writes PRODUCT.md from assets/product-brief-template.md and never overwrites one.
`check` verifies that every section is filled, that each item cut has an event that would
bring it back, that each assumption has a kind, a cheap test and a pass mark, and, through
check_evidence.py, that every fact is tied to evidence that exists. Standard library only.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys

sys.dont_write_bytecode = True  # leave no __pycache__ folder in the project this skill is installed in
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_evidence  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "..", "assets", "product-brief-template.md")
SECTIONS = ("The customer", "The problem", "What they do today", "The first version", "Not now", "Time we are willing to spend",
            "What success looks like", "Decisions this forces", "What we know", "What we are assuming")
PARTS = ("The one journey", "Must have")
KINDS = ("desirability", "viability", "feasibility", "usability", "ethical")


def _utf8_console() -> None:
    """Print UTF-8 everywhere: piped output on Windows otherwise uses a legacy code page and fails on some characters."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def section(text: str, name: str, level: int = 2):
    marks = "#" * level
    match = re.search(rf"^{marks}\s+{re.escape(name)}\s*$(.*?)(?=^#{{1,{level}}}\s|\Z)", text, re.M | re.S | re.I)
    return re.sub(r"<!--.*?-->", "", match.group(1), flags=re.S) if match else None


def table_rows(body: str) -> list:
    """The cells of each body row of the first table in `body`, plus the header cells in lower case."""
    lines = [l.strip() for l in body.split("\n") if l.strip().startswith("|")]
    if len(lines) < 2:
        return [], []
    cells = lambda line: [c.strip() for c in line.strip("|").split("|")]
    return [c.lower() for c in cells(lines[0])], [cells(l) for l in lines[2:] if any(cells(l))]


def cmd_init(args) -> int:
    path = os.path.join(args.dir, "PRODUCT.md")
    if os.path.exists(path):
        print(f"product.py: {path} already exists; edit it instead", file=sys.stderr)
        return 2
    name = " ".join(args.name.split())
    if not name:
        print("product.py: give the product a name", file=sys.stderr)
        return 2
    os.makedirs(args.dir, exist_ok=True)
    with open(TEMPLATE, encoding="utf-8") as fh:
        text = fh.read()
    text = text.replace("{{NAME}}", name).replace("{{DATE}}", args.date or datetime.date.today().isoformat())
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    print(path.replace(os.sep, "/"))
    return 0


def check_brief(text: str) -> list:
    problems = []
    if "GUIDE:" in text or "{{" in text:
        problems.append(("error", "template guidance or placeholders are still in the brief"))
    for name in SECTIONS:
        body = section(text, name)
        if body is None:
            problems.append(("error", f"missing the section '## {name}'"))
        elif not body.strip():
            problems.append(("error", f"the section '## {name}' is empty"))
    for name in PARTS:
        body = section(text, name, 3)
        if body is None or not body.strip():
            problems.append(("error", f"'### {name}' is missing or empty"))
    journey = section(text, "The one journey", 3) or ""
    if journey.strip() and not re.search(r"^\s*\d+[.)]\s+\S", journey, re.M):
        problems.append(("error", "write the one journey as numbered steps, start to finish"))
    _, cut = table_rows(section(text, "Not now") or "")
    if not cut:
        problems.append(("error", "'Not now' lists nothing: a first version that cuts nothing has not been scoped"))
    for cells in cut:
        if len(cells) < 3 or not cells[2]:
            problems.append(("error", f"'{cells[0][:40]}' is cut with no event that would bring it back"))
    header, rows = table_rows(section(text, "What we are assuming") or "")
    kind_col = header.index("kind") if "kind" in header else None
    mark_col = next((i for i, h in enumerate(header) if h.startswith("pass mark")), None)
    if not rows:
        problems.append(("error", "no assumptions are listed: every product idea rests on some"))
    for cells in rows:
        label = cells[0] if cells else "a row"
        kind = cells[kind_col].lower() if kind_col is not None and kind_col < len(cells) else ""
        if kind not in KINDS:
            problems.append(("error", f"{label}: the kind should be one of {', '.join(KINDS)}"))
        if mark_col is None or mark_col >= len(cells) or not cells[mark_col]:
            problems.append(("error", f"{label}: set the pass mark before the test is run"))
    return problems


def cmd_check(args) -> int:
    path = os.path.join(args.dir, "PRODUCT.md")
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read().replace("\r\n", "\n")
        today = datetime.date.fromisoformat(args.today) if args.today else None
    except OSError as exc:
        print(f"product.py: {path}: {exc.strerror or exc}", file=sys.stderr)
        return 2
    except ValueError:
        print("product.py: --today must be YYYY-MM-DD", file=sys.stderr)
        return 2
    findings = [{"level": level, "message": message, "line": 0} for level, message in check_brief(text)]
    evidence = check_evidence.check(path, args.root, None, today, require_table=True)
    findings += [{"level": f["level"], "message": f["message"], "line": f["line"]} for f in evidence["findings"]]
    errors = sum(1 for f in findings if f["level"] == "error")
    warnings = sum(1 for f in findings if f["level"] == "warning")
    if args.json:
        print(json.dumps({"brief": path.replace(os.sep, "/"), "findings": findings, "errors": errors, "warnings": warnings}, indent=2))
    else:
        for f in findings:
            print(f"{f['level'].upper()}" + (f" line {f['line']}:" if f["line"] else ":") + f" {f['message']}")
        print(f"{check_evidence.summary(evidence)}")
        print(f"{errors} error(s), {warnings} warning(s)")
    return 1 if errors else 0


def main(argv=None) -> int:
    _utf8_console()
    ap = argparse.ArgumentParser(description="Start and check the product brief.")
    sub = ap.add_subparsers(dest="command", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--dir", default=os.path.join("docs", "product"), help="the folder that holds PRODUCT.md (default: docs/product)")
    init = sub.add_parser("init", parents=[common], help="write PRODUCT.md from the template")
    init.add_argument("--name", required=True)
    init.add_argument("--date", help="the date to write in the brief (default: today)")
    check = sub.add_parser("check", parents=[common], help="verify the brief")
    check.add_argument("--root", help="the project folder that cited paths are relative to")
    check.add_argument("--today", help="treat this date (YYYY-MM-DD) as today")
    check.add_argument("--json", action="store_true")
    args = ap.parse_args(sys.argv[1:] if argv is None else argv)
    return {"init": cmd_init, "check": cmd_check}[args.command](args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except UnicodeDecodeError as exc:  # say it plainly; a traceback helps nobody here
        sys.exit(f"{os.path.basename(__file__)}: a file it had to read is not UTF-8 text ({exc.reason}, byte {exc.start}). Save it as UTF-8 and run this again.")
    except OSError as exc:
        sys.exit(f"{os.path.basename(__file__)}: could not read or write {exc.filename or 'a file'}: {exc.strerror or exc}.")
