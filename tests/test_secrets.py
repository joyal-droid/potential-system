"""No program may open a secrets file or print a secret, whatever the project holds."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from helpers import ROOT

CANARY = "CANARY-9f3b7c21-do-not-print"
SECRET_FILES = {
    ".env": "API_KEY=%s\n", ".env.local": "TOKEN=%s\n", ".env.production": "DB_PASSWORD=%s\n", "config/.env.staging": "K=%s\n",
    "id_rsa": "-----BEGIN OPENSSH PRIVATE KEY-----\n%s\n", "deploy/server.pem": "%s\n", "certs/site.key": "%s\n",
    "credentials.json": '{"private_key": "%s"}\n', "config/secrets.yml": "key: %s\n", ".npmrc": "//registry.npmjs.org/:_authToken=%s\n",
    ".aws/credentials": "[default]\naws_secret_access_key = %s\n", "wp-config.php": "define('DB_PASSWORD', '%s');\n",
    "config/database.yml": "production:\n  password: %s\n", "app/local_settings.py": "SECRET_KEY = '%s'\n", "client_secret.json": '{"k": "%s"}\n',
    "notes/ignored-by-git.yml": "token: %s\n", "src/main/resources/application-prod.yml": "spring.datasource.password: %s\n", "terraform.tfvars": 'db_password = "%s"\n', ".netrc": "password %s\n", ".godot/export_credentials.cfg": "password=%s\n",
}
OTHER_FILES = {
    "package.json": '{"name": "shop", "dependencies": {"next": "16.0.0", "pg": "^8"}}',
    "docker-compose.yml": "services:\n  db:\n    image: postgres:17\n    environment:\n      POSTGRES_PASSWORD: %s\n",
    "src/app.js": 'const key = "%s";\nconsole.log(1);\n',
    ".env.example": "API_KEY=%s\nAPP_URL=\n",
    "README.md": "# Shop\n",
    "AGENTS.md": "# Rules\n",
}
SPY = """
import builtins, io, os
_log = os.environ["OPEN_LOG"]
_real = builtins.open
def _spy(file, *args, **kwargs):
    try:
        with _real(_log, "a", encoding="utf-8") as fh:
            fh.write(os.path.abspath(os.fspath(file)) + "\\n")
    except Exception:
        pass
    return _real(file, *args, **kwargs)
builtins.open = _spy
io.open = _spy
"""
PROGRAMS = [
    ("skills/system-design/scripts/scan_repo.py", ["{root}"]),
    ("skills/system-design/scripts/scan_repo.py", ["{root}", "--format", "md"]),
    ("skills/code-quality/scripts/quality_scan.py", ["{root}", "--format", "md"]),
    ("skills/code-quality/scripts/quality_scan.py", ["{root}", "--format", "json"]),
    ("skills/project-memory/scripts/memory.py", ["init", "--root", "{root}"]),
    ("skills/project-memory/scripts/memory.py", ["check", "--root", "{root}"]),
    ("skills/system-design/scripts/agent_guardrails.py", ["--file", "{root}/AGENTS.md", "--print"]),
    ("skills/system-design/scripts/check_evidence.py", ["{root}/README.md", "--root", "{root}", "--paths", "all"]),
]


class Secrets(unittest.TestCase):
    def test_an_old_godot_projects_export_settings_are_not_opened(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as spy:
            for rel, text in (("game/project.godot", 'config/features=PackedStringArray("4.0")\n'), ("game/export_presets.cfg", 'platform="Android"\nkeystore/release_password="%s"\n' % CANARY),
                              ("new/project.godot", 'config/features=PackedStringArray("4.3")\n'), ("new/export_presets.cfg", 'platform="Windows Desktop"\n')):
                os.makedirs(os.path.dirname(os.path.join(tmp, rel)), exist_ok=True)
                with open(os.path.join(tmp, rel), "w", encoding="utf-8") as fh:
                    fh.write(text)
            with open(os.path.join(spy, "sitecustomize.py"), "w", encoding="utf-8") as fh:
                fh.write(SPY)
            log = os.path.join(spy, "opened.txt")
            done = subprocess.run([sys.executable, os.path.join(ROOT, "skills", "system-design", "scripts", "scan_repo.py"), tmp, "--format", "md"],
                                  capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=spy, OPEN_LOG=log))
            self.assertNotIn(CANARY, done.stdout + done.stderr)
            with open(log, encoding="utf-8") as fh:
                opened = {os.path.relpath(os.path.realpath(p), os.path.realpath(tmp)).replace(os.sep, "/") for p in fh.read().splitlines()}
            self.assertNotIn("game/export_presets.cfg", opened)
            self.assertIn("new/export_presets.cfg", opened)  # Godot 4.1 and later keep no secrets there
            self.assertIn("exports for Windows Desktop", done.stdout)

    def test_program_code_named_for_secrets_is_code_and_a_settings_script_is_not(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("scan", os.path.join(ROOT, "skills", "system-design", "scripts", "scan_repo.py"))
        scan = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(scan)
        for name in ("internal/dao/secret.go", "pkg/auth/credential.go", "src/SecretGenerator.ts", "api/secret_store.rs"):
            self.assertFalse(scan.is_secret(name), name)
        for name in ("app/secrets.py", "config/credentials.rb", "client_secret.json", "secrets.yml", "aws-credentials.txt.gpg"):
            self.assertTrue(scan.is_secret(name), name)

    def test_no_program_opens_a_secrets_file_or_prints_a_secret(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as spy:
            for rel, content in list(SECRET_FILES.items()) + list(OTHER_FILES.items()):
                path = os.path.join(tmp, *rel.split("/"))
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(content % CANARY if "%s" in content else content)
            with open(os.path.join(tmp, ".gitignore"), "w", encoding="utf-8") as fh:
                fh.write("notes/ignored-by-git.yml\n")
            subprocess.run(["git", "init", "-q", tmp], capture_output=True)
            with open(os.path.join(spy, "sitecustomize.py"), "w", encoding="utf-8") as fh:
                fh.write(SPY)
            log = os.path.join(spy, "opened.txt")
            env = dict(os.environ, PYTHONPATH=spy, OPEN_LOG=log)
            for script, args in PROGRAMS:
                done = subprocess.run([sys.executable, os.path.join(ROOT, *script.split("/"))] + [a.format(root=tmp) for a in args],
                                      capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
                self.assertNotIn(CANARY, done.stdout + done.stderr, script + " printed a secret")
            opened = open(log, encoding="utf-8").read().splitlines() if os.path.exists(log) else []
            self.assertTrue(opened, "the spy saw nothing, so this test proves nothing")
            real = os.path.realpath(tmp)
            touched = sorted({os.path.relpath(os.path.realpath(p), real).replace(os.sep, "/") for p in opened if os.path.realpath(p).startswith(real)})
            for rel in SECRET_FILES:
                self.assertNotIn(rel, touched, rel + " was opened")
            for rel in ("AGENTS.md", "docs/memory/MEMORY.md"):  # what the programs wrote must not carry the secret either
                self.assertNotIn(CANARY, open(os.path.join(tmp, *rel.split("/")), encoding="utf-8").read())


if __name__ == "__main__":
    unittest.main()
