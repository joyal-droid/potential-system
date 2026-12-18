import json
import os
import tempfile
import unittest

from helpers import run

HEAD = "| # | Fact | Basis | Where | Checked |\n|---|---|---|---|---|\n"


def check(text, files=None, profile=None, *args):
    """Write a document and its project into a scratch folder, run the checker, return (exit code, report)."""
    with tempfile.TemporaryDirectory() as tmp:
        for rel, content in (files or {}).items():
            path = os.path.join(tmp, *rel.split("/"))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(content)
        if profile:
            os.makedirs(os.path.join(tmp, "docs", "architecture"))
            with open(os.path.join(tmp, "docs", "architecture", "project-profile.json"), "w", encoding="utf-8") as fh:
                json.dump(profile, fh)
        doc = os.path.join(tmp, "NOTE.md")
        with open(doc, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        code, out, err = run("check_evidence.py", doc, "--root", tmp, "--json", "--today", "2026-12-18", *args)
        return code, json.loads(out)["documents"][0]


def codes(report, level="error"):
    return [f["code"] for f in report["findings"] if f["level"] == level]


class Evidence(unittest.TestCase):
    def test_limits_and_versions_in_plain_sentences_are_noticed_and_ordinary_numbers_are_not(self):
        flagged = ["Latency stays under 200 ms.", "It handles 10,000 users.", "Rate limit is 60/min.", "Retention is 30 days.",
                   "The token expires after 15 minutes.", "PostgreSQL 17 is required.", "Up to 100 connections are allowed.", "Runs on Node 22.",
                   "Built with Go 1.24.", "Backups are kept for 7 days."]
        ordinary = ["We aim for 200 ms (our target).", "We will revisit at 1,000 users (our trigger).", "Chapter 3 explains this.", "See step 2 below.",
                    "It takes 3 people to review.", "It took 2 days to build.", "Go 2 steps back.", "There are 4 options."]
        for sentence in flagged:
            self.assertEqual(codes(check("# Note\n\n" + sentence + "\n")[1]), ["claim"], sentence)
        for sentence in ordinary:
            self.assertEqual(codes(check("# Note\n\n" + sentence + "\n")[1]), [], sentence)

    def test_a_comment_mark_inside_a_quote_cannot_hide_the_rows_after_it(self):
        files = {"NOTICE.md": "<!-- licence header\nreal text\n", "a.py": "x = 1\n"}
        text = ("## What we know\n\n" + HEAD +
                '| E1 | The notice starts with a comment | Seen | `NOTICE.md:1` "<!-- licence header" | |\n'
                '| E2 | A value is set | Seen | `a.py:1` "x = 1" | |\n')
        self.assertEqual(codes(check(text, files)[1]), [])
        self.assertEqual(codes(check(text.replace("x = 1\" |", "x = 2\" |"), files)[1]), ["quote"])  # the row after the mark is still checked
        self.assertEqual(codes(check(text.replace("licence header\"", "other words\""), files)[1]), ["quote"])

    def test_a_file_with_no_extension_or_with_a_space_in_its_name_can_be_cited(self):
        files = {"LICENSE": "MIT License\n\nCopyright (c) someone\n", "Play Game.bat": "@echo off\nrem Opens the newest build.\n"}
        text = ("## What we know\n\n" + HEAD +
                '| E1 | The licence is MIT | Seen | `LICENSE:1` "MIT License" | |\n'
                '| E2 | A launcher starts the game | Seen | `Play Game.bat` "Opens the newest build" | |\n')
        code, report = check(text, files)
        self.assertEqual(codes(report), [])
        code, report = check(text.replace("MIT License", "Apache License"), files)
        self.assertEqual(codes(report), ["quote"])
        code, report = check(text, {"README.md": "x\n"})  # the same document against another project
        self.assertEqual(codes(report), ["seen", "seen"])

    def test_a_document_whose_facts_are_all_tied_to_evidence_passes(self):
        text = ("The plan stores 8 GB [E3] and the timeout is set in code [E1].\n\n## What we know\n\n" + HEAD +
                '| E1 | The timeout is thirty seconds | Seen | `src/app.py:2` "timeout = 30" | |\n'
                "| E2 | The tests pass | Ran | `python -m unittest` printed OK | |\n"
                "| E3 | The plan includes 8 GB | Checked | https://provider.test/pricing | 2026-12-01 |\n"
                '| E4 | Two people review | Said | "it is me and Asha" | |\n')
        code, report = check(text, {"src/app.py": "import os\ntimeout = 30\n"})
        self.assertEqual((code, report["findings"]), (0, []))
        self.assertEqual(report["counts"]["confirmed"], 4)
        self.assertEqual(report["policy"], "refuse")

    def test_a_file_line_or_quotation_that_is_not_there_fails(self):
        rows = ('| E1 | A | Seen | `src/missing.py:3` | |\n'
                '| E2 | B | Seen | `src/app.py:40` | |\n'
                '| E3 | C | Seen | `src/app.py:1` "timeout = 99" | |\n'
                '| E4 | D | Seen | `src/App.py` | |\n')
        code, report = check("## What we know\n\n" + HEAD + rows, {"src/app.py": "timeout = 30\n"})
        self.assertEqual(code, 1)
        self.assertEqual(sorted(codes(report)), ["quote", "seen", "seen", "seen"])
        self.assertTrue(any("different capitals" in f["message"] for f in report["findings"]))

    def test_a_figure_with_no_confirming_row_is_refused_unless_the_owner_chose_labels(self):
        text = "Hosting costs $25 a month.\n"
        code, report = check(text)
        self.assertEqual((code, codes(report)), (1, ["claim"]))
        code, report = check(text, None, {"unverified_facts": "label"})
        self.assertEqual((code, codes(report), codes(report, "warning")), (0, [], ["claim"]))
        self.assertEqual(report["policy"], "label")
        code, report = check("We will spend at most $25 a month (our budget).\n")
        self.assertEqual((code, report["findings"]), (0, []))

    def test_a_practice_or_a_judgment_cannot_carry_a_figure(self):
        rows = ("| E1 | Backups should be tested by restoring | Practice | the provider's backup guide | |\n"
                "| E2 | The free plan allows 500 MB | Practice | common knowledge | |\n"
                "| E3 | It will cost $40 a month | Judgment | my estimate | |\n")
        code, report = check("## What we know\n\n" + HEAD + rows)
        self.assertEqual((code, sorted(codes(report))), (1, ["judgment", "practice"]))
        self.assertEqual((report["counts"]["practice"], report["counts"]["judgment"]), (2, 1))

    def test_a_checked_fact_needs_a_real_address_and_a_recent_date(self):
        rows = ("| E1 | A | Checked | the pricing page | 2026-12-01 |\n"
                "| E2 | B | Checked | https://example.com/pricing | 2026-12-01 |\n"
                "| E3 | C | Checked | https://provider.test/pricing | |\n"
                "| E4 | D | Checked | https://provider.test/pricing | 2027-03-01 |\n"
                "| E5 | E | Checked | https://provider.test/pricing | 2026-03-01 |\n")
        code, report = check("## What we know\n\n" + HEAD + rows)
        self.assertEqual((code, codes(report), codes(report, "warning")), (1, ["checked"] * 4, ["stale"]))
        code, _ = check("## What we know\n\n" + HEAD + rows.splitlines()[-1] + "\n")
        self.assertEqual(code, 0)
        code, _ = check("## What we know\n\n" + HEAD + rows.splitlines()[-1] + "\n", None, None, "--strict")
        self.assertEqual(code, 1)

    def test_something_recalled_from_memory_is_refused_by_default_and_labelled_on_request(self):
        doc = "## What we know\n\n" + HEAD + "| E1 | The plan pauses when idle | From memory | their pricing page | |\n"
        code, report = check(doc)
        self.assertEqual((code, codes(report)), (1, ["memory"]))
        code, report = check(doc, None, None, "--policy", "label")
        self.assertEqual((code, codes(report), report["counts"]["from_memory"]), (0, [], 1))

    def test_assumptions_and_gaps_must_be_usable_and_carry_no_figure(self):
        text = ("## What we are assuming\n\n| # | Assumption | If it is wrong | Cheapest way to check |\n|---|---|---|---|\n"
                "| A1 | Most use is in office hours | Night jobs compete with users | Read one week of logs |\n"
                "| A2 | Traffic stays under 50 requests per second | We outgrow the plan | Load test |\n"
                "| A3 | Users have accounts already | | |\n\n"
                "## What could not be confirmed\n\n| # | Missing | Where to confirm | What depends on it |\n|---|---|---|---|\n"
                "| U1 | The storage limit of the plan | The provider's pricing page | Where photos live |\n"
                "| U2 | Whether exports are allowed | | The exit plan |\n")
        code, report = check(text + "\nThe plan depends on [A1] and [U1], and on [E9].\n")
        self.assertEqual((code, sorted(codes(report))), (1, ["assumption", "assumption", "gap", "reference"]))
        self.assertEqual((report["counts"]["assumptions"], report["counts"]["not_confirmed"]), (3, 2))

    def test_a_secrets_file_may_be_named_and_never_quoted(self):
        files = {".env": "API_KEY=abc123\n"}
        code, report = check("## What we know\n\n" + HEAD + '| E1 | A key is configured | Seen | `.env` | |\n', files)
        self.assertEqual((code, report["findings"]), (0, []))
        code, report = check("## What we know\n\n" + HEAD + '| E1 | The key | Seen | `.env` "API_KEY=abc123" | |\n', files)
        self.assertEqual(code, 1)
        self.assertIn("secrets file", report["findings"][0]["message"])

    def test_ordinary_tables_and_code_blocks_are_left_alone(self):
        text = ("| Missing or weak | Why it matters |\n|---|---|\n| Backups | Nobody has restored one |\n\n"
                "```\nprice = $25 a month\n```\n")
        code, report = check(text)
        self.assertEqual((code, report["findings"]), (0, []))

    def test_every_file_named_in_the_text_can_be_required_to_exist(self):
        text = "Change `src/app.py` and add `src/billing.py` (new). Then update `src/gone.py`.\n"
        code, report = check(text, {"src/app.py": "x = 1\n"}, None, "--paths", "all")
        self.assertEqual((code, codes(report)), (1, ["path"]))
        self.assertIn("src/gone.py", report["findings"][0]["message"])


if __name__ == "__main__":
    unittest.main()
