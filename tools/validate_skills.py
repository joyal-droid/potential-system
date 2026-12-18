#!/usr/bin/env python3
"""Check every skill in this repository against the Agent Skills rules and this repo's own.

    tools/validate_skills.py

Checks: SKILL.md frontmatter (name, description, allowed keys), body length, that every file
a SKILL.md mentions exists, that scripts compile and JSON files parse, that shared copies
are in sync, that the tier limits agree everywhere, and that the plugin manifests are valid.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALLOWED = {"name", "description", "license", "allowed-tools", "metadata", "compatibility"}
problems = []


def fail(message: str):
    problems.append(message)


def frontmatter(text: str):
    match = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not match:
        return None, text
    data, key = {}, None
    for line in match.group(1).splitlines():
        top = re.match(r"^([A-Za-z-]+):\s*(.*)$", line)
        if top:
            key = top.group(1)
            data[key] = top.group(2).strip().strip('"')
        elif key and line.startswith("  "):
            data[key] = (data[key] + " " + line.strip()).strip()
    return data, match.group(2)


def check_skill(name: str, folder: str):
    path = os.path.join(folder, "SKILL.md")
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    meta, body = frontmatter(text)
    if meta is None:
        fail(f"{name}: SKILL.md has no frontmatter")
        return
    for key in meta:
        if key not in ALLOWED:
            fail(f"{name}: frontmatter key '{key}' is not allowed")
    if meta.get("name") != name:
        fail(f"{name}: frontmatter name '{meta.get('name')}' must equal the folder name")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
        fail(f"{name}: name must be lowercase letters, digits and single hyphens, at most 64 characters")
    if "claude" in name or "anthropic" in name:
        fail(f"{name}: name must not contain 'claude' or 'anthropic'")
    desc = meta.get("description", "")
    if not desc:
        fail(f"{name}: description is empty")
    if len(desc) > 1024:
        fail(f"{name}: description is {len(desc)} characters (limit 1024)")
    if "<" in desc or ">" in desc:
        fail(f"{name}: description must not contain angle brackets")
    for key in ("description", "compatibility"):
        raw = re.search(rf"^{key}:[ ]*(.*)$", text.split("---")[1], re.M)
        if raw and not raw.group(1).startswith(("'", '"', ">", "|")) and (": " in raw.group(1) or " #" in raw.group(1)):
            fail(f"{name}: the {key} contains ': ' or ' #', which breaks YAML parsers; reword it or quote the value")
    try:
        import yaml
        parsed = yaml.safe_load(text.split("---")[1])
        if not isinstance(parsed, dict) or parsed.get("name") != name:
            fail(f"{name}: frontmatter does not parse as the expected YAML mapping")
    except ImportError:
        pass
    except Exception as exc:  # a YAML error means agents will not load the skill
        fail(f"{name}: frontmatter is not valid YAML: {str(exc).splitlines()[0]}")
    lines = body.count("\n") + 1
    if lines > 500:
        fail(f"{name}: SKILL.md body is {lines} lines (keep under 500)")
    for ref in sorted(set(re.findall(r"`((?:references|scripts|assets)/[A-Za-z0-9_./-]+)`", text))):
        if "..." not in ref and not os.path.exists(os.path.join(folder, ref.rstrip("/"))):
            fail(f"{name}: SKILL.md mentions {ref}, which does not exist")
    count = sum(1 for base, _, files in os.walk(folder) for f in files if f == "SKILL.md")
    if count != 1:
        fail(f"{name}: expected exactly one SKILL.md, found {count}")
    for base, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for file in files:
            full = os.path.join(base, file)
            if file.endswith(".py"):
                try:
                    with open(full, encoding="utf-8") as fh:
                        compile(fh.read(), full, "exec")
                except SyntaxError as exc:
                    fail(f"{name}: {os.path.relpath(full, ROOT)} does not compile: {exc}")
            elif file.endswith(".json"):
                try:
                    with open(full, encoding="utf-8") as fh:
                        json.load(fh)
                except ValueError as exc:
                    fail(f"{name}: {os.path.relpath(full, ROOT)} is not valid JSON: {exc}")
    return len(desc), lines


def check_tiers():
    sys.path.insert(0, os.path.join(ROOT, "skills", "system-design", "scripts"))
    import estimate  # noqa: E402
    from atlaslib import model  # noqa: E402
    if [(n, dict(l)) for n, l in estimate.TIER_LIMITS] != [(n, dict(l)) for n, l in model.TIER_LIMITS]:
        fail("tier limits differ between estimate.py and atlaslib/model.py")
    with open(os.path.join(ROOT, "skills", "system-design", "references", "right-sizing.md"), encoding="utf-8") as fh:
        table = re.search(r"<!-- tier-thresholds:start -->(.*?)<!-- tier-thresholds:end -->", fh.read(), re.S)
    if not table:
        fail("right-sizing.md has lost its tier-thresholds markers")
        return
    for tier, limits in estimate.TIER_LIMITS:
        row = re.search(rf"^\|\s*{tier}\s*\|(.*)$", table.group(1), re.M)
        numbers = [int(n.replace(",", "")) for n in re.findall(r"[\d,]+", row.group(1))] if row else []
        expected = [limits[k] for k in ("peak_rps", "peak_write_tps", "data_gb", "realtime_conns", "dau")]
        if numbers != expected:
            fail(f"right-sizing.md tier {tier} row {numbers} does not match estimate.py {expected}")
    with open(os.path.join(ROOT, "skills", "system-design", "assets", "atlas", "atlas.js"), encoding="utf-8") as fh:
        if "D.tiers" not in fh.read():
            fail("atlas.js no longer reads tier limits from the embedded data")


def check_manifests():
    for rel, required in ((".claude-plugin/plugin.json", ("name",)), (".claude-plugin/marketplace.json", ("name", "owner", "plugins"))):
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            fail(f"{rel} is missing")
            continue
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        for key in required:
            if key not in data:
                fail(f"{rel} lacks '{key}'")
        if rel.endswith("plugin.json") and (not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", data.get("name", "")) or data.get("name", "").startswith(("claude-", "anthropic-"))):
            fail("plugin name must be kebab-case and must not start with claude- or anthropic-")


def _utf8_console() -> None:
    """Print UTF-8 everywhere: piped output on Windows otherwise uses a legacy code page and fails on some characters."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def main() -> int:
    _utf8_console()
    skills_dir = os.path.join(ROOT, "skills")
    rows = []
    for name in sorted(os.listdir(skills_dir)):
        folder = os.path.join(skills_dir, name)
        if os.path.isfile(os.path.join(folder, "SKILL.md")):
            result = check_skill(name, folder)
            if result:
                rows.append((name, *result))
    sync = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "sync_shared.py"), "--check"], capture_output=True, encoding="utf-8", errors="replace")
    if sync.returncode != 0:
        fail("shared copies are out of sync: run tools/sync_shared.py\n    " + sync.stdout.strip().replace("\n", "\n    "))
    check_tiers()
    check_manifests()
    for name, desc, lines in rows:
        print(f"  {name:16} description {desc:4} chars, SKILL.md body {lines:3} lines")
    for message in problems:
        print("  PROBLEM", message)
    print(f"{len(rows)} skill(s) checked, {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
