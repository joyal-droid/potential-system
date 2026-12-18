#!/usr/bin/env python3
"""Keep a project's decision records: create, list and check them.

    decisions.py new "Keep each customer's data in its own schema" [--dir docs/decisions] [--date YYYY-MM-DD]
    decisions.py quick "Use the built-in date picker" --why "no extra dependency" --undo "swap the component"
    decisions.py index [--dir docs/decisions]
    decisions.py check [--dir docs/decisions] [--root .] [--today YYYY-MM-DD] [--claims auto|error|warn|off] [--json]

A record is a file named NNNN-short-title.md (references/major-decisions.md says what goes in it).
README.md in the same folder is the index: a table of the records, kept between two markers, and
a table of quick calls. `check` verifies the structure of every record, that the index is current,
and, through check_evidence.py, that every fact in a record is tied to evidence that exists.

Also reads records made by `scaffold.py adr`. Standard library only.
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
TEMPLATE = os.path.join(HERE, "..", "assets", "decision-record-template.md")
RECORD = re.compile(r"^(\d{4})-(.+)\.md$")
START, END = "<!-- decisions:index:start -->", "<!-- decisions:index:end -->"
STATUSES = ("proposed", "accepted", "deprecated", "superseded")
SECTIONS = (("Context",), ("Options", "Options considered"), ("Decision",), ("Consequences",), ("What would change this", "Revisit when"))
QUICK_HEAD = "## Quick calls"
QUICK_TEXT = [QUICK_HEAD, "", "Choices that are easy to undo, one line each.", "", "| What | Why | How to undo |", "|---|---|---|"]


def _utf8_console() -> None:
    """Print UTF-8 everywhere: piped output on Windows otherwise uses a legacy code page and fails on some characters."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def _read(path: str) -> str:
    with open(path, encoding="utf-8", newline="") as fh:
        return fh.read()


def _write(path: str, text: str, like: str = "") -> None:
    """Write text with the line endings of `like` (the file's previous content), or LF for a new file."""
    ending = "\r\n" if "\r\n" in like else "\n"
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text.replace("\r\n", "\n").replace("\n", ending))


def slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", re.sub(r"['\u2019]", "", title.lower())).strip("-")
    if len(slug) > 60:  # cut at a word, not in the middle of one
        slug = slug[:61].rsplit("-", 1)[0]
    return slug.rstrip("-") or "decision"


def records(folder: str) -> list:
    """[(number, file name)] in order."""
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return []
    return [(int(m.group(1)), name) for name in names if (m := RECORD.match(name))]


def describe(path: str) -> dict:
    text = _read(path).replace("\r\n", "\n")
    title = next((re.sub(r"^#\s+", "", line).strip() for line in text.split("\n") if line.startswith("# ")), "")
    title = re.sub(r"^(?:ADR-)?\d+[.:]\s*", "", title)
    match = re.search(r"^(?:[-*]\s*)?\**Status\**\s*:\s*(.+)$", text, re.M | re.I)
    status = match.group(1).strip() if match else ""
    if not status:
        match = re.search(r"^##\s+Status\s*\n+([^\n#]+)", text, re.M | re.I)
        status = match.group(1).strip() if match else ""
    return {"title": title, "status": status, "text": text}


def section(text: str, names: tuple):
    for name in names:
        match = re.search(rf"^##\s+{re.escape(name)}\s*$(.*?)(?=^##\s|\Z)", text, re.M | re.S | re.I)
        if match:
            return re.sub(r"<!--.*?-->", "", match.group(1), flags=re.S)
    return None


def index_block(folder: str) -> list:
    lines = [START, "| # | Decision | Status |", "|---|---|---|"]
    for number, name in records(folder):
        info = describe(os.path.join(folder, name))
        lines.append(f"| [{number:04d}]({name}) | {info['title'].replace('|', '/')} | {info['status'] or 'not stated'} |")
    return lines + [END]


def write_index(folder: str) -> str:
    path = os.path.join(folder, "README.md")
    old = _read(path) if os.path.exists(path) else ""
    block = "\n".join(index_block(folder))
    flat = old.replace("\r\n", "\n")
    if START in flat and END in flat:
        new = flat[:flat.index(START)] + block + flat[flat.index(END) + len(END):]
    elif flat.strip():
        new = flat.rstrip("\n") + "\n\n" + block + "\n"
    else:
        new = "# Decisions\n\nMajor decisions have a record each. See the newest first when you are new here.\n\n" + block + "\n\n" + "\n".join(QUICK_TEXT) + "\n"
    _write(path, new, old)
    return path


def cmd_new(args) -> int:
    title = " ".join(args.title.split())
    if not title:
        print("decisions.py: give the decision a title", file=sys.stderr)
        return 2
    os.makedirs(args.dir, exist_ok=True)
    number = max([n for n, _ in records(args.dir)] or [0]) + 1
    name = f"{number:04d}-{slugify(title)}.md"
    date = args.date or datetime.date.today().isoformat()
    text = _read(args.template or TEMPLATE).replace("{{NUMBER}}", f"{number:04d}").replace("{{TITLE}}", title).replace("{{DATE}}", date)
    _write(os.path.join(args.dir, name), text)
    write_index(args.dir)
    print(os.path.join(args.dir, name).replace(os.sep, "/"))
    return 0


def cmd_quick(args) -> int:
    os.makedirs(args.dir, exist_ok=True)
    path = write_index(args.dir)
    old = _read(path)
    lines = old.replace("\r\n", "\n").rstrip("\n").split("\n")
    if QUICK_HEAD not in lines:
        lines += [""] + QUICK_TEXT
    cell = lambda value: " ".join(value.split()).replace("|", "/")
    start = lines.index(QUICK_HEAD)
    last = max(i for i in range(start, len(lines)) if lines[i].startswith("|") and all(not l.startswith("## ") for l in lines[start + 1:i]))
    lines.insert(last + 1, f"| {cell(args.what)} | {cell(args.why)} | {cell(args.undo)} |")
    _write(path, "\n".join(lines) + "\n", old)
    print(path.replace(os.sep, "/"))
    return 0


def cmd_index(args) -> int:
    if not os.path.isdir(args.dir):
        print(f"decisions.py: {args.dir} does not exist", file=sys.stderr)
        return 2
    print(write_index(args.dir).replace(os.sep, "/"))
    return 0


def check_record(folder: str, number: int, name: str, numbers: set) -> list:
    info = describe(os.path.join(folder, name))
    text, problems = info["text"], []
    status = info["status"].lower()
    word = status.split()[0] if status else ""
    if word not in STATUSES:
        problems.append(("error", f"status is '{info['status'] or 'missing'}': use one of {', '.join(STATUSES)}"))
    if word == "superseded":
        target = re.search(r"(\d{4})", status)
        if not target or int(target.group(1)) not in numbers or int(target.group(1)) == number:
            problems.append(("error", "a superseded record must name the record that replaces it, for example 'superseded by 0007'"))
    if "GUIDE:" in text or "{{" in text:
        problems.append(("error", "template guidance or placeholders are still in the record"))
    for names in SECTIONS:
        body = section(text, names)
        if body is None:
            problems.append(("error", f"missing the section '## {names[0]}'"))
        elif not body.strip() and not (names[0] == "Consequences" and word == "proposed"):
            problems.append(("error", f"the section '## {names[0]}' is empty"))
    options = section(text, SECTIONS[1]) or ""
    table_rows = [l for l in options.split("\n") if l.strip().startswith("|")][2:]
    count = max(len(re.findall(r"^###\s+\S", options, re.M)), len(table_rows), len(re.findall(r"^\s*(?:[-*]|\d+[.)])\s+\S", options, re.M)))
    if count < 2:
        problems.append(("error", "fewer than two options: a decision needs real alternatives, and doing nothing is one"))
    decision = (section(text, SECTIONS[2]) or "").strip()
    if word == "accepted" and not re.match(r"we will\b", decision, re.I):
        problems.append(("warning", "the decision should be a full sentence starting 'We will'"))
    if word == "accepted" and re.match(r"not decided yet", decision, re.I):
        problems.append(("error", "the status is accepted and the decision still says 'Not decided yet'"))
    return problems


def cmd_check(args) -> int:
    found = records(args.dir)
    numbers = {n for n, _ in found}
    try:
        today = datetime.date.fromisoformat(args.today) if args.today else None
    except ValueError:
        print("decisions.py: --today must be YYYY-MM-DD", file=sys.stderr)
        return 2
    report, errors, warnings = [], 0, 0
    for number, name in found:
        path = os.path.join(args.dir, name)
        findings = [{"level": level, "message": message, "line": 0} for level, message in check_record(args.dir, number, name, numbers)]
        evidence = check_evidence.check(path, args.root, None, today, claims=args.claims)
        findings += [{"level": f["level"], "message": f["message"], "line": f["line"]} for f in evidence["findings"]]
        errors += sum(1 for f in findings if f["level"] == "error")
        warnings += sum(1 for f in findings if f["level"] == "warning")
        report.append({"record": name, "findings": findings})
    index_path = os.path.join(args.dir, "README.md")
    current = _read(index_path).replace("\r\n", "\n") if os.path.exists(index_path) else ""
    if found and "\n".join(index_block(args.dir)) not in current:
        level = "error" if current else "warning"  # a folder that never had an index only gets a reminder
        errors, warnings = errors + (level == "error"), warnings + (level == "warning")
        message = "the index is out of date" if current else "there is no index"
        report.append({"record": "README.md", "findings": [{"level": level, "message": f"{message}: run 'decisions.py index'", "line": 0}]})
    if args.json:
        print(json.dumps({"records": report, "errors": errors, "warnings": warnings}, indent=2))
    else:
        for item in report:
            for f in item["findings"]:
                print(f"{item['record']}: {f['level'].upper()}" + (f" line {f['line']}:" if f["line"] else ":") + f" {f['message']}")
        print(f"{len(found)} record(s), {errors} error(s), {warnings} warning(s)")
    return 1 if errors else 0


def main(argv=None) -> int:
    _utf8_console()
    ap = argparse.ArgumentParser(description="Create, list and check decision records.")
    sub = ap.add_subparsers(dest="command", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--dir", default=os.path.join("docs", "decisions"), help="the folder that holds the records (default: docs/decisions)")
    new = sub.add_parser("new", parents=[common], help="start the next numbered record")
    new.add_argument("title")
    new.add_argument("--date", help="the date to write in the record (default: today)")
    new.add_argument("--template", help="use another template file")
    quick = sub.add_parser("quick", parents=[common], help="note a choice that is easy to undo")
    quick.add_argument("what")
    quick.add_argument("--why", required=True)
    quick.add_argument("--undo", required=True, help="how to reverse it")
    sub.add_parser("index", parents=[common], help="rebuild the table of records in README.md")
    check = sub.add_parser("check", parents=[common], help="verify every record")
    check.add_argument("--root", help="the project folder that cited paths are relative to")
    check.add_argument("--today", help="treat this date (YYYY-MM-DD) as today")
    check.add_argument("--claims", choices=["auto", "error", "warn", "off"], default="auto", help="how to treat a figure with no confirmed basis (use 'warn' for records written before this rule)")
    check.add_argument("--json", action="store_true")
    args = ap.parse_args(sys.argv[1:] if argv is None else argv)
    return {"new": cmd_new, "quick": cmd_quick, "index": cmd_index, "check": cmd_check}[args.command](args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except UnicodeDecodeError as exc:  # say it plainly; a traceback helps nobody here
        sys.exit(f"{os.path.basename(__file__)}: a file it had to read is not UTF-8 text ({exc.reason}, byte {exc.start}). Save it as UTF-8 and run this again.")
    except OSError as exc:
        sys.exit(f"{os.path.basename(__file__)}: could not read or write {exc.filename or 'a file'}: {exc.strerror or exc}.")
