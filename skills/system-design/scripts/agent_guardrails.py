#!/usr/bin/env python3
"""Write the project's working agreement for coding agents into AGENTS.md.

    agent_guardrails.py --design-dir docs/architecture/<slug> [--file AGENTS.md] [--print]

AGENTS.md is read by most coding agents (Claude Code, Cursor, Codex and others). This inserts
or refreshes one clearly marked block built from assets/agent-guardrails-template.md and the
design's sizing profile. Nothing outside the markers is touched. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(os.path.dirname(HERE), "assets", "agent-guardrails-template.md")
START, END = "<!-- system-design:guardrails:start -->", "<!-- system-design:guardrails:end -->"


def read_design(design_dir: str):
    path = os.path.join(design_dir, "DESIGN.md")
    with open(path, encoding="utf-8") as fh:
        head = fh.read(4000)
    name = re.search(r"^#\s+(.+?)(?::\s*System Design)?\s*$", head, re.M)
    load = re.search(r"\bLoad\s+(XL|S|M|L)\b", head)
    crit = re.search(r"\bCriticality\s+(C[0-2])\b", head)
    team = re.search(r"\bTeam\s+(T[0-2])\b", head)
    return {
        "name": name.group(1).strip() if name else os.path.basename(os.path.abspath(design_dir)),
        "load": load.group(1) if load else "M",
        "criticality": crit.group(1) if crit else "C1",
        "team": team.group(1) if team else "T0",
    }


def build_block(template: str, info: dict, design_dir: str, profile_path: str) -> str:
    out, keeping = [], True
    for line in template.splitlines():
        begin = re.match(r"\s*<!--\s*BEGIN:(C1\+|C2)\s*-->\s*$", line)
        if begin:
            keeping = info["criticality"] in (("C1", "C2") if begin.group(1) == "C1+" else ("C2",))
            continue
        if re.match(r"\s*<!--\s*END\s*-->\s*$", line):
            keeping = True
            continue
        if keeping:
            out.append(line)
    text = "\n".join(out).strip()
    profile = f"Load {info['load']} · Criticality {info['criticality']} · Team {info['team']}"
    for key, value in {"NAME": info["name"], "PROFILE": profile, "DESIGN_DIR": design_dir.replace(os.sep, "/").rstrip("/"),
                       "PROFILE_PATH": profile_path.replace(os.sep, "/")}.items():
        text = text.replace("{{" + key + "}}", value)
    return f"{START}\n{text}\n{END}"


def _utf8_console() -> None:
    """Print UTF-8 everywhere: piped output on Windows otherwise uses a legacy code page and fails on some characters."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def main(argv=None) -> int:
    _utf8_console()
    ap = argparse.ArgumentParser(description="Insert or refresh the coding-agent working agreement in AGENTS.md.")
    ap.add_argument("--design-dir", required=True, help="folder containing DESIGN.md, relative to the project root")
    ap.add_argument("--file", default="AGENTS.md", help="file to write (default: AGENTS.md in the current directory)")
    ap.add_argument("--print", action="store_true", dest="show", help="print the block instead of writing it")
    args = ap.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        info = read_design(args.design_dir)
        with open(TEMPLATE, encoding="utf-8") as fh:
            template = fh.read()
    except OSError as exc:
        print(f"agent_guardrails.py: {exc}", file=sys.stderr)
        return 2
    profile_path = os.path.join(os.path.dirname(os.path.normpath(args.design_dir)), "project-profile.json")
    block = build_block(template, info, args.design_dir, profile_path)
    if args.show:
        print(block)
        return 0
    existing, newline = "", "\n"
    if os.path.exists(args.file):
        with open(args.file, encoding="utf-8", newline="") as fh:
            raw = fh.read()
        newline = "\r\n" if "\r\n" in raw else "\n"  # the file keeps its own line endings
        existing = raw.replace("\r\n", "\n")
    if START in existing and END in existing:
        updated = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: block, existing, count=1, flags=re.S)
        action = "unchanged" if updated == existing else "updated"
    elif existing.strip():
        updated, action = existing.rstrip() + "\n\n" + block + "\n", "appended"
    else:
        updated, action = "# AGENTS.md\n\n" + block + "\n", "created"
    if action != "unchanged":
        with open(args.file, "w", encoding="utf-8", newline=newline) as fh:
            fh.write(updated)
    print(json.dumps({"file": args.file, "action": action, "profile": info}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
