import json
import os
import subprocess
import sys
import tempfile
import unittest

from helpers import ROOT, run


class Repository(unittest.TestCase):
    def test_every_skill_is_valid_and_shared_files_are_in_sync(self):
        done = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "validate_skills.py")], capture_output=True, encoding="utf-8", errors="replace")
        self.assertEqual(done.returncode, 0, done.stdout)

    def test_the_macos_checks_run_the_same_commands_as_the_checks_on_every_push(self):
        def commands(name):
            with open(os.path.join(ROOT, ".github", "workflows", name), encoding="utf-8") as fh:
                found = [line.split("run:", 1)[1].strip() for line in fh if line.strip().startswith("run:")]
            return [command for command in found if command and "sys.version_info" not in command]
        every_push, macos = commands("ci.yml"), commands("macos.yml")
        self.assertEqual(len(every_push), 5)
        self.assertEqual(sorted(set(macos)), sorted(every_push))
        for command in every_push:  # once for each Python version
            self.assertEqual(macos.count(command), 2, command)

    def test_glossary_terms_are_unique_and_plain(self):
        with open(os.path.join(ROOT, "skills", "system-design", "assets", "glossary.json"), encoding="utf-8") as fh:
            terms = json.load(fh)["terms"]
        names = [t["term"] for t in terms]
        self.assertEqual(len(names), len(set(names)))
        self.assertGreater(len(terms), 100)
        for t in terms:
            self.assertLess(len(t["plain"]), 260, t["term"])

    def test_no_outside_diagram_tool_is_required(self):
        for base, dirs, files in os.walk(os.path.join(ROOT, "skills")):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for name in files:
                with open(os.path.join(base, name), encoding="utf-8", errors="replace") as fh:
                    self.assertNotIn("archify", fh.read().lower(), os.path.join(base, name))

    def test_scripts_never_open_secret_files(self):
        for base, dirs, files in os.walk(os.path.join(ROOT, "skills")):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for name in files:
                if name.endswith(".py"):
                    with open(os.path.join(base, name), encoding="utf-8") as fh:
                        text = fh.read()
                    self.assertNotRegex(text, r"open\([^)]*['\"]\.env['\"]", name)


class Scanners(unittest.TestCase):
    def make_repo(self, tmp):
        files = {"package.json": json.dumps({"dependencies": {"next": "16.0.0", "pg": "8.0.0", "stripe": "1.0.0"}, "devDependencies": {"eslint": "9", "prettier": "3", "vitest": "2"}, "scripts": {"test": "vitest", "lint": "eslint ."}}),
                 "package-lock.json": "{}", "tsconfig.json": '{"compilerOptions": {"strict": true}}', ".gitignore": "node_modules\n.env\n", "README.md": "# demo\n",
                 ".env.example": "DATABASE_URL=\nSTRIPE_SECRET_KEY=\n", ".env": "DATABASE_URL=postgres://user:hunter2@db/prod\n",
                 "src/app.ts": "export const a = 1;\n" * 20, "src/app.test.ts": "import {a} from './app';\ntest('a', () => {});\n",
                 ".github/workflows/ci.yml": "name: ci\non: [push]\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps:\n      - run: npm test\n",
                 "docker-compose.yml": "services:\n  db:\n    image: postgres:17\n"}
        for rel, content in files.items():
            path = os.path.join(tmp, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(content)

    def test_repository_scan_finds_the_stack_without_reading_secrets(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.make_repo(tmp)
            code, out, err = run("scan_repo.py", tmp, "--format", "json")
            self.assertEqual(code, 0, err)
            self.assertNotIn("hunter2", out)
            data = json.loads(out)
            found = {item["name"] for items in data["detected"].values() for item in items}
            for name in ("Next.js", "PostgreSQL", "GitHub Actions"):
                self.assertIn(name, found)
            self.assertIn("STRIPE_SECRET_KEY", json.dumps(data["env_keys"]))

    def test_quality_scan_reports_the_guardrail_ladder(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.make_repo(tmp)
            subprocess.run(["git", "init", "-q", tmp], check=True)
            code, out, err = run("quality_scan.py", tmp, "--format", "json", skill="code-quality")
            self.assertEqual(code, 0, err)
            self.assertNotIn("hunter2", out)
            data = json.loads(out)
            guard = data["guardrails"]
            for key in ("formatter", "linter", "type_checking", "tests", "ci", "lockfile", "strict_types", "one_command_checks"):
                self.assertTrue(guard[key], key)
            for key in ("secret_scanning", "dependency_updates"):
                self.assertFalse(guard[key], key)
            self.assertEqual(data["ladder"]["level_met"], 0)
            self.assertIn("secret scanning", data["ladder"]["missing_for_next_level"])


if __name__ == "__main__":
    unittest.main()
