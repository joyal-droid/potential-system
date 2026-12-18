#!/usr/bin/env python3
"""Write the project's working agreement for coding agents into AGENTS.md.

    agent_guardrails.py [--design-dir docs/architecture/<slug>] [--name NAME] [--file AGENTS.md] [--print]

AGENTS.md is read by most coding agents (Claude Code, Cursor, Codex and others). This inserts
or refreshes one clearly marked block built from assets/agent-guardrails-template.md. With
--design-dir the block also points at the written design and its sizing profile; without it,
the block holds the rules that apply to any project (confirmed facts, decisions, providers).
Nothing outside the markers is touched. Standard library only.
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


def read_policy(profile_path: str) -> str:
    try:
        with open(profile_path, encoding="utf-8") as fh:
            value = json.load(fh).get("unverified_facts")
    except (OSError, ValueError, AttributeError):
        value = None
    return value if value in ("refuse", "label") else "refuse"


def build_block(template: str, info: dict, design_dir: str, profile_path: str, policy: str = "refuse") -> str:
    """Fill the template. `design_dir` may be empty: the parts that need a written design are then left out."""
    crit = info.get("criticality") if design_dir else None
    wanted = {"C1+": crit in ("C1", "C2"), "C2": crit == "C2", "DESIGN": bool(design_dir), "NODESIGN": not design_dir,
              "REFUSE": policy != "label", "LABEL": policy == "label"}
    out, keeping = [], True
    for line in template.splitlines():
        begin = re.match(r"\s*<!--\s*BEGIN:([A-Z0-9+]+)\s*-->\s*$", line)
        if begin:
            keeping = wanted.get(begin.group(1), False)
            continue
        if re.match(r"\s*<!--\s*END\s*-->\s*$", line):
            keeping = True
            continue
        if keeping:
            out.append(line)
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()
    profile = f"Load {info['load']} \u00b7 Criticality {info['criticality']} \u00b7 Team {info['team']}" if design_dir else ""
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
    ap.add_argument("--design-dir", default="", help="folder containing DESIGN.md, relative to the project root (leave out when there is no written design)")
    ap.add_argument("--name", help="the project's name (default: from the design, else the folder name)")
    ap.add_argument("--file", default="AGENTS.md", help="file to write (default: AGENTS.md in the current directory)")
    ap.add_argument("--print", action="store_true", dest="show", help="print the block instead of writing it")
    args = ap.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        info = read_design(args.design_dir) if args.design_dir else {"name": os.path.basename(os.path.abspath(os.path.dirname(args.file) or "."))}
        with open(TEMPLATE, encoding="utf-8") as fh:
            template = fh.read()
    except OSError as exc:
        print(f"agent_guardrails.py: {exc}", file=sys.stderr)
        return 2
    if args.name:
        info["name"] = args.name
    profile_path = os.path.join(os.path.dirname(os.path.normpath(args.design_dir)), "project-profile.json") if args.design_dir else os.path.join("docs", "architecture", "project-profile.json")
    policy = read_policy(profile_path)
    block = build_block(template, info, args.design_dir, profile_path, policy)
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
    print(json.dumps({"file": args.file, "action": action, "profile": info, "unverified_facts": policy}, indent=2))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except UnicodeDecodeError as exc:  # say it plainly; a traceback helps nobody here
        sys.exit(f"{os.path.basename(__file__)}: a file it had to read is not UTF-8 text ({exc.reason}, byte {exc.start}). Save it as UTF-8 and run this again.")
    except OSError as exc:
        sys.exit(f"{os.path.basename(__file__)}: could not read or write {exc.filename or 'a file'}: {exc.strerror or exc}.")
