import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from helpers import ROOT

sys.path.insert(0, os.path.join(ROOT, "tools"))
import check_sources  # noqa: E402


def run(root):
    done = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "check_sources.py"), "--root", root], capture_output=True, encoding="utf-8", errors="replace")
    return done.returncode, done.stdout


def copy_of_the_guides(tmp):
    for rel in (check_sources.LEDGER,) + check_sources.GUIDES:
        target = os.path.join(tmp, *rel.split("/"))
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copyfile(os.path.join(ROOT, *rel.split("/")), target)
    return os.path.join(tmp, *check_sources.GUIDES[0].split("/")), os.path.join(tmp, *check_sources.LEDGER.split("/"))


def edit(path, change):
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(change(text))


class Sources(unittest.TestCase):
    def test_every_rule_in_the_sourced_guides_names_a_source(self):
        code, out = run(ROOT)
        self.assertEqual(code, 0, out)
        self.assertIn(" 0 problems", out)
        self.assertNotIn("cited by no rule", out)  # nothing sits in the ledger unused

    def test_a_rule_without_a_source_fails(self):
        cases = {
            "names no source: A new rule that somebody made up.": "\n\nA new rule that somebody made up.\n",
            "names no source: - Always use three servers.": "\n\n- Always use three servers.\n",
            "names no source: | Use a queue | Always |": "\n\n| Advice | When |\n|---|---|\n| Use a queue | Always |\n",
            "cites Z9, which the ledger does not define": "\n\nA rule with an invented source. [Z9]\n",
        }
        for expected, addition in cases.items():
            with self.subTest(expected=expected), tempfile.TemporaryDirectory() as tmp:
                guide, _ = copy_of_the_guides(tmp)
                edit(guide, lambda text: text + addition)
                code, out = run(tmp)
                self.assertEqual(code, 1)
                self.assertIn(expected, out)

    def test_headings_contents_and_code_are_not_rules(self):
        with tempfile.TemporaryDirectory() as tmp:
            guide, _ = copy_of_the_guides(tmp)
            edit(guide, lambda text: text + "\n\n## A new heading\n\n```\nanything at all, including [Z9]\n```\n\nA rule with a source and code `[E1]` in it. [G1]\n")
            self.assertEqual(run(tmp)[0], 0)

    def test_a_ledger_entry_must_say_where_it_is_and_how_much_was_read(self):
        cases = {
            "G1 has no 'Address' line": lambda t: t.replace("- Address: https://platform.claude.com", "- Web: https://platform.claude.com", 1),
            "G1: 'Read' should start with one of": lambda t: t.replace("### G1 Reduce hallucinations\n- By: Anthropic, official documentation\n", "### G1 Reduce hallucinations\n- By: Anthropic\n", 1).replace(
                "- Read: Full\n- Gives: let the model say", "- Read: skimmed\n- Gives: let the model say", 1),
            "the address should start with https://": lambda t: t.replace("- Address: https://platform.claude.com", "- Address: platform.claude.com", 1),
            "G1 is defined twice": lambda t: t + "\n### G1 Again\n- By: x\n- Address: https://x.test\n- Read: Full\n- Gives: y\n",
        }
        for expected, change in cases.items():
            with self.subTest(expected=expected), tempfile.TemporaryDirectory() as tmp:
                _, ledger = copy_of_the_guides(tmp)
                edit(ledger, change)
                code, out = run(tmp)
                self.assertEqual(code, 1)
                self.assertIn(expected, out)

    def test_every_source_says_how_much_of_it_was_read(self):
        entries, problems = check_sources.read_ledger(os.path.join(ROOT, *check_sources.LEDGER.split("/")))
        self.assertEqual(problems, [])
        self.assertGreaterEqual(len(entries), 40)
        depths = {entry["Read"].split()[0] for entry in entries.values()}
        self.assertEqual(depths, {"Full", "Part", "Extracts"})

    def test_the_guides_and_the_programs_agree(self):
        """What the guide tells an author to write is what the checker reads."""
        with open(os.path.join(ROOT, "skills", "system-design", "references", "grounding.md"), encoding="utf-8") as fh:
            guide = fh.read()
        for column in ("| # | Fact | Basis | Where | Checked |", "| # | Assumption | If it is wrong | Cheapest way to check |", "| # | Missing | Where to confirm | What depends on it |"):
            self.assertIn(column, guide)
        for basis in ("Seen", "Ran", "Checked", "Calculated", "Said", "Practice", "Judgment"):
            self.assertIn(f"| {basis} |", guide)
        with open(os.path.join(ROOT, "skills", "system-design", "assets", "agent-guardrails-template.md"), encoding="utf-8") as fh:
            rules = fh.read()
        for phrase in ("hard or costly to undo", "leave the value out", "registry"):
            self.assertIn(phrase, rules)


if __name__ == "__main__":
    unittest.main()
