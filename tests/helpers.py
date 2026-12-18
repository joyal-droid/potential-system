"""Shared paths and small helpers for the test suite (standard library only)."""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SD = os.path.join(ROOT, "skills", "system-design")
SCRIPTS = os.path.join(SD, "scripts")
EXAMPLE = os.path.join(ROOT, "examples", "acme-booking")
EXAMPLE_DESIGN = os.path.join(EXAMPLE, "docs", "architecture", "acme-booking")
sys.path.insert(0, SCRIPTS)


def run(script, *args, cwd=None, skill="system-design", env=None):
    """Run a bundled script and return (exit code, stdout, stderr)."""
    path = os.path.join(ROOT, "skills", skill, "scripts", script)
    done = subprocess.run([sys.executable, path, *args], capture_output=True, encoding="utf-8", errors="replace", cwd=cwd, env=env)
    return done.returncode, done.stdout, done.stderr
