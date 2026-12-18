import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

from helpers import ROOT

SKILL = os.path.join(ROOT, "skills", "project-memory")
INSIDE = ".claude/skills/project-memory/scripts/memory.py"


def project(tmp):
    """A scratch project with the skill inside it, the way a connected project has it."""
    shutil.copytree(SKILL, os.path.join(tmp, ".claude", "skills", "project-memory"), ignore=shutil.ignore_patterns("evals", "__pycache__"))
    return tmp


def run(tmp, *args):
    done = subprocess.run([sys.executable, os.path.join(tmp, *INSIDE.split("/")), *args], capture_output=True, encoding="utf-8", errors="replace", cwd=tmp)
    return done.returncode, done.stdout, done.stderr


def read(tmp, rel):
    with open(os.path.join(tmp, *rel.split("/")), encoding="utf-8", newline="") as fh:
        return fh.read()


def write(tmp, rel, text):
    path = os.path.join(tmp, *rel.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def errors(tmp, *args):
    code, out, _ = run(tmp, "check", "--json", *args)
    report = json.loads(out)
    return code, [f["message"] for f in report["findings"] if f["level"] == "error"], [f["message"] for f in report["findings"] if f["level"] == "warning"]


class Connect(unittest.TestCase):
    def test_connecting_keeps_everything_the_project_already_had(self):
        with tempfile.TemporaryDirectory() as tmp:
            project(tmp)
            write(tmp, "AGENTS.md", "# Our rules\r\n\r\nUse tabs.\r\n")
            write(tmp, "CLAUDE.md", "# Claude notes\n\nPrefer small commits.\n")
            write(tmp, ".claude/settings.json", json.dumps({"permissions": {"deny": ["Bash(rm *)"]}, "hooks": {"PostToolUse": [{"matcher": "Edit", "hooks": [{"type": "command", "command": "lint"}]}]}}))
            code, out, err = run(tmp, "init", "--name", "Demo")
            self.assertEqual(code, 0, err)
            agents = read(tmp, "AGENTS.md")
            self.assertTrue(agents.startswith("# Our rules\r\n\r\nUse tabs.\r\n"))
            self.assertEqual(agents.count("\r\n"), agents.count("\n"))  # the file keeps its own line endings
            for marker in ("system-design:guardrails:start", "system-design:memory:start", "Working agreement for coding agents: Demo", "## Project memory"):
                self.assertIn(marker, agents)
            claude = read(tmp, "CLAUDE.md")
            self.assertTrue(claude.startswith("# Claude notes\n\nPrefer small commits.\n"))
            self.assertEqual(claude.count("@AGENTS.md"), 1)
            settings = json.loads(read(tmp, ".claude/settings.json"))
            self.assertEqual(settings["permissions"], {"deny": ["Bash(rm *)"]})
            self.assertEqual(settings["hooks"]["PostToolUse"][0]["hooks"][0]["command"], "lint")
            command = settings["hooks"]["SessionStart"][0]["hooks"][0]["command"]
            self.assertEqual(command, 'python3 "$CLAUDE_PROJECT_DIR/' + INSIDE + '" hook')
            before = {rel: read(tmp, rel) for rel in ("AGENTS.md", "CLAUDE.md", ".claude/settings.json", "docs/memory/MEMORY.md", "docs/memory/LOG.md")}
            self.assertEqual(run(tmp, "init", "--name", "Demo")[0], 0)
            self.assertEqual(before, {rel: read(tmp, rel) for rel in before})  # connecting twice changes nothing
            self.assertEqual(errors(tmp)[:2], (0, []))

    def test_a_project_with_no_claude_file_gets_one_that_imports_the_shared_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            project(tmp)
            self.assertEqual(run(tmp, "init")[0], 0)
            self.assertIn("\n@AGENTS.md\n", read(tmp, "CLAUDE.md"))
        with tempfile.TemporaryDirectory() as tmp:
            project(tmp)
            self.assertEqual(run(tmp, "init", "--no-claude-md", "--no-hook")[0], 0)
            self.assertFalse(os.path.exists(os.path.join(tmp, "CLAUDE.md")))
            self.assertFalse(os.path.exists(os.path.join(tmp, ".claude", "settings.json")))
            self.assertIn("## Project memory", read(tmp, "AGENTS.md"))

    def test_a_settings_file_that_cannot_be_parsed_is_left_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            project(tmp)
            write(tmp, ".claude/settings.json", "{ not json")
            code, out, _ = run(tmp, "init")
            self.assertEqual(code, 0)
            self.assertIn("left alone", out)
            self.assertEqual(read(tmp, ".claude/settings.json"), "{ not json")

    def test_a_read_only_instruction_file_is_refused_plainly_and_nothing_is_half_done(self):
        with tempfile.TemporaryDirectory() as tmp:
            project(tmp)
            write(tmp, "AGENTS.md", "# Our rules\n\nKeep it simple.\n")
            path = os.path.join(tmp, "AGENTS.md")
            os.chmod(path, stat.S_IREAD)
            try:
                if os.access(path, os.W_OK):
                    self.skipTest("this user can write a read-only file")
                code, out, err = run(tmp, "init")
                self.assertEqual(code, 1)
                self.assertIn("AGENTS.md cannot be written (read-only). Nothing was changed.", err)
                self.assertNotIn("Traceback", err)
                self.assertFalse(os.path.exists(os.path.join(tmp, "docs", "memory")))
                self.assertFalse(os.path.exists(os.path.join(tmp, "CLAUDE.md")))
            finally:
                os.chmod(path, stat.S_IREAD | stat.S_IWRITE)
            code, out, err = run(tmp, "init")
            self.assertEqual(code, 0, err)
            self.assertIn("Keep it simple.", read(tmp, "AGENTS.md"))

    def test_a_second_file_that_is_a_link_to_the_first_is_left_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            project(tmp)
            write(tmp, "AGENTS.md", "# Our rules\n")
            try:
                os.symlink("AGENTS.md", os.path.join(tmp, "CLAUDE.md"))
            except (OSError, NotImplementedError):
                self.skipTest("links cannot be made here")
            code, out, err = run(tmp, "init")
            self.assertEqual(code, 0, err)
            self.assertTrue(os.path.islink(os.path.join(tmp, "CLAUDE.md")))
            self.assertNotIn("@AGENTS.md", read(tmp, "AGENTS.md"))  # the shared file must not import itself
            code, out, err = run(tmp, "check")
            self.assertEqual(code, 0, out + err)

    def test_instructions_that_are_a_link_to_another_document_are_not_written_through(self):
        with tempfile.TemporaryDirectory() as tmp:
            project(tmp)
            write(tmp, "README", "The project.\n")
            try:
                os.symlink("README", os.path.join(tmp, "AGENTS.md"))
            except (OSError, NotImplementedError):
                self.skipTest("links cannot be made here")
            code, out, err = run(tmp, "init")
            self.assertEqual(code, 1)
            self.assertIn("AGENTS.md is a link to README", err)
            self.assertEqual(read(tmp, "README"), "The project.\n")
            self.assertFalse(os.path.exists(os.path.join(tmp, "docs", "memory")))
            os.remove(os.path.join(tmp, "AGENTS.md"))
            write(tmp, "AI-AGENTS.md", "# Shared rules\n")  # both names linked to one shared instructions file: written through
            os.symlink("AI-AGENTS.md", os.path.join(tmp, "AGENTS.md"))
            os.symlink("AI-AGENTS.md", os.path.join(tmp, "CLAUDE.md"))
            code, out, err = run(tmp, "init")
            self.assertEqual(code, 0, err)
            self.assertIn("# Shared rules", read(tmp, "AI-AGENTS.md"))
            self.assertIn("Project memory", read(tmp, "AI-AGENTS.md"))
            self.assertNotIn("@AGENTS.md", read(tmp, "AI-AGENTS.md"))
            self.assertEqual(run(tmp, "check")[0], 0)

    def test_two_copies_of_the_skill_agree_on_the_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            done = subprocess.run([sys.executable, os.path.join(ROOT, "install.py"), "--project", tmp, "--target", "all", "--only", "project-memory", "--connect"],
                                  capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(done.returncode, 0, done.stderr)
            for folder in (".claude", ".agents"):
                script = os.path.join(tmp, folder, "skills", "project-memory", "scripts", "memory.py")
                check = subprocess.run([sys.executable, script, "check", "--root", tmp], capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(check.returncode, 0, folder + ": " + check.stdout)

    def test_one_importing_file_is_enough_when_a_project_has_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            project(tmp)
            write(tmp, "CLAUDE.md", "# Notes for Claude\n")
            write(tmp, ".claude/CLAUDE.md", "# More notes\n")
            self.assertEqual(run(tmp, "init")[0], 0)
            code, out, err = run(tmp, "check")
            self.assertEqual(code, 0, out + err)

    def test_a_skills_link_to_a_shared_folder_not_made_yet_is_followed_inside_the_project_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, ".claude"))
            try:
                os.symlink(os.path.join("..", ".agents", "skills"), os.path.join(tmp, ".claude", "skills"), target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("links cannot be made here")
            done = subprocess.run([sys.executable, os.path.join(ROOT, "install.py"), "--project", tmp, "--only", "project-memory", "--connect"],
                                  capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            self.assertTrue(os.path.isfile(os.path.join(tmp, ".agents", "skills", "project-memory", "SKILL.md")))
            self.assertTrue(os.path.islink(os.path.join(tmp, ".claude", "skills")))
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as elsewhere:
            os.makedirs(os.path.join(tmp, ".claude"))
            os.symlink(os.path.join(elsewhere, "missing"), os.path.join(tmp, ".claude", "skills"), target_is_directory=True)
            done = subprocess.run([sys.executable, os.path.join(ROOT, "install.py"), "--project", tmp, "--only", "project-memory"],
                                  capture_output=True, text=True, encoding="utf-8")
            self.assertNotEqual(done.returncode, 0)
            self.assertFalse(os.path.exists(os.path.join(elsewhere, "missing")))  # nothing is made outside the project

    def test_the_installer_can_connect_a_project_in_one_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            done = subprocess.run([sys.executable, os.path.join(ROOT, "install.py"), "--project", tmp, "--connect", "--name", "Demo"], capture_output=True, encoding="utf-8", errors="replace")
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            self.assertIn("Connected.", done.stdout)
            agents = read(tmp, "AGENTS.md")
            self.assertIn("`.claude/skills/` (code-quality, decision-advisor, product-shaping, project-memory,", agents)
            self.assertEqual(errors(tmp)[:2], (0, []))
            refused = subprocess.run([sys.executable, os.path.join(ROOT, "install.py"), "--global", "--connect"], capture_output=True, encoding="utf-8")
            self.assertEqual(refused.returncode, 2)


class Memory(unittest.TestCase):
    def connected(self, tmp):
        project(tmp)
        self.assertEqual(run(tmp, "init", "--name", "Demo")[0], 0)
        return tmp

    def test_instructions_notes_and_lessons_reach_the_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.connected(tmp)
            self.assertEqual(run(tmp, "rule", "Keep customer names out of the public site", "--why", "promised to the first customer", "--date", "2026-12-17")[0], 0)
            self.assertEqual(run(tmp, "note", "Set up sign-in", "--done", "Email sign-in", "--date", "2026-12-17")[0], 0)
            self.assertEqual(run(tmp, "note", "Shipped password reset", "--done", "Reset by email", "--next", "Invite a teammate", "--open", "Which email provider", "--date", "2026-12-18")[0], 0)
            self.assertEqual(run(tmp, "lesson", "Run the migration on a copy first", "--date", "2026-12-18")[0], 0)
            agents = read(tmp, "AGENTS.md")
            for expected in ("- 2026-12-17: Keep customer names out of the public site. Why: promised to the first customer",
                             "**Where the work stands** (2026-12-18: Shipped password reset)", "- Next: Invite a teammate", "- Open: Which email provider",
                             "Before that: 2026-12-17 Set up sign-in.", "- 2026-12-18: Run the migration on a copy first"):
                self.assertIn(expected, agents)
            log = read(tmp, "docs/memory/LOG.md")
            self.assertLess(log.index("Shipped password reset"), log.index("Set up sign-in"))  # newest first
            code, out, _ = run(tmp, "status")
            self.assertIn(out.strip(), agents)
            self.assertEqual(errors(tmp), (0, [], []))
            self.assertEqual(run(tmp, "rule", "x", "--date", "18 December")[0], 2)

    def test_the_session_start_command_is_silent_when_current_and_speaks_when_stale(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.connected(tmp)
            self.assertEqual(run(tmp, "hook"), (0, "", ""))
            write(tmp, "docs/memory/MEMORY.md", read(tmp, "docs/memory/MEMORY.md").replace("## Lessons", "- 2026-12-18: Ask before deleting data\n\n## Lessons"))
            code, out, _ = run(tmp, "hook")
            self.assertEqual(code, 0)
            self.assertTrue(out.startswith("The project memory summary in AGENTS.md is out of date."))
            self.assertIn("Ask before deleting data", out)
            self.assertEqual(errors(tmp)[1], ["the memory summary in AGENTS.md is out of date: run 'memory.py sync'"])
            self.assertEqual(run(tmp, "sync")[0], 0)
            self.assertEqual(run(tmp, "hook"), (0, "", ""))
        with tempfile.TemporaryDirectory() as tmp:
            project(tmp)
            self.assertEqual(run(tmp, "hook"), (0, "", ""))  # a project that is not connected: nothing to say, nothing fails

    def test_standing_instructions_are_never_cut_and_lessons_are(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.connected(tmp)
            memory = read(tmp, "docs/memory/MEMORY.md")
            write(tmp, "docs/memory/MEMORY.md", memory.replace("## Where things are", "\n".join(f"- 2026-12-18: Lesson number {i}" for i in range(80)) + "\n\n## Where things are"))
            self.assertEqual(run(tmp, "sync")[0], 0)
            block = read(tmp, "AGENTS.md").split("system-design:memory:start -->")[1]
            self.assertLessEqual(block.count("\n"), 62)
            self.assertIn("more in `docs/memory/MEMORY.md`.", block)
            self.assertEqual(errors(tmp)[:2], (0, []))
            write(tmp, "docs/memory/MEMORY.md", memory.replace("## Lessons", "\n".join(f"- 2026-12-18: Instruction number {i}" for i in range(170)) + "\n\n## Lessons"))
            self.assertEqual(run(tmp, "sync")[0], 0)
            block = read(tmp, "AGENTS.md").split("system-design:memory:start -->")[1]
            self.assertEqual(sum(1 for i in range(170) if f"Instruction number {i}\n" in block), 170)
            code, found, warnings = errors(tmp)
            self.assertEqual(code, 1)
            self.assertTrue(any("over its budget of 60" in e for e in found), found)
            self.assertTrue(any("agents follow a file under 200 lines more reliably" in w for w in warnings), warnings)
            code, out, _ = run(tmp, "hook")
            self.assertEqual((code, out), (0, ""))

    def test_check_catches_what_would_break_the_memory(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.connected(tmp)
            write(tmp, "docs/memory/LOG.md", read(tmp, "docs/memory/LOG.md") + "\n## 2026-12-18: Deployed\n\n- Done: set api_key = sk-live-1234567890abcdefghij\n")
            self.assertEqual(run(tmp, "sync")[0], 0)
            code, found, _ = errors(tmp)
            self.assertEqual(code, 1)
            self.assertTrue(any("docs/memory/LOG.md line" in e and "looks like a secret" in e for e in found), found)
        with tempfile.TemporaryDirectory() as tmp:
            self.connected(tmp)
            write(tmp, "CLAUDE.md", "# Claude notes\n\nMention of `@AGENTS.md` in code does not count.\n")
            code, found, _ = errors(tmp)
            self.assertEqual((code, found), (1, ["CLAUDE.md does not import AGENTS.md, so Claude Code will not load the memory: run 'memory.py init'"]))
        with tempfile.TemporaryDirectory() as tmp:
            project(tmp)
            code, found, _ = errors(tmp)
            self.assertEqual(code, 1)
            self.assertEqual(len(found), 3)  # both memory files and the summary are missing

    def test_the_summary_is_the_same_on_every_run_and_says_nothing_about_the_machine(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.connected(tmp)
            self.assertEqual(run(tmp, "note", "First entry", "--done", "Something", "--date", "2026-12-18")[0], 0)
            first = read(tmp, "AGENTS.md")
            self.assertIn("unchanged", run(tmp, "sync")[1])
            self.assertEqual(first, read(tmp, "AGENTS.md"))
            block = first.split("system-design:memory:start -->")[1]
            for forbidden in (tmp, os.path.basename(tmp), "\\", os.path.expanduser("~")):
                self.assertNotIn(forbidden, block)
            self.assertNotIn("\r", first)

    def test_a_project_reached_through_a_link_is_the_same_project(self):
        """macOS temporary folders are links. The skill inside the project must be found whichever way the folder is named."""
        with tempfile.TemporaryDirectory() as tmp:
            real = os.path.join(tmp, "real")
            os.makedirs(real)
            self.connected(real)
            alias = os.path.join(tmp, "alias")
            try:
                os.symlink(real, alias, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("this system does not allow links")
            script = os.path.join(real, *INSIDE.split("/"))
            for root in (alias, real):
                done = subprocess.run([sys.executable, script, "check", "--root", root], capture_output=True, encoding="utf-8", errors="replace", cwd=tmp)
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            done = subprocess.run([sys.executable, script, "status", "--root", alias], capture_output=True, encoding="utf-8", errors="replace", cwd=tmp)
            self.assertIn("python3 " + INSIDE + " sync", done.stdout)

    def test_this_repository_keeps_its_own_memory_with_this_skill(self):
        done = subprocess.run([sys.executable, os.path.join(SKILL, "scripts", "memory.py"), "check", "--root", ROOT], capture_output=True, encoding="utf-8", errors="replace")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


if __name__ == "__main__":
    unittest.main()
