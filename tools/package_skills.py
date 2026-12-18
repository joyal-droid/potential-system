#!/usr/bin/env python3
"""Package each skill as dist/<name>.skill (a zip with the skill folder at the top level).

    tools/package_skills.py [--out dist]

Evaluation cases (evals/) and caches are left out, as skill packaging expects.
"""
from __future__ import annotations

import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _utf8_console() -> None:
    """Print UTF-8 everywhere: piped output on Windows otherwise uses a legacy code page and fails on some characters."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def main() -> int:
    _utf8_console()
    out = os.path.join(ROOT, sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else os.path.join(ROOT, "dist")
    os.makedirs(out, exist_ok=True)
    skills_dir = os.path.join(ROOT, "skills")
    for name in sorted(os.listdir(skills_dir)):
        folder = os.path.join(skills_dir, name)
        if not os.path.isfile(os.path.join(folder, "SKILL.md")):
            continue
        target = os.path.join(out, name + ".skill")
        count = 0
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
            for base, dirs, files in os.walk(folder):
                dirs[:] = sorted(d for d in dirs if d not in ("__pycache__", "evals"))
                for file in sorted(files):
                    if file.endswith(".pyc") or file == ".DS_Store":
                        continue
                    path = os.path.join(base, file)
                    archive.write(path, os.path.join(name, os.path.relpath(path, folder)))
                    count += 1
        print(f"{os.path.relpath(target, ROOT)}  ({count} files, {os.path.getsize(target) // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
