import json
import os
import shutil
import tempfile
import unittest

from helpers import EXAMPLE, EXAMPLE_DESIGN, ROOT, run

RECORD = """# 0001. Keep each customer's data in its own schema

- Status: accepted
- Date: 2026-12-18
- Decided by: the founder

## Context

Several customers will share one database, and their data must stay apart.

## What matters

Safety of customer data first, then cost.

## Options

### Option A: one schema for each customer

Separates the data at the database level [E1].

### Option B: shared tables

Cheaper to run, and every query must filter by customer.

### Do nothing, or decide later

Not possible: the first customer's data arrives next.

## Decision

We will give each customer a schema of their own.

## Consequences

Migrations run once for each customer.

## What could go wrong

A migration fails half way. We will run them in a loop that can be resumed.

## What would change this

More customers than one database can hold as separate schemas.

## What we know

| # | Fact | Basis | Where | Checked |
|---|---|---|---|---|
| E1 | The schema is chosen when the connection opens | Seen | `src/db.py:1` "search_path" | |

## What we are assuming

| # | Assumption | If it is wrong | Cheapest way to check |
|---|---|---|---|
| A1 | Customers number in the tens for now | Schema count becomes a burden | Ask the founder each quarter |

## What could not be confirmed

| # | Missing | Where to confirm | What depends on it |
|---|---|---|---|
"""

BRIEF = """# Loaf: what we are building first

- Status: draft
- Date: 2026-12-18

## The customer

One neighbourhood bakery that takes orders by phone [E1].

## The problem

Orders written on paper get lost before the morning bake [E1].

## What they do today

A paper pad by the phone, copied out each evening.

## The first version

### The one journey

1. A customer places an order on a web page.
2. The baker confirms it.
3. The morning list shows what to bake.

### Must have

- Order, confirm, morning list.

### By hand for now

- We phone customers ourselves when an order cannot be met.

## Not now

| Item | Why not now | What would bring it back |
|---|---|---|
| Paying online | One journey first | The bakery uses the morning list every day |

## Time we are willing to spend

Six weeks (our budget). If it runs out we stop and reconsider.

## What success looks like

The baker opens the morning list daily (our target).

## Decisions this forces

| Decision | Why it is hard to undo | Decide by | Record |
|---|---|---|---|
| Whether orders are tied to a customer account | Other parts will come to rely on it | Before a second bakery joins | not yet |

## What we know

| # | Fact | Basis | Where | Checked |
|---|---|---|---|---|
| E1 | Paper orders get lost | Said | "we lost three orders last Saturday" (the owner, describing last week) | |

## What we are assuming

| # | Assumption | Kind | If it is wrong | Cheapest way to check | Pass mark |
|---|---|---|---|---|---|
| A1 | The baker wants a morning list | desirability | Nobody opens the page | Send the list by hand for a week | Opened on four days of five |

## What could not be confirmed

| # | Missing | Where to confirm | What depends on it |
|---|---|---|---|
"""


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def read(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return fh.read()


class Decisions(unittest.TestCase):
    def project(self, tmp, record=RECORD):
        write(os.path.join(tmp, "src", "db.py"), "SET search_path TO customer\n")
        write(os.path.join(tmp, "docs", "decisions", "0001-keep-each-customers-data-in-its-own-schema.md"), record)
        self.assertEqual(run("decisions.py", "index", cwd=tmp)[0], 0)

    def check(self, tmp, *args):
        code, out, err = run("decisions.py", "check", "--root", tmp, "--today", "2026-12-18", "--json", *args, cwd=tmp)
        report = json.loads(out)
        return code, [f["message"] for item in report["records"] for f in item["findings"] if f["level"] == "error"]

    def test_new_numbers_the_records_and_keeps_the_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, err = run("decisions.py", "new", "Keep each customer's data in its own schema", "--date", "2026-12-18", cwd=tmp)
            self.assertEqual((code, out.strip()), (0, "docs/decisions/0001-keep-each-customers-data-in-its-own-schema.md"), err)
            self.assertEqual(run("decisions.py", "new", "Rent the sign-in service", "--date", "2026-12-18", cwd=tmp)[0], 0)
            index = read(os.path.join(tmp, "docs", "decisions", "README.md"))
            self.assertIn("| [0002](0002-rent-the-sign-in-service.md) | Rent the sign-in service | proposed |", index)
            self.assertNotIn("\r", index)
            code, errors = self.check(tmp)
            self.assertEqual(code, 1)  # an unfilled template is not a decision
            self.assertTrue(any("template guidance" in e for e in errors))

    def test_a_complete_record_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.project(tmp)
            self.assertEqual(self.check(tmp), (0, []))

    def test_check_catches_what_makes_a_record_useless(self):
        cases = {
            "fewer than two options": RECORD.replace("### Option B: shared tables\n\nCheaper to run, and every query must filter by customer.\n\n", "").replace(
                "### Do nothing, or decide later\n\nNot possible: the first customer's data arrives next.\n\n", ""),
            "status is 'done'": RECORD.replace("Status: accepted", "Status: done"),
            "must name the record that replaces it": RECORD.replace("Status: accepted", "Status: superseded by 0009"),
            "still says 'Not decided yet'": RECORD.replace("We will give each customer a schema of their own.", "Not decided yet."),
            "missing the section '## What would change this'": RECORD.replace("## What would change this", "## Later"),
            "that text is not in the file": RECORD.replace('"search_path"', '"tenant_id"'),
            "a price is stated without a confirmed basis": RECORD.replace("Cheaper to run,", "Costs $20 a month less,"),
        }
        for expected, record in cases.items():
            with self.subTest(expected=expected), tempfile.TemporaryDirectory() as tmp:
                self.project(tmp, record)
                code, errors = self.check(tmp)
                self.assertEqual(code, 1)
                self.assertTrue(any(expected in e for e in errors), errors)

    def test_a_stale_index_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.project(tmp)
            path = os.path.join(tmp, "docs", "decisions", "0001-keep-each-customers-data-in-its-own-schema.md")
            write(path, read(path).replace("Status: accepted", "Status: proposed"))
            code, errors = self.check(tmp)
            self.assertEqual((code, errors), (1, ["the index is out of date: run 'decisions.py index'"]))

    def test_quick_calls_are_added_and_the_file_keeps_its_line_endings(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.project(tmp)
            index = os.path.join(tmp, "docs", "decisions", "README.md")
            windows = read(index).replace("\n", "\r\n")
            with open(index, "w", encoding="utf-8", newline="") as fh:
                fh.write(windows)
            for what in ("Use the built-in date picker", "Name the table | orders"):
                self.assertEqual(run("decisions.py", "quick", what, "--why", "simplest", "--undo", "rename it", cwd=tmp)[0], 0)
            text = read(index)
            self.assertEqual(text.count("\r\n"), text.count("\n"))
            self.assertIn("| Use the built-in date picker | simplest | rename it |\r\n| Name the table / orders | simplest | rename it |", text)
            self.assertEqual(self.check(tmp), (0, []))

    def test_records_made_by_the_design_scaffold_can_be_listed_and_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(EXAMPLE, os.path.join(tmp, "acme"))
            folder = os.path.relpath(EXAMPLE_DESIGN, EXAMPLE)
            code, out, _ = run("decisions.py", "check", "--dir", os.path.join(folder, "adr"), "--claims", "off", cwd=os.path.join(tmp, "acme"))
            self.assertEqual(code, 0, out)
            self.assertIn("there is no index", out)
            self.assertEqual(run("decisions.py", "index", "--dir", os.path.join(folder, "adr"), cwd=os.path.join(tmp, "acme"))[0], 0)
            self.assertIn("| Use a modular monolith | Accepted |", read(os.path.join(tmp, "acme", folder, "adr", "README.md")))


    def test_this_repository_keeps_its_own_decisions_with_these_tools(self):
        code, out, err = run("decisions.py", "check", "--dir", os.path.join("docs", "decisions"), "--root", ROOT, "--today", "2026-12-18", cwd=ROOT)
        self.assertEqual(code, 0, out + err)
        self.assertIn("0 error(s), 0 warning(s)", out)


class ProductBrief(unittest.TestCase):
    def check(self, tmp, brief):
        write(os.path.join(tmp, "docs", "product", "PRODUCT.md"), brief)
        code, out, err = run("product.py", "check", "--root", tmp, "--today", "2026-12-18", "--json", cwd=tmp, skill="product-shaping")
        return code, [f["message"] for f in json.loads(out)["findings"] if f["level"] == "error"]

    def test_init_writes_the_template_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, _ = run("product.py", "init", "--name", "Loaf", "--date", "2026-12-18", cwd=tmp, skill="product-shaping")
            self.assertEqual((code, out.strip()), (0, "docs/product/PRODUCT.md"))
            self.assertEqual(run("product.py", "init", "--name", "Loaf", cwd=tmp, skill="product-shaping")[0], 2)
            code, _, _ = run("product.py", "check", "--root", tmp, cwd=tmp, skill="product-shaping")
            self.assertEqual(code, 1)

    def test_a_complete_brief_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(self.check(tmp, BRIEF), (0, []))

    def test_check_catches_a_brief_that_has_not_been_scoped(self):
        cases = {
            "with no event that would bring it back": BRIEF.replace("| The bakery uses the morning list every day |", "| |"),
            "lists nothing": BRIEF.replace("| Paying online | One journey first | The bakery uses the morning list every day |\n", ""),
            "set the pass mark": BRIEF.replace("| Opened on four days of five |", "| |"),
            "the kind should be one of": BRIEF.replace("| desirability |", "| important |"),
            "numbered steps": BRIEF.replace("1. A customer", "A customer").replace("2. The baker", "The baker").replace("3. The morning", "The morning"),
            "'## The customer' is empty": BRIEF.replace("One neighbourhood bakery that takes orders by phone [E1].", ""),
            "a percentage is stated without a confirmed basis": BRIEF.replace("A paper pad by the phone, copied out each evening.", "A paper pad, with 30% of orders wrong."),
        }
        for expected, brief in cases.items():
            with self.subTest(expected=expected), tempfile.TemporaryDirectory() as tmp:
                code, errors = self.check(tmp, brief)
                self.assertEqual(code, 1)
                self.assertTrue(any(expected in e for e in errors), errors)


    def test_this_repository_scoped_its_own_feature_with_this_skill(self):
        code, out, err = run("product.py", "check", "--root", ROOT, "--today", "2026-12-18", cwd=ROOT, skill="product-shaping")
        self.assertEqual(code, 0, out + err)


class AgentRules(unittest.TestCase):
    def block(self, tmp, *args):
        code, out, err = run("agent_guardrails.py", "--print", "--name", "Desk", *args, cwd=tmp)
        self.assertEqual(code, 0, err)
        return out

    def test_the_rules_can_be_written_before_there_is_a_design(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = self.block(tmp)
            for expected in ("Working agreement for coding agents: Desk", "leave the value out", "hard or costly to undo", "`docs/decisions/`",
                             "the regulator's own register", "Never sign up, pay", "the \"Not now\" list in `docs/product/PRODUCT.md`"):
                self.assertIn(expected, out)
            for absent in ("DESIGN.md", "{{", "BEGIN:", "Sizing profile", "from memory", "Deliberately not built", "Stay inside the design"):
                self.assertNotIn(absent, out)

    def test_the_softer_setting_changes_the_rule_agents_are_given(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(os.path.join(tmp, "docs", "architecture", "project-profile.json"), json.dumps({"unverified_facts": "label"}))
            out = self.block(tmp)
            self.assertIn("(from memory, not checked)", out)
            self.assertNotIn("Do not offer a likely value", out)

    def test_with_a_design_the_rules_point_at_it(self):
        out = self.block(ROOT, "--design-dir", os.path.relpath(EXAMPLE_DESIGN, ROOT))
        self.assertIn("/adr/` before the work starts", out)
        self.assertIn("Sizing profile: Load S", out)
        self.assertIn("2. Stay inside the design.", out)
        self.assertNotIn("`docs/decisions/`", out)


if __name__ == "__main__":
    unittest.main()
