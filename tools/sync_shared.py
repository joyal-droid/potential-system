#!/usr/bin/env python3
"""Copy the shared files from the system-design skill into the companion skills.

    tools/sync_shared.py            copy
    tools/sync_shared.py --check    report differences and exit 1 if any (used in CI)

Each skill must work when installed alone, so shared references, scripts and assets are
real copies. tools/shared-manifest.json says which. Edit the originals only.
"""
from __future__ import annotations

import filecmp
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {"__pycache__"}


def pairs(manifest: dict):
    source = os.path.join(ROOT, manifest["source"])
    for target, groups in manifest["targets"].items():
        for group, names in groups.items():
            for name in names:
                src = os.path.join(source, group, name.rstrip("/"))
                dst = os.path.join(ROOT, "skills", target, group, name.rstrip("/"))
                yield src, dst, name.endswith("/")


def tree_files(folder: str):
    for base, dirs, files in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if d not in SKIP)
        for name in sorted(files):
            if not name.endswith(".pyc"):
                yield os.path.relpath(os.path.join(base, name), folder)


def _utf8_console() -> None:
    """Print UTF-8 everywhere: piped output on Windows otherwise uses a legacy code page and fails on some characters."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def main() -> int:
    _utf8_console()
    check = "--check" in sys.argv[1:]
    with open(os.path.join(ROOT, "tools", "shared-manifest.json"), encoding="utf-8") as fh:
        manifest = json.load(fh)
    problems, copied = [], 0
    for src, dst, is_dir in pairs(manifest):
        if not os.path.exists(src):
            problems.append(f"missing original: {os.path.relpath(src, ROOT)}")
            continue
        wanted = [(os.path.join(src, rel), os.path.join(dst, rel)) for rel in tree_files(src)] if is_dir else [(src, dst)]
        if is_dir and os.path.isdir(dst):
            extra = set(tree_files(dst)) - set(tree_files(src))
            for rel in sorted(extra):
                if check:
                    problems.append(f"stale copy: {os.path.relpath(os.path.join(dst, rel), ROOT)}")
                else:
                    os.remove(os.path.join(dst, rel))
        for a, b in wanted:
            same = os.path.exists(b) and filecmp.cmp(a, b, shallow=False)
            if same:
                continue
            if check:
                problems.append(f"out of date: {os.path.relpath(b, ROOT)}")
            else:
                os.makedirs(os.path.dirname(b), exist_ok=True)
                shutil.copy2(a, b)
                copied += 1
    if check:
        for line in problems:
            print(line)
        print("shared files are in sync" if not problems else f"{len(problems)} shared file(s) differ: run tools/sync_shared.py")
        return 1 if problems else 0
    for line in problems:
        print(line, file=sys.stderr)
    print(f"copied {copied} file(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
