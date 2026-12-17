import json
import os
import re
import shutil
import tempfile
import unittest

from helpers import EXAMPLE, EXAMPLE_DESIGN, run


def check(path, *args):
    code, out, _ = run("check_design_doc.py", path, "--json", *args)
    data = json.loads(out)
    return code, data.get("findings", data if isinstance(data, list) else [])


def codes(findings, level=None):
    return [f["code"] for f in findings if level is None or f["level"] == level]


class Scaffold(unittest.TestCase):
    def test_depth_follows_the_profile(self):
        for load, crit, depth in (("S", "C0", "lean"), ("S", "C1", "lean"), ("S", "C2", "standard"), ("M", "C1", "standard"), ("M", "C2", "deep"), ("L", "C0", "deep")):
            with self.subTest(load=load, crit=crit), tempfile.TemporaryDirectory() as tmp:
                code, out, err = run("scaffold.py", "init", "--name", "Demo", "--load", load, "--criticality", crit, cwd=tmp)
                self.assertEqual(code, 0, err)
                self.assertEqual(json.loads(out)["depth"], depth)
                base = os.path.join(tmp, "docs", "architecture", "demo")
                for name in ("DESIGN.md", "RUNBOOK.md", "design-inputs.json"):
                    self.assertTrue(os.path.exists(os.path.join(base, name)), name)
                self.assertTrue(os.path.exists(os.path.join(tmp, "docs", "architecture", "project-profile.json")))

    def test_untouched_template_fails_the_checker(self):
        with tempfile.TemporaryDirectory() as tmp:
            run("scaffold.py", "init", "--name", "Demo", "--load", "S", "--criticality", "C1", cwd=tmp)
            code, findings = check(os.path.join(tmp, "docs", "architecture", "demo", "DESIGN.md"))
            self.assertEqual(code, 1)
            self.assertGreater(len(codes(findings, "error")), 5)

    def test_decision_records_are_numbered(self):
        with tempfile.TemporaryDirectory() as tmp:
            run("scaffold.py", "init", "--name", "Demo", "--load", "S", "--criticality", "C1", cwd=tmp)
            base = os.path.join("docs", "architecture", "demo")
            run("scaffold.py", "adr", "--dir", base, "--title", "Use one database", cwd=tmp)
            run("scaffold.py", "adr", "--dir", base, "--title", "Rent the login", cwd=tmp)
            self.assertEqual(sorted(os.listdir(os.path.join(tmp, base, "adr"))), ["0001-use-one-database.md", "0002-rent-the-login.md"])


class Checker(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.dir = os.path.join(self.tmp, "acme-booking")
        shutil.copytree(EXAMPLE_DESIGN, self.dir)
        self.doc = os.path.join(self.dir, "DESIGN.md")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def edit(self, fn):
        with open(self.doc, encoding="utf-8") as fh:
            text = fh.read()
        with open(self.doc, "w", encoding="utf-8") as fh:
            fh.write(fn(text))

    def test_worked_example_passes(self):
        code, findings = check(self.doc)
        self.assertEqual(code, 0)
        self.assertEqual(codes(findings, "error"), [])
        self.assertEqual(codes(findings, "warning"), [])

    def test_overbuilding_is_flagged(self):
        self.edit(lambda t: t.replace("| One web application (modular monolith) |", "| Kubernetes cluster | Popular |\n| Kafka | Might need it |\n| One web application (modular monolith) |"))
        _, findings = check(self.doc)
        over = [f for f in findings if f["code"] == "overbuilding"]
        self.assertGreaterEqual(len(over), 2, findings)

    def test_overbuilding_is_accepted_when_the_owner_recorded_it(self):
        self.edit(lambda t: t.replace("| One web application (modular monolith) |", "| Kubernetes cluster | Popular |\n| One web application (modular monolith) |")
                  .replace("| One person on call, best effort outside 08:00 to 20:00 |", "| Kubernetes from day one | A managed platform | The owner wants to learn it | More to run | First incident caused by it |\n| One person on call, best effort outside 08:00 to 20:00 |"))
        _, findings = check(self.doc)
        self.assertIn("overbuilding", codes(findings, "accepted"))
        self.assertNotIn("overbuilding", codes(findings, "warning"))

    def test_underbuilding_is_flagged(self):
        self.edit(lambda t: re.sub(r"(?i)backup|restor", "copy", t))
        with open(os.path.join(self.dir, "RUNBOOK.md"), encoding="utf-8") as fh:
            pass
        _, findings = check(self.doc)
        self.assertTrue(any(f["code"] == "underbuilding" and "backups" in f["message"] for f in findings), findings)

    def test_payments_without_reconciliation_are_flagged(self):
        self.edit(lambda t: re.sub(r"(?i)reconcil\w*|ledger|double-entry", "review", t))
        _, findings = check(self.doc)
        self.assertTrue(any("payments-integrity" in f["message"] for f in findings), findings)

    def test_missing_runbook_is_an_error(self):
        os.remove(os.path.join(self.dir, "RUNBOOK.md"))
        code, findings = check(self.doc)
        self.assertEqual(code, 1)
        self.assertIn("runbook", codes(findings, "error"))

    def test_a_large_system_is_asked_about_autoscaling(self):
        self.edit(lambda t: t.replace("Load S · Criticality C2", "Load L · Criticality C2"))
        _, findings = check(self.doc)
        self.assertTrue(any(f["code"] == "underbuilding" and "autoscaling" in f["message"] for f in findings), findings)

    def test_tier_mismatch_with_the_estimate_is_flagged(self):
        self.edit(lambda t: t.replace("Load S · Criticality C2", "Load L · Criticality C2"))
        _, findings = check(self.doc)
        self.assertTrue(any(f["code"] == "estimate" for f in findings), findings)


class LeanExample(unittest.TestCase):
    def test_zero_budget_example_passes_with_the_lean_template(self):
        doc = os.path.join(os.path.dirname(EXAMPLE), "trailbook", "docs", "architecture", "trailbook", "DESIGN.md")
        code, out, _ = run("check_design_doc.py", doc, "--json")
        data = json.loads(out)
        self.assertEqual((code, data["errors"], data["warnings"]), (0, 0, 0))
        self.assertEqual(data["profile"]["depth"], "lean")


class GlossaryAndGuardrails(unittest.TestCase):
    def test_glossary_is_built_from_terms_in_use(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "DOC.md")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("# Doc\n\nWe keep a backup and set an RPO. Requests are retried with backoff.\n")
            code, out, _ = run("glossary.py", path)
            self.assertEqual(code, 0)
            self.assertIn("**Backup**", out)
            self.assertIn("RPO (recovery point objective)", out)
            self.assertNotIn("Kubernetes", out)

    def test_guardrails_block_is_inserted_once_and_scaled_to_criticality(self):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(os.path.join(EXAMPLE, "docs"), os.path.join(tmp, "docs"))
            design = os.path.join("docs", "architecture", "acme-booking")
            first = json.loads(run("agent_guardrails.py", "--design-dir", design, cwd=tmp)[1])
            second = json.loads(run("agent_guardrails.py", "--design-dir", design, cwd=tmp)[1])
            self.assertEqual((first["action"], second["action"]), ("created", "unchanged"))
            with open(os.path.join(tmp, "AGENTS.md"), encoding="utf-8") as fh:
                text = fh.read()
            self.assertEqual(text.count("system-design:guardrails:start"), 1)
            self.assertIn("ledger or audit entry", text)  # the C2 rules are present


if __name__ == "__main__":
    unittest.main()
