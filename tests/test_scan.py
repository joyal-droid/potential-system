import json
import os
import tempfile
import unittest

from helpers import run


def tree(tmp, files):
    for rel, content in files.items():
        path = os.path.join(tmp, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)


def scan(tmp, *args):
    code, out, err = run("scan_repo.py", tmp, *args)
    assert code == 0, err
    return json.loads(out) if "--format" not in args else out


def technologies(result):
    return {(category, item["name"]) for category, items in result["detected"].items() for item in items}


class Scanner(unittest.TestCase):
    def test_a_rust_desktop_application_is_recognised(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {
                "Cargo.toml": '[package]\nname = "notes"\nversion = "0.1.0"\n\n[workspace]\nmembers = ["crates/store"]\n\n[dependencies]\nnotes-store = { path = "crates/store" }\nrusqlite = { version = "0.41", features = ["bundled"] }\ntao = "0.37"\nwry = "0.57"\n',
                "src/main.rs": "fn main() {}\n",
                "crates/store/Cargo.toml": '[package]\nname = "notes-store"\nversion = "0.1.0"\n\n[dependencies]\nrusqlite = "0.41"\n',
                "crates/store/src/lib.rs": "pub fn open() {}\n",
                "ui/app.js": "console.log('hi')\n",
            })
            result = scan(tmp)
            summary = result["summary"]
            self.assertEqual(summary["kinds"], ["desktop application"])
            self.assertEqual(summary["datastores"], ["SQLite"])
            self.assertEqual(summary["component_count"], 2)
            self.assertFalse(summary["is_monorepo"])  # a library crate inside the workspace is not a second deployable
            self.assertIn(("build", "Cargo workspace"), technologies(result))
            self.assertIn(("desktop", "WebView window (wry)"), technologies(result))
            text = scan(tmp, "--format", "md")
            self.assertIn("- Kind of system: desktop application", text)
            self.assertIn("do not force a tier", text)

    def test_a_godot_game_is_recognised(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {
                "game/project.godot": '[application]\n\nconfig/name="Kites"\nconfig/features=PackedStringArray("4.3", "Forward Plus")\n',
                "game/export_presets.cfg": '[preset.0]\n\nname="Windows Desktop"\nplatform="Windows Desktop"\n',
                "game/scripts/player.gd": "extends Node\n",
                "game/shaders/water.gdshader": "shader_type spatial;\n",
            })
            result = scan(tmp)
            self.assertEqual(result["summary"]["kinds"], ["game"])
            self.assertIn(("engine", "Godot 4.3"), technologies(result))
            self.assertEqual({l["name"] for l in result["languages"]}, {"GDScript", "Godot shader"})
            self.assertEqual(result["components"][0]["path"], "game")
            self.assertIn("game/export_presets.cfg: exports for Windows Desktop", result["notes"])

    def test_a_supabase_project_has_a_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {
                "package.json": json.dumps({"dependencies": {"next": "16.0.0", "react": "19.0.0", "@supabase/supabase-js": "^2.0.0"}}),
                "supabase/migrations/001_init.sql": "create table notes (id bigint primary key);\n",
                "AGENTS.md": "# Rules\n", "CLAUDE.md": "@AGENTS.md\n",
            })
            result = scan(tmp)
            self.assertEqual(result["summary"]["datastores"], ["PostgreSQL (Supabase)"])
            self.assertEqual(result["summary"]["kinds"], ["web application"])
            agents = [item for item in result["detected"]["agents"] if item["name"] == "instructions for coding agents"]
            self.assertEqual(agents[0]["evidence"], ["AGENTS.md", "CLAUDE.md"])
            self.assertNotIn("do not force a tier", scan(tmp, "--format", "md"))

    def test_a_deep_tree_of_assets_does_not_hide_what_is_near_the_top(self):
        with tempfile.TemporaryDirectory() as tmp:
            files = {f"assets/models/set{i}/part{j}.bin": "x" for i in range(30) for j in range(20)}
            files["zz-game/project.godot"] = 'config/features=PackedStringArray("4.3")\n'
            files["zz-game/main.gd"] = "extends Node\n"
            tree(tmp, files)
            result = scan(tmp, "--max-files", "100")
            self.assertTrue(result["truncated"])
            self.assertIn(("engine", "Godot 4.3"), technologies(result))  # found although it sorts after 600 asset files
            text = scan(tmp, "--format", "md", "--max-files", "100")
            self.assertIn("Everything nearer the top was read", text)

    def test_another_repository_kept_inside_is_named_and_not_counted(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {
                "game/project.godot": 'config/features=PackedStringArray("4.3")\n',
                "tools/other/.git/HEAD": "ref: refs/heads/main\n",
                "tools/other/package.json": json.dumps({"dependencies": {"express": "^5.0.0", "electron": "^40.0.0"}}),
            })
            result = scan(tmp)
            self.assertEqual(result["embedded_repositories"], ["tools/other"])
            self.assertEqual(result["summary"]["kinds"], ["game"])  # not a desktop or web application because of someone else's code
            self.assertNotIn(("backend", "Express"), technologies(result))
            self.assertIn("Other repositories kept inside this folder (1)", scan(tmp, "--format", "md"))

    def test_version_control_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"app/main.py": "print('hi')\n"})
            self.assertIsNone(scan(tmp)["summary"]["version_control"])
            self.assertIn("- Version control: none found", scan(tmp, "--format", "md"))
            tree(tmp, {".git/HEAD": "ref: refs/heads/main\n"})
            self.assertEqual(scan(tmp)["summary"]["version_control"], "git")
            self.assertEqual(scan(os.path.join(tmp, "app"))["summary"]["version_control"], "git")  # a folder inside a repository

    def test_an_example_env_file_is_read_and_a_real_one_never_is(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {
                "package.json": json.dumps({"dependencies": {"next": "16.0.0"}}),
                ".env.local.example": "STRIPE_SECRET_KEY=\nAPP_URL=\n",
                ".env.local": "REAL_ONLY_KEY=do-not-read\n",
                ".env": "ANOTHER_REAL_KEY=do-not-read\n",
            })
            result = scan(tmp)
            self.assertIn("STRIPE_SECRET_KEY", result["env_keys"])
            self.assertNotIn("REAL_ONLY_KEY", result["env_keys"])
            self.assertNotIn("ANOTHER_REAL_KEY", result["env_keys"])
            self.assertNotIn("do-not-read", json.dumps(result))


class QualityScan(unittest.TestCase):
    def quality(self, tmp):
        code, out, err = run("quality_scan.py", tmp, "--format", "json", skill="code-quality")
        self.assertEqual(code, 0, err)
        return json.loads(out)

    def test_gdscript_is_counted_as_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"scripts/player.gd": "extends Node\nfunc _ready():\n\tpass\n", "tests/player_test.gd": "extends Node\n"})
            data = self.quality(tmp)
            self.assertEqual(list(data["languages"]), ["GDScript"])
            self.assertEqual(data["lines"]["code"], 3)
            self.assertEqual(data["lines"]["tests"], 1)

    def test_rust_tests_written_beside_the_code_are_seen(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {
                "Cargo.toml": '[package]\nname = "notes"\nversion = "0.1.0"\n',
                "src/lib.rs": "pub fn add(a: i32, b: i32) -> i32 { a + b }\n\n#[cfg(test)]\nmod tests {\n    use super::*;\n\n    #[test]\n    fn adds() { assert_eq!(add(1, 2), 3); }\n\n    #[tokio::test]\n    async fn waits() {}\n}\n",
            })
            data = self.quality(tmp)
            self.assertEqual(data["lines"]["inline_test_functions"], 2)
            self.assertTrue(data["guardrails"]["tests"])
            code, out, err = run("quality_scan.py", tmp, "--format", "md", skill="code-quality")
            self.assertIn("Test functions written beside the code: 2", out)


if __name__ == "__main__":
    unittest.main()
