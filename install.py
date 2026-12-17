#!/usr/bin/env python3
"""Install the skills into a project, or for your user, by copying or linking the skill folders.

    python3 install.py                          into ./.claude/skills of the current directory
    python3 install.py --project ~/code/shop    into that project's .claude/skills
    python3 install.py --target agents          into .agents/skills (the cross-agent folder)
    python3 install.py --target all             into both
    python3 install.py --global                 into ~/.claude/skills (all your projects)
    python3 install.py --dir /some/skills/dir   into an explicit folder
    python3 install.py --link                   symlink instead of copying (updates follow this checkout)
    python3 install.py --only system-design,system-atlas
    python3 install.py --list                   show the skills and exit

Nothing else is installed or changed. An existing folder is replaced only when it is one of
these skills (it contains a SKILL.md with the same name); anything else is left alone.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.join(HERE, "skills")


def skill_names() -> list:
    return sorted(n for n in os.listdir(SKILLS) if os.path.isfile(os.path.join(SKILLS, n, "SKILL.md")))


def is_same_skill(folder: str, name: str) -> bool:
    path = os.path.join(folder, "SKILL.md")
    if not os.path.isfile(path):
        return False
    with open(path, encoding="utf-8") as fh:
        return bool(re.search(rf"^name:\s*{re.escape(name)}\s*$", fh.read(2000), re.M))


def install(name: str, dest_root: str, link: bool) -> str:
    source, dest = os.path.join(SKILLS, name), os.path.join(dest_root, name)
    if os.path.islink(dest):
        os.unlink(dest)
    elif os.path.isdir(dest):
        if not is_same_skill(dest, name):
            return f"skipped {name}: {dest} exists and is not this skill"
        shutil.rmtree(dest)
    elif os.path.exists(dest):
        return f"skipped {name}: {dest} exists and is not a folder"
    os.makedirs(dest_root, exist_ok=True)
    if link:
        os.symlink(source, dest, target_is_directory=True)
    else:
        shutil.copytree(source, dest, ignore=shutil.ignore_patterns("evals", "__pycache__", "*.pyc", ".DS_Store"))
    return f"installed {name} -> {dest}"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Install the system design skills.")
    ap.add_argument("--project", default=os.getcwd(), help="project folder (default: the current directory)")
    ap.add_argument("--target", choices=["claude", "agents", "all"], default="claude")
    ap.add_argument("--dir", help="install into this skills folder instead")
    ap.add_argument("--global", dest="glob", action="store_true", help="install into ~/.claude/skills")
    ap.add_argument("--link", action="store_true", help="symlink instead of copying")
    ap.add_argument("--only", help="comma-separated skill names")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args(sys.argv[1:] if argv is None else argv)
    names = skill_names()
    if args.list:
        print("\n".join(names))
        return 0
    if args.only:
        wanted = [n.strip() for n in args.only.split(",") if n.strip()]
        unknown = [n for n in wanted if n not in names]
        if unknown:
            print(f"install.py: unknown skill(s): {', '.join(unknown)}. Available: {', '.join(names)}", file=sys.stderr)
            return 2
        names = wanted
    if args.dir:
        roots = [os.path.abspath(os.path.expanduser(args.dir))]
    elif args.glob:
        roots = [os.path.join(os.path.expanduser("~"), ".claude", "skills")]
    else:
        project = os.path.abspath(os.path.expanduser(args.project))
        if not os.path.isdir(project):
            print(f"install.py: {project} is not a folder", file=sys.stderr)
            return 2
        folders = {"claude": [".claude"], "agents": [".agents"], "all": [".claude", ".agents"]}[args.target]
        roots = [os.path.join(project, f, "skills") for f in folders]
    for root in roots:
        for name in names:
            print(install(name, root, args.link))
    print("Done. Ask your coding agent to design, map, explain or check a system.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
