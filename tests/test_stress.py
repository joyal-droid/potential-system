"""Hostile projects: whatever a folder holds, a program answers in plain words and never with a traceback."""
import os
import subprocess
import sys
import tempfile
import unittest

from helpers import ROOT

SD = "skills/system-design/scripts/"
PROGRAMS = [
    (SD + "scan_repo.py", ["{r}", "--format", "md"]),
    ("skills/code-quality/scripts/quality_scan.py", ["{r}", "--format", "md"]),
    (SD + "check_evidence.py", ["{r}/README.md", "--root", "{r}", "--paths", "all"]),
    (SD + "check_evidence.py", ["{r}/AGENTS.md", "--root", "{r}"]),
    (SD + "check_design_doc.py", ["{r}/README.md"]),
    (SD + "glossary.py", ["{r}/README.md", "--list"]),
    (SD + "agent_guardrails.py", ["--file", "{r}/AGENTS.md"]),
    (SD + "decisions.py", ["check", "--root", "{r}"]),
    (SD + "decisions.py", ["new", "A title", "--dir", "{r}/docs/decisions"]),
    ("skills/product-shaping/scripts/product.py", ["init", "--name", "X", "--dir", "{r}/docs/product"]),
    ("skills/product-shaping/scripts/product.py", ["check", "--root", "{r}"]),
    ("skills/project-memory/scripts/memory.py", ["init", "--root", "{r}"]),
    ("skills/project-memory/scripts/memory.py", ["check", "--root", "{r}"]),
    ("skills/project-memory/scripts/memory.py", ["sync", "--root", "{r}"]),
]


def put(root, rel, data):
    path = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(data if isinstance(data, bytes) else data.encode("utf-8"))


def not_text(root):
    put(root, "README.md", b"# \xc3\x28\n| E1 | x | Seen | `\xc3\x28` | |\n")
    put(root, "AGENTS.md", b"\xff\xfe binary \x00\x00")
    put(root, "pyproject.toml", b"\xff\xfe\x00name = \x80")
    put(root, "package.json", "[1, 2]")
    put(root, ".claude/settings.json", "[1, 2]")


def wrong_types(root):
    for name in ("AGENTS.md", "README.md", "package.json"):
        os.makedirs(os.path.join(root, name))
    put(root, "docs", "a file where a folder is expected\n")
    put(root, ".claude", "a file\n")


def damaged_records(root):
    put(root, "AGENTS.md", "# Rules\n<!-- system-design:memory:start -->\nhalf\n<!-- system-design:guardrails:end -->\n")
    put(root, "docs/memory/MEMORY.md", "no sections\n- 2026-99-99: x\n")
    put(root, "docs/memory/LOG.md", "## 2026-13-40: bad date\n- Done\n")
    put(root, "docs/decisions/README.md", "<!-- decisions:index:start -->\n")
    put(root, "docs/decisions/0001-x.md", "# 1. x\n\nStatus: maybe\n")
    put(root, "docs/product/PRODUCT.md", "| # | Assumption |\n|---|\n| A1 |\n")
    put(root, "README.md", "x\n")


class Stress(unittest.TestCase):
    def test_no_program_answers_a_hostile_project_with_a_traceback(self):
        for build in (not_text, wrong_types, damaged_records):
            with tempfile.TemporaryDirectory() as tmp:
                build(tmp)
                for script, args in PROGRAMS:
                    done = subprocess.run([sys.executable, os.path.join(ROOT, *script.split("/"))] + [a.format(r=tmp) for a in args],
                                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
                    where = f"{build.__name__}: {script} {' '.join(args)}"
                    self.assertNotIn("Traceback", done.stderr + done.stdout, where)
                    self.assertIn(done.returncode, (0, 1, 2), where)

    def test_a_map_model_with_wrong_types_gets_plain_words(self):
        atlas = os.path.join(ROOT, *(SD + "atlas.py").split("/"))
        cases = ['[]', '{"zones": "x"}', '{"components": [1, 2]}', '{"zones": [{"id": 5}]}', '{"components": [{"id": "a", "label": ["x"], "zone": {}}]}',
                 '{"zones": [{"id": "z", "lane": "top"}], "connections": [{"from": 1, "to": null}]}', '{"flows": [{"title": "t", "steps": 7}]}', '']
        with tempfile.TemporaryDirectory() as tmp:
            model = os.path.join(tmp, "m.atlas.json")
            for body in cases:
                with open(model, "w", encoding="utf-8") as fh:
                    fh.write(body)
                for command in (["validate", model], ["build", model, "--out", os.path.join(tmp, "out"), "--no-browser", "--no-screenshot"]):
                    done = subprocess.run([sys.executable, atlas] + command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
                    self.assertNotIn("Traceback", done.stderr + done.stdout, body)
                    self.assertIn(done.returncode, (1, 2), body)
            done = subprocess.run([sys.executable, atlas, "validate", model.replace("m.atlas", "n.atlas")], capture_output=True, text=True)
            self.assertEqual(done.returncode, 2)
        estimate = os.path.join(ROOT, *(SD + "estimate.py").split("/"))
        done = subprocess.run([sys.executable, estimate, "--dau", "1000", "--retention-years", "999999999999999999999"], capture_output=True, text=True)
        self.assertNotIn("Traceback", done.stderr)



if __name__ == "__main__":
    unittest.main()
