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
    python3 install.py --project ~/code/shop --connect --name Shop
                                                also give the project a memory that every agent loads:
                                                AGENTS.md, CLAUDE.md and a session-start command
                                                (the project-memory skill explains each)

On Windows, type `python` or `py` where these lines say `python3`. Windows creates links only in
Developer Mode or from an administrator prompt; without that, --link copies and says so.

Without --connect nothing else is installed or changed. An existing folder is replaced only when it is one of
these skills (it contains a SKILL.md with the same name); anything else is left alone, and the
exit code is 1 if any skill could not be installed.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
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


def install(name: str, dest_root: str, link: bool) -> tuple:
    """Install one skill and return (ok, message). Nothing that is not this skill is ever removed."""
    source, dest = os.path.join(SKILLS, name), os.path.join(dest_root, name)
    note = ""
    try:
        if os.path.islink(dest) or os.path.isdir(dest):
            if not is_same_skill(dest, name):
                return False, f"skipped {name}: {dest} exists and is not this skill"
            if os.path.islink(dest):
                os.unlink(dest)  # removes the link only, never what it points to
            else:
                shutil.rmtree(dest)
        elif os.path.exists(dest):
            return False, f"skipped {name}: {dest} exists and is not a folder"
        if os.path.islink(dest_root) and not os.path.isdir(dest_root):
            # Resolve the link by hand: on Windows realpath() of a link to a missing folder can return the link itself
            raw = os.readlink(dest_root)
            raw = raw[4:] if raw.startswith("\\\\?\\") else raw
            target = os.path.normpath(raw if os.path.isabs(raw) else os.path.join(os.path.dirname(dest_root), raw))
            project = os.path.normpath(os.path.dirname(os.path.dirname(dest_root)))
            try:
                inside = os.path.commonpath([target, project]) == project and target != project and not os.path.lexists(target)
            except ValueError:  # different drives on Windows
                inside = False
            if not inside:  # a link that leads out of the project, or to a file: not ours to create
                return False, f"skipped {name}: {dest_root} is a link to {os.readlink(dest_root)}, which does not exist. Create that folder, or remove the link, and run this again."
            os.makedirs(target)  # the project keeps its skills in a shared folder that its setup has not made yet
            if not os.path.isdir(dest_root):  # on Windows a link made as a file link does not lead into a folder
                return False, f"skipped {name}: {dest_root} is a link that does not open as a folder. Remove the link, or make it a folder link, and run this again."
        os.makedirs(dest_root, exist_ok=True)
        if link:
            try:
                os.symlink(source, dest, target_is_directory=True)
                return True, f"linked {name} -> {dest}"
            except (OSError, NotImplementedError) as exc:  # Windows allows links only in Developer Mode or as an administrator
                note = f"  (copied instead: this system refused to create a link: {getattr(exc, 'strerror', None) or exc})"
        shutil.copytree(source, dest, ignore=shutil.ignore_patterns("evals", "__pycache__", "*.pyc", ".DS_Store"))
        return True, f"installed {name} -> {dest}{note}"
    except OSError as exc:
        return False, f"failed {name}: {exc}"


def _utf8_console() -> None:
    """Print UTF-8 everywhere: piped output on Windows otherwise uses a legacy code page and fails on some characters."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def main(argv=None) -> int:
    _utf8_console()
    ap = argparse.ArgumentParser(description="Install the system design skills.")
    ap.add_argument("--project", default=os.getcwd(), help="project folder (default: the current directory)")
    ap.add_argument("--target", choices=["claude", "agents", "all"], default="claude")
    ap.add_argument("--dir", help="install into this skills folder instead")
    ap.add_argument("--global", dest="glob", action="store_true", help="install into ~/.claude/skills")
    ap.add_argument("--link", action="store_true", help="symlink instead of copying")
    ap.add_argument("--only", help="comma-separated skill names")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--connect", action="store_true", help="also set up the project's memory (AGENTS.md, CLAUDE.md, a session-start command)")
    ap.add_argument("--name", help="with --connect, the project's name")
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
    project = None
    if args.connect and (args.dir or args.glob):
        print("install.py: --connect needs a project, so it cannot be combined with --dir or --global", file=sys.stderr)
        return 2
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
    problems = 0
    for root in roots:
        for name in names:
            ok, message = install(name, root, args.link)
            problems += 0 if ok else 1
            print(message)
    if problems:
        print(f"install.py: {problems} skill folder(s) were not installed; see the lines above.", file=sys.stderr)
        return 1
    if args.connect:
        script = os.path.join(roots[0], "project-memory", "scripts", "memory.py")
        if not os.path.isfile(script):
            print("install.py: --connect needs the project-memory skill; do not leave it out with --only", file=sys.stderr)
            return 1
        done = subprocess.run([sys.executable, script, "init", "--root", project] + (["--name", args.name] if args.name else []))
        if done.returncode:
            print("install.py: the skills were installed, and connecting the project's memory failed; see the lines above.", file=sys.stderr)
            return 1
        print("Connected. Commit AGENTS.md, CLAUDE.md, .claude/ and docs/memory/ so every agent and every machine gets them.")
    print("Done. Ask your coding agent to design, map, explain or check a system.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except UnicodeDecodeError as exc:  # say it plainly; a traceback helps nobody here
        sys.exit(f"{os.path.basename(__file__)}: a file it had to read is not UTF-8 text ({exc.reason}, byte {exc.start}). Save it as UTF-8 and run this again.")
    except OSError as exc:
        sys.exit(f"{os.path.basename(__file__)}: could not read or write {exc.filename or 'a file'}: {exc.strerror or exc}.")
