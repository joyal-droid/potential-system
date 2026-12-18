#!/usr/bin/env python3
"""Keep a project's memory where every coding agent will load it.

    memory.py init   [--root .] [--name NAME] [--no-hook] [--no-claude-md]
    memory.py rule   "Keep the public site free of customer names" [--why "..."]
    memory.py lesson "Run the migration on a copy first"
    memory.py note   "Shipped sign-in" --done "..." --next "..." --open "..."
    memory.py sync   [--root .]          refresh the summary inside AGENTS.md
    memory.py status [--root .]          print the summary
    memory.py hook   [--root .]          for a session-start hook: prints only when the stored summary is out of date
    memory.py check  [--root .] [--budget 60] [--json]

The memory is two files in the project: docs/memory/MEMORY.md (standing instructions, lessons, where
things are) and docs/memory/LOG.md (a dated log, newest first). A short summary of them, and of the
decisions, product brief and design when they exist, is generated into a marked block in AGENTS.md,
the file coding agents load at the start of a session. references/project-memory.md explains why.

Nothing outside the marked blocks is changed. Standard library only.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "..", "assets", "memory-template.md")
START, END = "<!-- system-design:memory:start -->", "<!-- system-design:memory:end -->"
IMPORT_MARK = "<!-- system-design:import: lets Claude Code load the shared instructions -->"
MEMORY, LOG = "docs/memory/MEMORY.md", "docs/memory/LOG.md"
SECTIONS = ("Standing instructions", "Lessons", "Where things are")
BUDGET, FILE_TARGET, HOOK_LIMIT, SIZE_LIMIT = 60, 200, 9000, 32 * 1024
SECRET = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\bsk-[A-Za-z0-9_-]{20,}|\bghp_[A-Za-z0-9]{20,}|\bAKIA[0-9A-Z]{16}\b"
                    r"|(?i:\b(?:api[_-]?key|secret|password|passwd|token)\b\s*[:=]\s*[\"']?[^\s\"']{8,})")
ENTRY = re.compile(r"^##\s+(\d{4}-\d{2}-\d{2})[:\s]\s*(.+?)\s*$")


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
    """Write with the line endings of `like` (the file's previous content), or LF for a new file."""
    ending = "\r\n" if "\r\n" in like else "\n"
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text.replace("\r\n", "\n").replace("\n", ending))


def _text(root: str, rel: str) -> str:
    path = os.path.join(root, *rel.split("/"))
    return _read(path).replace("\r\n", "\n") if os.path.isfile(path) else ""


def one_line(value: str) -> str:
    return " ".join(value.split())


def today(args) -> str:
    value = getattr(args, "date", None) or datetime.date.today().isoformat()
    datetime.date.fromisoformat(value)
    return value


# ---- reading the memory
def section_items(text: str, name: str) -> list:
    match = re.search(rf"^##\s+{re.escape(name)}\s*$(.*?)(?=^##\s|\Z)", text, re.M | re.S)
    body = re.sub(r"<!--.*?-->", "", match.group(1), flags=re.S) if match else ""
    return [one_line(m.group(1)) for m in re.finditer(r"^\s*[-*]\s+(.+)$", body, re.M)]


def log_entries(text: str) -> list:
    """[{date, title, lines}] in the order they appear (newest first)."""
    entries, current = [], None
    for line in text.split("\n"):
        match = ENTRY.match(line)
        if match:
            current = {"date": match.group(1), "title": match.group(2), "lines": []}
            entries.append(current)
        elif current is not None and re.match(r"^\s*[-*]\s+\S", line):
            current["lines"].append(one_line(re.sub(r"^\s*[-*]\s+", "", line)))
    return entries


def decisions(root: str):
    folder = os.path.join(root, "docs", "decisions")
    try:
        names = sorted(n for n in os.listdir(folder) if re.match(r"^\d{4}-.+\.md$", n))
    except OSError:
        return None
    if not names:
        return None
    text = _text(root, "docs/decisions/" + names[-1])
    title = next((re.sub(r"^#\s+(?:ADR-)?\d+[.:]\s*", "", l).strip() for l in text.split("\n") if l.startswith("# ")), names[-1])
    status = re.search(r"^(?:[-*]\s*)?\**Status\**\s*:\s*(.+)$", text, re.M | re.I)
    return len(names), names[-1][:4], title, (status.group(1).strip() if status else "status not stated")


def skills(root: str) -> list:
    """[(folder, [names])] for the places a project keeps skills."""
    found = []
    for folder in (".claude/skills", ".agents/skills", "skills"):
        base = os.path.join(root, *folder.split("/"))
        try:
            names = sorted(n for n in os.listdir(base) if os.path.isfile(os.path.join(base, n, "SKILL.md")))
        except OSError:
            continue
        if names:
            found.append((folder, names))
    return found


def script_path(root: str):
    """This script's path relative to the project, with forward slashes, or None when it lives outside the project."""
    for folder in (".claude/skills", ".agents/skills", "skills"):  # one answer whichever copy is running, so two agents never disagree
        rel = f"{folder}/project-memory/scripts/memory.py"
        if os.path.isfile(os.path.join(root, *rel.split("/"))):
            return rel
    try:  # real paths on both sides: a project reached through a link (as macOS temporary folders are) is still the same project
        rel = os.path.relpath(os.path.realpath(__file__), os.path.realpath(root))
    except ValueError:  # a different drive on Windows
        return None
    return None if rel.startswith("..") or os.path.isabs(rel) else rel.replace(os.sep, "/")


def summary(root: str, budget: int = BUDGET) -> list:
    """The lines of the summary, without the markers. The same input always gives the same lines."""
    memory, entries = _text(root, MEMORY), log_entries(_text(root, LOG))
    rules, lessons, places = (section_items(memory, name) for name in SECTIONS)
    command = "python3 " + (script_path(root) or "memory.py")
    out = ["## Project memory", "",
           f"Generated from `{MEMORY}`, `{LOG}` and the documents listed here. Open the file before you act on an item. "
           f"Do not edit this block: change the source, then run `{command} sync`.", ""]
    out += ["**Standing instructions from the owner**"] + ([f"- {r}" for r in rules] or ["- None recorded yet."]) + [""]
    if entries:
        latest = entries[0]
        out += [f"**Where the work stands** ({latest['date']}: {latest['title']})"] + [f"- {l}" for l in latest["lines"]]
        if entries[1:]:
            out.append("Before that: " + "; ".join(f"{e['date']} {e['title']}" for e in entries[1:3]) + f". Full log: `{LOG}`.")
        out.append("")
    where = []
    if os.path.isfile(os.path.join(root, "docs", "product", "PRODUCT.md")):
        where.append("- What is being built first, and what is not: `docs/product/PRODUCT.md`")
    found = decisions(root)
    if found:
        where.append(f"- Decisions: `docs/decisions/README.md` ({found[0]} recorded; latest {found[1]}, {found[2]}: {found[3]})")
    arch = os.path.join(root, "docs", "architecture")
    designs = sorted(d for d in (os.listdir(arch) if os.path.isdir(arch) else []) if os.path.isfile(os.path.join(arch, d, "DESIGN.md")))
    where += [f"- Design and operating guide: `docs/architecture/{d}/`" for d in designs[:3]]
    for folder, names in skills(root):
        where.append(f"- Skills, one folder each with a `SKILL.md` to open when the task matches: `{folder}/` ({', '.join(names)})")
    where += [f"- {p}" for p in places]
    after = (["**Where things are**"] + where + [""] if where else []) + [
        "**Keep it current**",
        f"- The owner gives an instruction meant to last: `{command} rule \"...\"`.",
        f"- A piece of work ends: `{command} note \"what was done\" --done \"...\" --next \"...\" --open \"...\"`.",
        f"- You are corrected a second time on the same point: `{command} lesson \"...\"`.",
        "- Never put a secret, a password or a key in the memory. It is committed with this repository, and it stays in this repository."]
    if lessons:
        room = budget - len(out) - len(after) - 2  # the heading and the blank line after the list
        shown = lessons if len(lessons) <= room else lessons[:max(room - 1, 0)]
        out += ["**Lessons**"] + [f"- {l}" for l in shown]
        if len(shown) < len(lessons):
            out.append(f"- And {len(lessons) - len(shown)} more in `{MEMORY}`.")
        out.append("")
    out += after
    return out


def block(root: str, budget: int = BUDGET) -> str:
    return "\n".join([START] + summary(root, budget) + [END])


def stored_block(text: str):
    flat = text.replace("\r\n", "\n")
    if START in flat and END in flat:
        return flat[flat.index(START):flat.index(END) + len(END)]
    return None


def write_block(root: str, agents_file: str = "AGENTS.md") -> str:
    path = os.path.join(root, agents_file)
    old = _read(path) if os.path.isfile(path) else ""
    flat, new_block = old.replace("\r\n", "\n"), block(root)
    current = stored_block(flat)
    if current is not None:
        new = flat.replace(current, new_block, 1)
    elif flat.strip():
        new = flat.rstrip("\n") + "\n\n" + new_block + "\n"
    else:
        new = "# AGENTS.md\n\n" + new_block + "\n"
    if new == flat:
        return "unchanged"
    _write(path, new, old)
    return "updated" if old else "created"


# ---- commands that add to the memory
def add_item(root: str, section_name: str, text: str) -> None:
    path = os.path.join(root, *MEMORY.split("/"))
    old = _read(path) if os.path.isfile(path) else _read(TEMPLATE)
    lines = old.replace("\r\n", "\n").rstrip("\n").split("\n")
    heading = f"## {section_name}"
    if heading not in lines:
        lines += ["", heading, ""]
    start = lines.index(heading)
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    last = max((i for i in range(start + 1, end) if re.match(r"^\s*[-*]\s+\S", lines[i])), default=None)
    if last is None:
        at = end
        while at > start + 1 and not lines[at - 1].strip():
            at -= 1
        lines[at:at] = ([""] if lines[at - 1].strip() and at - 1 != start else []) + [f"- {text}"]
        if at == start + 1:
            lines.insert(at, "")
    else:
        lines.insert(last + 1, f"- {text}")
    _write(path, "\n".join(lines) + "\n", old if os.path.isfile(path) else "")


def cmd_rule(args) -> int:
    text = one_line(args.text)
    why = f" Why: {one_line(args.why)}" if args.why else ""
    if why and text[-1:] not in ".!?":
        text += "."
    add_item(args.root, SECTIONS[0], f"{today(args)}: {text}{why}")
    print(f"recorded; summary {write_block(args.root)}")
    return 0


def cmd_lesson(args) -> int:
    add_item(args.root, SECTIONS[1], f"{today(args)}: {one_line(args.text)}")
    print(f"recorded; summary {write_block(args.root)}")
    return 0


def cmd_note(args) -> int:
    path = os.path.join(args.root, *LOG.split("/"))
    old = _read(path) if os.path.isfile(path) else ""
    flat = old.replace("\r\n", "\n")
    entry = [f"## {today(args)}: {one_line(args.title)}", ""]
    for label, values in (("Done", args.done), ("Next", args.next), ("Open", args.open)):
        entry += [f"- {label}: {one_line(v)}" for v in values or []]
    head, _, rest = flat.partition("\n## ")
    head = head if head.strip() else "# Log\n\nWhat was done, what comes next and what is still open, newest first.\n"
    rest = ("## " + rest) if rest else ""
    _write(path, head.rstrip("\n") + "\n\n" + "\n".join(entry).rstrip("\n") + "\n" + ("\n" + rest if rest else ""), old)
    print(f"recorded; summary {write_block(args.root)}")
    return 0


# ---- connecting a project
def ensure_import(root: str) -> str:
    """Claude Code reads a project's CLAUDE.md in place of AGENTS.md, so that file has to import the shared one."""
    for rel in ("CLAUDE.md", ".claude/CLAUDE.md"):
        path = os.path.join(root, *rel.split("/"))
        if os.path.isfile(path):
            if os.path.realpath(path) == os.path.realpath(os.path.join(root, "AGENTS.md")):
                return f"{rel} is a link to AGENTS.md, so there is nothing to import"
            old = _read(path)
            prefix = "" if rel == "CLAUDE.md" else "../"
            if re.search(r"(?m)^\s*(?:[-*]\s+)?[^`\n]*@(?:\.\./)?AGENTS\.md\b", re.sub(r"```.*?```", "", old.replace("\r\n", "\n"), flags=re.S)):
                return f"{rel} already imports AGENTS.md"
            _write(path, old.replace("\r\n", "\n").rstrip("\n") + f"\n\n{IMPORT_MARK}\n@{prefix}AGENTS.md\n", old)
            return f"added the import to {rel}"
    _write(os.path.join(root, "CLAUDE.md"), f"{IMPORT_MARK}\n@AGENTS.md\n")
    return "created CLAUDE.md with the import"


def ensure_hook(root: str) -> str:
    rel = script_path(root)
    if rel is None:
        return "no session-start command set: this skill is not inside the project"
    path = os.path.join(root, ".claude", "settings.json")
    old = _read(path) if os.path.isfile(path) else ""
    try:
        settings = json.loads(old) if old.strip() else {}
    except ValueError:
        return "no session-start command set: .claude/settings.json is not valid JSON, so it was left alone"
    if not isinstance(settings, dict):
        return "no session-start command set: .claude/settings.json is not a JSON object, so it was left alone"
    hooks = settings.setdefault("hooks", {})
    if not isinstance(hooks, dict) or not isinstance(hooks.setdefault("SessionStart", []), list):
        return "no session-start command set: the hooks in .claude/settings.json have an unexpected shape, so the file was left alone"
    groups = hooks["SessionStart"]
    if any("memory.py" in str(h.get("command", "")) for g in groups if isinstance(g, dict) for h in g.get("hooks", []) if isinstance(h, dict)):
        return "the session-start command was already set"
    groups.append({"matcher": "startup|resume|clear|compact",
                   "hooks": [{"type": "command", "command": f'python3 "$CLAUDE_PROJECT_DIR/{rel}" hook'}]})
    _write(path, json.dumps(settings, indent=2) + "\n", old)
    return "set a session-start command in .claude/settings.json"


def read_only(root: str) -> list:
    """The files this program writes that exist and cannot be written. Checked first, so a refusal leaves nothing half done."""
    names = ("AGENTS.md", "CLAUDE.md", ".claude/CLAUDE.md", ".claude/settings.json", MEMORY, LOG)
    paths = [(rel, os.path.join(root, *rel.split("/"))) for rel in names]
    return [rel for rel, path in paths if os.path.isfile(path) and not os.access(path, os.W_OK)]


def cmd_init(args) -> int:
    root, done = args.root, []
    agents = os.path.join(root, "AGENTS.md")
    if os.path.islink(agents) and not os.path.exists(agents):
        print(f"memory.py: AGENTS.md is a link to {os.readlink(agents)}, which does not exist. Nothing was changed. "
              "Restore that file, or replace the link with a file of its own, and run this again.", file=sys.stderr)
        return 1
    target = os.path.basename(os.path.realpath(agents)).lower()
    if os.path.islink(agents) and not any(word in target for word in ("agent", "claude", "instruction", "rules", "copilot", "gemini", "cursor")):
        # a link to a shared instructions file is written through; a link to a general document such as a README is not
        print(f"memory.py: AGENTS.md is a link to {os.readlink(agents)}, so the working agreement and the memory would be written into that file. "
              "Nothing was changed. Replace the link with a file of its own and run this again.", file=sys.stderr)
        return 1
    locked = read_only(root)
    if locked:
        print(f"memory.py: {', '.join(locked)} cannot be written (read-only). Nothing was changed. "
              "Make the file writable and run this again.", file=sys.stderr)
        return 1
    for rel, content in ((MEMORY, _read(TEMPLATE)), (LOG, "# Log\n\nWhat was done, what comes next and what is still open, newest first.\n")):
        path = os.path.join(root, *rel.split("/"))
        if not os.path.exists(path):
            _write(path, content)
            done.append(f"created {rel}")
    agents = os.path.join(root, "AGENTS.md")
    if "system-design:guardrails:start" not in (_read(agents) if os.path.isfile(agents) else ""):
        try:
            sys.dont_write_bytecode = True  # leave no __pycache__ folder in the project this skill is installed in
            sys.path.insert(0, HERE)
            import agent_guardrails
            cwd = os.getcwd()
            os.chdir(root)
            try:
                found = sorted(d for d in (os.listdir(os.path.join("docs", "architecture")) if os.path.isdir(os.path.join("docs", "architecture")) else [])
                               if os.path.isfile(os.path.join("docs", "architecture", d, "DESIGN.md")))
                design = ["--design-dir", os.path.join("docs", "architecture", found[0])] if len(found) == 1 else []
                name = ["--name", args.name] if args.name else []
                stdout, sys.stdout = sys.stdout, open(os.devnull, "w", encoding="utf-8")
                try:
                    agent_guardrails.main(design + name)
                finally:
                    sys.stdout.close()
                    sys.stdout = stdout
            finally:
                os.chdir(cwd)
            done.append("wrote the working agreement into AGENTS.md")
        except ImportError:
            pass
    done.append(f"summary in AGENTS.md {write_block(root)}")
    if not args.no_claude_md:
        done.append(ensure_import(root))
    if not args.no_hook:
        done.append(ensure_hook(root))
    for line in done:
        print(line)
    return 0


def cmd_sync(args) -> int:
    print(f"summary in AGENTS.md {write_block(args.root)}")
    return 0


def cmd_status(args) -> int:
    print("\n".join(summary(args.root)))
    return 0


def cmd_hook(args) -> int:
    """Speak only when the stored summary is missing or out of date, so a current one is never loaded twice."""
    try:
        path = os.path.join(args.root, "AGENTS.md")
        stored = stored_block(_read(path)) if os.path.isfile(path) else None
        if not os.path.isfile(os.path.join(args.root, *MEMORY.split("/"))) or stored == block(args.root):
            return 0
        text = "The project memory summary in AGENTS.md is out of date. This is the current one. Run the memory sync before you finish.\n\n" + "\n".join(summary(args.root))
        print(text[:HOOK_LIMIT])
    except Exception:  # a memory problem must never stop a session from starting
        pass
    return 0


def check(root: str, budget: int = BUDGET) -> list:
    findings = []
    add = lambda level, message: findings.append({"level": level, "message": message})
    for rel in (MEMORY, LOG):
        if not os.path.isfile(os.path.join(root, *rel.split("/"))):
            add("error", f"{rel} is missing: run 'memory.py init'")
    agents = os.path.join(root, "AGENTS.md")
    text = _read(agents).replace("\r\n", "\n") if os.path.isfile(agents) else ""
    stored = stored_block(text)
    if stored is None:
        add("error", "AGENTS.md has no memory summary: run 'memory.py sync'")
    elif stored != block(root, budget):
        add("error", "the memory summary in AGENTS.md is out of date: run 'memory.py sync'")
    lines = len(summary(root, budget))
    if lines > budget:
        add("error", f"the memory summary is {lines} lines, over its budget of {budget}: merge or drop standing instructions and old entries in {MEMORY}")
    total = text.count("\n") + (1 if text and not text.endswith("\n") else 0)
    if total > FILE_TARGET:
        add("warning", f"AGENTS.md is {total} lines; agents follow a file under {FILE_TARGET} lines more reliably")
    if len(text.encode("utf-8")) > SIZE_LIMIT:
        add("warning", f"AGENTS.md is larger than {SIZE_LIMIT // 1024} KiB; Codex stops reading instruction files at that size unless its limit is raised")
    present, loads = [], False
    for rel in ("CLAUDE.md", ".claude/CLAUDE.md"):
        path = os.path.join(root, *rel.split("/"))
        if not os.path.isfile(path):
            continue
        present.append(rel)
        same_file = os.path.realpath(path) == os.path.realpath(os.path.join(root, "AGENTS.md"))  # a link to AGENTS.md
        loads = loads or same_file or bool(re.search(r"@(?:\.\./)?AGENTS\.md\b", re.sub(r"`[^`\n]*`", "", _read(path))))
    if present and not loads:  # one of them importing is enough: Claude Code reads both
        add("error", f"{present[0]} does not import AGENTS.md, so Claude Code will not load the memory: run 'memory.py init'")
    for rel in (MEMORY, LOG):
        for number, line in enumerate(_text(root, rel).split("\n"), 1):
            if SECRET.search(line):
                add("error", f"{rel} line {number} looks like a secret: the memory is committed, so remove it and replace the secret itself")
    for entry in log_entries(_text(root, LOG)):
        try:
            datetime.date.fromisoformat(entry["date"])
        except ValueError:
            add("error", f"{LOG} has an entry with an impossible date ({entry['date']})")
    return findings


def cmd_check(args) -> int:
    findings = check(args.root, args.budget)
    errors = sum(1 for f in findings if f["level"] == "error")
    warnings = len(findings) - errors
    if args.json:
        print(json.dumps({"findings": findings, "errors": errors, "warnings": warnings}, indent=2))
    else:
        for f in findings:
            print(f"{f['level'].upper()}: {f['message']}")
        print(f"{errors} error(s), {warnings} warning(s)")
    return 1 if errors else 0


def main(argv=None) -> int:
    _utf8_console()
    ap = argparse.ArgumentParser(description="Keep a project's memory where every coding agent will load it.")
    sub = ap.add_subparsers(dest="command", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--root", default=".", help="the project folder (default: the current folder)")
    dated = argparse.ArgumentParser(add_help=False)
    dated.add_argument("--date", help="the date to record, YYYY-MM-DD (default: today)")
    init = sub.add_parser("init", parents=[common], help="create the memory files and connect them to AGENTS.md, CLAUDE.md and Claude Code")
    init.add_argument("--name", help="the project's name, for the working agreement")
    init.add_argument("--no-hook", action="store_true", help="do not set a session-start command for Claude Code")
    init.add_argument("--no-claude-md", action="store_true", help="do not create or change CLAUDE.md")
    rule = sub.add_parser("rule", parents=[common, dated], help="record a standing instruction from the owner")
    rule.add_argument("text")
    rule.add_argument("--why", help="the reason, when the owner gave one")
    lesson = sub.add_parser("lesson", parents=[common, dated], help="record a mistake not to repeat")
    lesson.add_argument("text")
    note = sub.add_parser("note", parents=[common, dated], help="log what was done, what comes next and what is open")
    note.add_argument("title")
    for name in ("done", "next", "open"):
        note.add_argument(f"--{name}", action="append", help="may be given more than once")
    sub.add_parser("sync", parents=[common], help="refresh the summary inside AGENTS.md")
    sub.add_parser("status", parents=[common], help="print the summary")
    sub.add_parser("hook", parents=[common], help="print the summary only when the stored one is out of date")
    chk = sub.add_parser("check", parents=[common], help="verify the memory and its summary")
    chk.add_argument("--budget", type=int, default=BUDGET, help=f"the most lines the summary may have (default {BUDGET})")
    chk.add_argument("--json", action="store_true")
    args = ap.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        return {"init": cmd_init, "rule": cmd_rule, "lesson": cmd_lesson, "note": cmd_note, "sync": cmd_sync,
                "status": cmd_status, "hook": cmd_hook, "check": cmd_check}[args.command](args)
    except ValueError as exc:
        print(f"memory.py: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        if args.command == "hook":
            return 0  # a session must start even when the summary cannot be read
        print(f"memory.py: could not read or write {exc.filename or 'a file'}: {exc.strerror or exc}. "
              "Check that the file is not read-only or open elsewhere, then run this again.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except UnicodeDecodeError as exc:  # say it plainly; a traceback helps nobody here
        sys.exit(f"{os.path.basename(__file__)}: a file it had to read is not UTF-8 text ({exc.reason}, byte {exc.start}). Save it as UTF-8 and run this again.")
    except OSError as exc:
        sys.exit(f"{os.path.basename(__file__)}: could not read or write {exc.filename or 'a file'}: {exc.strerror or exc}.")
