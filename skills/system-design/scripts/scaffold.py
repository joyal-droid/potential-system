#!/usr/bin/env python3
"""Create the folder and file skeleton for a system design.

    scaffold.py init --name "Acme Booking" --load M --criticality C1 --team T0
    scaffold.py adr  --dir docs/architecture/acme-booking --title "Use PostgreSQL as the system of record"

`init` writes <root>/<slug>/DESIGN.md and RUNBOOK.md from the templates in assets/, keeping only
the sections that fit the doc depth (lean / standard / deep), plus design-inputs.json for
estimate.py, an empty adr/ folder, and <root>/project-profile.json. The system map lives in atlas/ (see atlas.py). `adr` adds the next numbered
decision record from assets/adr-template.md.

Standard library only. Prints a JSON summary of what was created.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(os.path.dirname(HERE), "assets")
LOADS = ["S", "M", "L", "XL"]
CRITICALITIES = ["C0", "C1", "C2"]
TEAMS = ["T0", "T1", "T2"]
DEPTHS = ["lean", "standard", "deep"]
BUDGETS = ["B0", "B1", "B2", "B3"]


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:60].strip("-") or "system"


def derive_depth(load: str, criticality: str) -> str:
    """Lean for small, ordinary systems; deep for large or critical ones."""
    if load == "S" and criticality in ("C0", "C1"):
        return "lean"
    if load in ("L", "XL") or (criticality == "C2" and load != "S"):
        return "deep"
    return "standard"


def _keep(block: str, depth: str) -> bool:
    if block == "lean":
        return depth == "lean"
    if block == "standard+":
        return depth in ("standard", "deep")
    if block == "deep":
        return depth == "deep"
    return True


def apply_depth(template: str, depth: str) -> str:
    out, keeping, in_block = [], True, False
    for line in template.splitlines():
        begin = re.match(r"\s*<!--\s*BEGIN:([a-z+]+)\s*-->\s*$", line)
        if begin:
            if in_block:
                raise ValueError("Nested BEGIN blocks in the template")
            in_block, keeping = True, _keep(begin.group(1), depth)
            continue
        if re.match(r"\s*<!--\s*END\s*-->\s*$", line):
            in_block, keeping = False, True
            continue
        if keeping:
            out.append(line)
    if in_block:
        raise ValueError("Unclosed BEGIN block in the template")
    return "\n".join(out) + "\n"


def renumber(text: str) -> str:
    """Renumber '## N. Title' and '### N.M Title' headings after sections were removed."""
    out, h2, h3, in_fence = [], 0, 0, False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        if not in_fence:
            m2 = re.match(r"^## \d+\.\s+(.*)$", line)
            m3 = re.match(r"^### \d+\.\d+\s*(.*)$", line)
            if m2:
                h2, h3 = h2 + 1, 0
                line = f"## {h2}. {m2.group(1)}"
            elif m3:
                h3 += 1
                line = f"### {h2}.{h3} {m3.group(1)}".rstrip()
        out.append(line)
    return "\n".join(out) + "\n"


def _read(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:  # the same bytes on every operating system
        fh.write(text)


def cmd_init(args) -> dict:
    slug = args.slug or slugify(args.name)
    depth = args.depth or derive_depth(args.load, args.criticality)
    date = args.date or _dt.date.today().isoformat()
    base = os.path.join(args.root, slug)
    doc_path = os.path.join(base, "DESIGN.md")
    if os.path.exists(doc_path) and not args.force:
        raise SystemExit(f"scaffold.py: {doc_path} already exists (use --force to overwrite, or pick another --slug)")
    template = _read(args.template or os.path.join(ASSETS, "design-doc-template.md"))
    text = renumber(apply_depth(template, depth))
    for key, value in {"NAME": args.name, "DATE": date, "LOAD": args.load, "CRITICALITY": args.criticality,
                       "TEAM": args.team, "DEPTH": depth, "SLUG": slug,
                       "BUDGET": args.budget or "not stated"}.items():
        text = text.replace("{{" + key + "}}", value)
    _write(doc_path, text)
    runbook_path = os.path.join(base, "RUNBOOK.md")
    if not os.path.exists(runbook_path) or args.force:
        runbook = apply_depth(_read(os.path.join(ASSETS, "runbook-template.md")), depth)
        runbook = renumber(runbook).replace("{{NAME}}", args.name).replace("{{DATE}}", date)
        _write(runbook_path, runbook)
    profile_path = os.path.join(args.root, "project-profile.json")
    profile = {}
    if os.path.exists(profile_path):
        try:
            profile = json.loads(_read(profile_path))
        except ValueError:
            profile = {}
    profile.setdefault("name", args.name)
    profile.setdefault("summary", "")
    profile["updated"] = date
    # The first design sets the project-wide profile; later designs (features, subsystems) keep their own.
    project = profile.setdefault("profile", {"load": args.load, "criticality": args.criticality, "team": args.team, "budget": None})
    if args.budget:
        project["budget"] = args.budget
    profile.setdefault("answers", {})
    rel_doc = doc_path.replace(os.sep, "/")
    designs = [d for d in profile.get("designs", []) if (d.get("path") if isinstance(d, dict) else d) != rel_doc]
    designs.append({"path": rel_doc, "load": args.load, "criticality": args.criticality, "team": args.team, "depth": depth})
    profile["designs"] = designs
    profile.setdefault("accepted_deviations", [])
    _write(profile_path, json.dumps(profile, indent=2) + "\n")
    inputs_path = os.path.join(base, "design-inputs.json")
    if not os.path.exists(inputs_path) or args.force:
        skeleton = {
            "_comment": "Inputs for scripts/estimate.py. Fill what you know; null means 'use the default'. Keys starting with _ are ignored.",
            "_profile": {"load": args.load, "criticality": args.criticality, "team": args.team, "budget": args.budget, "depth": depth},
            "name": slug,
            "dau": None,
            "reads_per_user_per_day": None,
            "writes_per_user_per_day": None,
            "peak_factor": None,
            "response_kb": None,
            "record_kb": None,
            "retention_years": None,
            "growth": {"yearly_multiplier": None, "years": None},
        }
        _write(inputs_path, json.dumps(skeleton, indent=2) + "\n")
    for sub in ("adr",):
        os.makedirs(os.path.join(base, sub), exist_ok=True)
    return {
        "dir": base, "design_doc": doc_path, "runbook": runbook_path, "project_profile": profile_path, "inputs": inputs_path, "adr_dir": os.path.join(base, "adr"),
        "atlas_dir": os.path.join(base, "atlas"),
        "slug": slug, "depth": depth, "profile": {"load": args.load, "criticality": args.criticality, "team": args.team},
    }


def cmd_adr(args) -> dict:
    adr_dir = os.path.join(args.dir, "adr")
    os.makedirs(adr_dir, exist_ok=True)
    numbers = [int(m.group(1)) for name in os.listdir(adr_dir) if (m := re.match(r"(\d{4})-", name))]
    number = (max(numbers) + 1) if numbers else 1
    name = f"{number:04d}-{slugify(args.title)}.md"
    path = os.path.join(adr_dir, name)
    text = _read(args.template or os.path.join(ASSETS, "adr-template.md"))
    for key, value in {"NUMBER": f"{number:04d}", "TITLE": args.title, "STATUS": args.status,
                       "DATE": args.date or _dt.date.today().isoformat()}.items():
        text = text.replace("{{" + key + "}}", value)
    _write(path, text)
    return {"adr": path, "number": number, "link": f"adr/{name}"}


def _utf8_console() -> None:
    """Print UTF-8 everywhere: piped output on Windows otherwise uses a legacy code page and fails on some characters."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def main(argv=None) -> int:
    _utf8_console()
    ap = argparse.ArgumentParser(description="Scaffold a system design folder or add an ADR.")
    sub = ap.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init", help="create DESIGN.md, RUNBOOK.md, design-inputs.json and adr/")
    init.add_argument("--name", required=True, help="system name as it should appear in the title")
    init.add_argument("--slug", help="folder name (default: derived from the name)")
    init.add_argument("--root", default=os.path.join("docs", "architecture"), help="parent folder (default: docs/architecture)")
    init.add_argument("--load", choices=LOADS, default="M", help="load tier from estimate.py")
    init.add_argument("--criticality", choices=CRITICALITIES, default="C1")
    init.add_argument("--team", choices=TEAMS, default="T0")
    init.add_argument("--budget", choices=BUDGETS, help="monthly running-budget band (B0 zero ... B3 scale)")
    init.add_argument("--depth", choices=DEPTHS, help="override the doc depth derived from load and criticality")
    init.add_argument("--date", help="ISO date for the header (default: today)")
    init.add_argument("--template", help="alternative design doc template")
    init.add_argument("--force", action="store_true", help="overwrite an existing DESIGN.md")
    adr = sub.add_parser("adr", help="add the next numbered architecture decision record")
    adr.add_argument("--dir", required=True, help="the design folder that contains DESIGN.md")
    adr.add_argument("--title", required=True)
    adr.add_argument("--status", default="Accepted", choices=["Proposed", "Accepted", "Superseded", "Rejected"])
    adr.add_argument("--date")
    adr.add_argument("--template", help="alternative ADR template")
    args = ap.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        result = cmd_init(args) if args.command == "init" else cmd_adr(args)
    except (OSError, ValueError) as exc:
        print(f"scaffold.py: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except UnicodeDecodeError as exc:  # say it plainly; a traceback helps nobody here
        sys.exit(f"{os.path.basename(__file__)}: a file it had to read is not UTF-8 text ({exc.reason}, byte {exc.start}). Save it as UTF-8 and run this again.")
    except OSError as exc:
        sys.exit(f"{os.path.basename(__file__)}: could not read or write {exc.filename or 'a file'}: {exc.strerror or exc}.")
