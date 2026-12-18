#!/usr/bin/env python3
"""Rebuild the example system maps, or check that the committed ones are what the engine draws today.

    python3 tools/build_examples.py                    rebuild all three in place, with the browser check and a screenshot
    python3 tools/build_examples.py --no-screenshot    the same without rewriting preview.png
    python3 tools/build_examples.py --check            rebuild into a scratch copy and compare with the committed files

--check changes nothing in the repository. It fails when a committed page, picture or Mermaid file differs
from a fresh build, which means the engine changed and the examples were not rebuilt (or that the engine
draws differently on this operating system or Python version, which would be a defect).
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "skills", "system-design", "scripts"))
from atlaslib import page  # noqa: E402

# (folder that holds everything the map reads, model inside it)
EXAMPLES = [
    ("examples/acme-booking/docs/architecture/acme-booking", "atlas/system.atlas.json"),
    ("examples/trailbook/docs/architecture/trailbook", "atlas/system.atlas.json"),
    ("docs/how-it-works", "atlas/system.atlas.json"),
]
NOT_COMPARED = {"preview.png"}  # a browser screenshot: depends on the browser that took it


def _utf8_console() -> None:
    """Print UTF-8 everywhere: piped output on Windows otherwise uses a legacy code page and fails on some characters."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def _bytes(path: str):
    try:
        with open(path, "rb") as fh:
            return fh.read()
    except OSError:
        return None


def check() -> list:
    problems = []
    for folder, model in EXAMPLES:
        source = os.path.join(ROOT, *folder.split("/"))
        with tempfile.TemporaryDirectory() as tmp:
            copy = os.path.join(tmp, "example")
            shutil.copytree(source, copy)
            report = page.build(os.path.join(copy, *model.split("/")), browser=False)
            problems += [f"{folder}: {error}" for error in report["errors"]]
            atlas = os.path.dirname(model)
            for name in report["files"]:
                if name in NOT_COMPARED:
                    continue
                fresh, committed = _bytes(os.path.join(copy, atlas, name)), _bytes(os.path.join(source, atlas, name))
                if committed is None:
                    problems.append(f"{folder}/{atlas}/{name}: not in the repository")
                elif fresh != committed:
                    where = next((i for i, (a, b) in enumerate(zip(fresh, committed)) if a != b), min(len(fresh), len(committed)))
                    crlf = " (the committed file has Windows line endings: check .gitattributes)" if b"\r\n" in committed else ""
                    problems.append(f"{folder}/{atlas}/{name}: differs from a fresh build at byte {where}{crlf}")
    return problems


def rebuild(screenshot: bool) -> list:
    problems = []
    for folder, model in EXAMPLES:
        path = os.path.join(ROOT, *folder.split("/"), *model.split("/"))
        report = page.build(path, screenshot=screenshot)
        gates = ", ".join(f"{gate} {state}" for gate, state in report["gates"].items())
        print(f"{folder}: {gates}" + (f"  ({report['browser_detail']})" if report.get("browser_detail") else ""))
        problems += [f"{folder}: {error}" for error in report["errors"]]
        if report["gates"].get("browser") == "skipped":
            print(f"  note: the browser check did not run: {report.get('browser_detail', '')}")
    return problems


def main() -> int:
    _utf8_console()
    ap = argparse.ArgumentParser(description="Rebuild the example system maps or check that they are current.")
    ap.add_argument("--check", action="store_true", help="compare a fresh build with the committed files; change nothing")
    ap.add_argument("--no-screenshot", action="store_true", help="do not rewrite preview.png")
    ap.add_argument("--require-browser", action="store_true", help="fail if the headless-browser check could not run")
    args = ap.parse_args()
    if args.check:
        problems = check()
        for problem in problems:
            print("  " + problem)
        print(f"{len(EXAMPLES)} example(s) checked, {len(problems)} difference(s)" +
              ("" if not problems else ". Rebuild with: python3 tools/build_examples.py"))
        return 1 if problems else 0
    problems = rebuild(not args.no_screenshot)
    if args.require_browser:
        for folder, model in EXAMPLES:
            report = os.path.join(ROOT, *folder.split("/"), os.path.dirname(model), "atlas-report.json")
            if b'"browser": "pass"' not in (_bytes(report) or b""):
                problems.append(f"{folder}: the browser check did not pass on this machine")
    for problem in problems:
        print("  ERROR " + problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
