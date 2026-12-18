"""The scripts must behave the same on Linux, macOS and Windows, whatever the console, folder names or line endings."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from helpers import EXAMPLE_DESIGN, ROOT, run

from atlaslib import page

TRAIL_DESIGN = os.path.join(ROOT, "examples", "trailbook", "docs", "architecture", "trailbook")


def python(*args, cwd=None):
    done = subprocess.run([sys.executable, *args], capture_output=True, encoding="utf-8", errors="replace", cwd=cwd)
    return done.returncode, done.stdout, done.stderr


class Console(unittest.TestCase):
    def test_output_survives_a_console_that_is_not_utf8(self):
        """Piped output on Windows uses a legacy code page. Simulate the strictest one and expect no crash."""
        env = dict(os.environ, PYTHONIOENCODING="ascii:strict")
        design = os.path.join(EXAMPLE_DESIGN, "DESIGN.md")
        commands = [("check_design_doc.py", design), ("glossary.py", design), ("glossary.py", design, "--list"), ("atlas.py", "kinds"),
                    ("estimate.py", "--input", os.path.join(EXAMPLE_DESIGN, "design-inputs.json"), "--format", "md"),
                    ("scan_repo.py", os.path.join(ROOT, "examples", "acme-booking"))]
        for command in commands:
            code, out, err = run(*command, env=env)
            self.assertEqual(code, 0, (command[0], err[-400:]))
            self.assertNotIn("UnicodeEncodeError", err, command[0])
        code, out, _ = run("check_design_doc.py", design, env=env)
        self.assertIn("\u00b7", out, "non-ASCII characters should arrive intact as UTF-8")


class Paths(unittest.TestCase):
    def test_saved_report_holds_no_machine_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(TRAIL_DESIGN, os.path.join(tmp, "design"))
            atlas = os.path.join(tmp, "design", "atlas")
            report = page.build(os.path.join(atlas, "system.atlas.json"), browser=False)
            self.assertEqual(report["errors"], [])
            with open(os.path.join(atlas, "atlas-report.json"), encoding="utf-8") as fh:
                text = fh.read()
            saved = json.loads(text)
            self.assertEqual((saved["model"], saved["out"]), ("system.atlas.json", "."))
            for marker in (tmp, os.path.realpath(tmp), os.path.expanduser("~"), "\\\\"):
                self.assertNotIn(marker, text)

    def test_committed_reports_hold_no_machine_paths(self):
        for base, _, names in os.walk(ROOT):
            if ".git" in base.split(os.sep):
                continue
            for name in names:
                if name == "atlas-report.json":
                    with open(os.path.join(base, name), encoding="utf-8") as fh:
                        saved = json.load(fh)
                    self.assertEqual(saved["out"], ".", os.path.join(base, name))
                    self.assertFalse(os.path.isabs(saved["model"]), os.path.join(base, name))
                    self.assertNotIn("/home/", json.dumps(saved))

    def test_generated_files_use_unix_line_endings_everywhere(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _, err = run("scaffold.py", "init", "--name", "Line Endings", "--load", "S", "--criticality", "C1", "--team", "T0", "--budget", "B1", cwd=tmp)
            self.assertEqual(code, 0, err)
            written = [os.path.join(base, name) for base, _, names in os.walk(tmp) for name in names]
            self.assertGreater(len(written), 3)
            for path in written:
                with open(path, "rb") as fh:
                    self.assertNotIn(b"\r", fh.read(), path)

    def test_a_folder_name_with_spaces_and_symbols_still_opens_in_the_browser(self):
        if not page.find_browser():
            self.skipTest("no Chrome, Chromium or Edge installed")
        with tempfile.TemporaryDirectory() as tmp:
            design = os.path.join(tmp, "my project #1 (draft) 100%", "design")
            shutil.copytree(TRAIL_DESIGN, design)
            report = page.build(os.path.join(design, "atlas", "system.atlas.json"))
            self.assertEqual(report["gates"].get("browser"), "pass", report.get("browser_detail"))
            self.assertTrue(os.path.isfile(os.path.join(design, "atlas", "preview.png")))
            self.assertIn("preview.png", report["files"])


class Browser(unittest.TestCase):
    def test_browsers_are_found_where_windows_and_macos_install_them(self):
        with tempfile.TemporaryDirectory() as tmp:
            edge = os.path.join(tmp, "x86", "Microsoft", "Edge", "Application", "msedge.exe")
            os.makedirs(os.path.dirname(edge))
            open(edge, "w").close()
            apps = os.path.join(tmp, "Applications")  # stands in for the real folder, so a browser installed on this machine is not found
            with mock.patch.object(page.shutil, "which", return_value=None), mock.patch.object(page, "MAC_ROOTS", (apps,)):
                self.assertEqual(page.find_browser({"PROGRAMFILES": os.path.join(tmp, "none"), "PROGRAMFILES(X86)": os.path.join(tmp, "x86")}), edge)
                self.assertIsNone(page.find_browser({"PROGRAMFILES": os.path.join(tmp, "none")}))
                mac = os.path.join(apps, "Google Chrome.app", "Contents", "MacOS", "Google Chrome")
                os.makedirs(os.path.dirname(mac))
                open(mac, "w").close()
                self.assertEqual(page.find_browser({}), mac)

    def test_a_named_browser_overrides_the_search(self):
        with tempfile.TemporaryDirectory() as tmp:
            chosen = os.path.join(tmp, "my-browser")
            open(chosen, "w").close()
            self.assertEqual(page.find_browser({"ATLAS_BROWSER": chosen}), chosen)
            self.assertIsNone(page.find_browser({"ATLAS_BROWSER": os.path.join(tmp, "missing-browser-name")}))

    def test_a_browser_that_returns_nothing_is_reported_as_skipped_not_as_a_broken_page(self):
        silent = subprocess.CompletedProcess([], 1, stdout="", stderr="could not start")
        with mock.patch.object(page, "find_browser", return_value="browser"), mock.patch.object(page.subprocess, "run", return_value=silent):
            result = page.browser_check(os.path.join(EXAMPLE_DESIGN, "atlas", "index.html"))
        self.assertEqual(result["status"], "skipped", result)
        self.assertIn("could not start", result["detail"])


class LineEndings(unittest.TestCase):
    def crlf_copy(self, source, target):
        with open(source, encoding="utf-8") as fh:
            text = fh.read()
        with open(target, "w", encoding="utf-8", newline="\r\n") as fh:
            fh.write(text)

    def assert_only(self, path, ending):
        with open(path, "rb") as fh:
            data = fh.read()
        if ending == "\r\n":
            self.assertGreater(data.count(b"\r\n"), 10, path)
            self.assertEqual(data.count(b"\n"), data.count(b"\r\n"), f"{path} has mixed line endings")
        else:
            self.assertNotIn(b"\r", data, path)

    def test_editing_a_document_keeps_its_line_endings(self):
        for ending in ("\r\n", "\n"):
            with tempfile.TemporaryDirectory() as tmp:
                design = os.path.join(tmp, "docs", "architecture", "acme-booking")
                shutil.copytree(EXAMPLE_DESIGN, design)
                doc = os.path.join(design, "DESIGN.md")
                if ending == "\r\n":
                    self.crlf_copy(os.path.join(EXAMPLE_DESIGN, "DESIGN.md"), doc)
                code, _, err = run("glossary.py", doc, "--write")
                self.assertEqual(code, 0, err)
                self.assert_only(doc, ending)
                agents = os.path.join(tmp, "AGENTS.md")
                with open(agents, "w", encoding="utf-8", newline=ending) as fh:
                    fh.write("# Notes for agents\n\n" + "Keep changes small.\n" * 12)
                for _ in range(2):  # insert, then refresh
                    code, _, err = run("agent_guardrails.py", "--design-dir", os.path.join("docs", "architecture", "acme-booking"), cwd=tmp)
                    self.assertEqual(code, 0, err)
                self.assert_only(agents, ending)
                with open(agents, encoding="utf-8") as fh:
                    self.assertEqual(fh.read().count("system-design:guardrails:start"), 1)

    def test_a_document_with_windows_line_endings_checks_the_same(self):
        with tempfile.TemporaryDirectory() as tmp:
            design = os.path.join(tmp, "docs", "architecture", "acme-booking")
            shutil.copytree(EXAMPLE_DESIGN, design)
            shutil.copy(os.path.join(os.path.dirname(EXAMPLE_DESIGN), "project-profile.json"), os.path.dirname(design))
            before = run("check_design_doc.py", os.path.join(design, "DESIGN.md"), "--json")[1]
            for name in ("DESIGN.md", "RUNBOOK.md"):
                self.crlf_copy(os.path.join(EXAMPLE_DESIGN, name), os.path.join(design, name))
            after = run("check_design_doc.py", os.path.join(design, "DESIGN.md"), "--json")[1]
            self.assertEqual(json.loads(before)["findings"], json.loads(after)["findings"])


class Examples(unittest.TestCase):
    def test_committed_examples_match_a_fresh_build(self):
        code, out, err = python(os.path.join(ROOT, "tools", "build_examples.py"), "--check")
        self.assertEqual(code, 0, out + err)


class Installer(unittest.TestCase):
    def install(self, *args):
        return python(os.path.join(ROOT, "install.py"), *args)

    def test_copies_replaces_its_own_folders_and_leaves_others_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, err = self.install("--project", tmp, "--only", "system-design,stack-advisor")
            self.assertEqual(code, 0, out + err)
            skills = os.path.join(tmp, ".claude", "skills")
            self.assertEqual(sorted(os.listdir(skills)), ["stack-advisor", "system-design"])
            self.assertTrue(os.path.isfile(os.path.join(skills, "system-design", "scripts", "atlas.py")))
            self.assertFalse(os.path.exists(os.path.join(skills, "system-design", "evals")))
            marker = os.path.join(skills, "system-design", "stale.txt")
            open(marker, "w").close()
            self.assertEqual(self.install("--project", tmp, "--only", "system-design")[0], 0)
            self.assertFalse(os.path.exists(marker), "a second install replaces the skill's own folder")
            foreign = os.path.join(skills, "code-quality")
            os.makedirs(foreign)
            with open(os.path.join(foreign, "notes.txt"), "w", encoding="utf-8") as fh:
                fh.write("mine")
            code, out, err = self.install("--project", tmp, "--only", "code-quality")
            self.assertEqual(code, 1, out + err)
            self.assertIn("skipped code-quality", out)
            self.assertEqual(os.listdir(foreign), ["notes.txt"])

    def test_unknown_names_and_missing_projects_are_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(self.install("--project", tmp, "--only", "no-such-skill")[0], 2)
            self.assertEqual(self.install("--project", os.path.join(tmp, "missing"))[0], 2)
            self.assertEqual(os.listdir(tmp), [])

    def test_linking_works_or_falls_back_to_copying(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, err = self.install("--dir", os.path.join(tmp, "skills"), "--link", "--only", "system-atlas")
            self.assertEqual(code, 0, out + err)
            self.assertRegex(out, r"linked system-atlas|copied instead")
            self.assertTrue(os.path.isfile(os.path.join(tmp, "skills", "system-atlas", "SKILL.md")))
            self.assertEqual(self.install("--dir", os.path.join(tmp, "skills"), "--only", "system-atlas")[0], 0)
            self.assertFalse(os.path.islink(os.path.join(tmp, "skills", "system-atlas")))
            self.assertTrue(os.path.isfile(os.path.join(ROOT, "skills", "system-atlas", "SKILL.md")), "the link's target is untouched")


if __name__ == "__main__":
    unittest.main()
