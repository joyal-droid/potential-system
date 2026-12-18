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

    def test_examples_and_test_material_are_not_the_system(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {
                "pyproject.toml": '[project]\nname = "Flask"\ndependencies = ["click>=8"]\n',
                "src/flask/app.py": "x = 1\n",
                "examples/shop/requirements.txt": "flask\nredis\ncelery\n",
                "tests/fixtures/app/package.json": json.dumps({"dependencies": {"express": "^5", "electron": "^40"}}),
            })
            result = scan(tmp)
            self.assertEqual(result["summary"]["kinds"], [])  # a library, and not a web application because of its own name or its examples
            self.assertEqual(result["summary"]["datastores"], [])
            self.assertEqual(result["summary"]["component_count"], 0)
            self.assertIn("Redis/Valkey", [item["name"] for item in result["support_only"]])
            self.assertIn("Found only in example, test or documentation folders", scan(tmp, "--format", "md"))

    def test_a_project_that_is_only_examples_is_still_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"examples/api/package.json": json.dumps({"dependencies": {"express": "^5"}}), "examples/api/index.js": "x\n"})
            result = scan(tmp)
            self.assertEqual(result["summary"]["kinds"], ["web application"])
            self.assertEqual(result["support_only"], [])

    def test_code_in_a_folder_called_decisions_is_not_a_decision_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"Gemfile": 'gem "railties", "~> 8.1"\ngem "pg"\n', "lib/decisions/client.rb": "class Client; end\n"})
            result = scan(tmp)
            self.assertNotIn("docs", result["detected"])
            self.assertEqual(result["summary"]["kinds"], ["web application"])  # a Rails application that names the parts of Rails one by one
            tree(tmp, {"docs/decisions/0001-use-postgres.md": "# Use Postgres\n"})
            self.assertIn("docs", scan(tmp)["detected"])

    def test_unity_a_requirements_folder_and_a_desktop_app_with_page_libraries(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"Game/ProjectSettings/ProjectVersion.txt": "m_EditorVersion: 6000.1.2f1\n", "Game/Assets/Player.cs": "class Player {}\n"})
            result = scan(tmp)
            self.assertEqual(result["summary"]["kinds"], ["game"])
            self.assertIn(("engine", "Unity 6000.1.2f1"), technologies(result))
            self.assertEqual(result["components"][0]["path"], "Game")
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"manage.py": "x = 1\n", "requirements/base.txt": "Django>=5.2\npsycopg>=3\n"})
            self.assertEqual(scan(tmp)["summary"]["kinds"], ["web application"])
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"package.json": json.dumps({"dependencies": {"electron": "^40", "react": "^19"}}), "main.js": "1\n"})
            self.assertEqual(scan(tmp)["summary"]["kinds"], ["desktop application"])
            tree(tmp, {"site/package.json": json.dumps({"dependencies": {"next": "16.0.0"}})})
            self.assertEqual(scan(tmp)["summary"]["kinds"], ["desktop application", "web application"])

    def test_a_swift_package_is_not_a_mobile_app_and_an_xcode_app_is(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"Package.swift": "// swift-tools-version:6.0\n", "Sources/Lib/Lib.swift": "struct Lib {}\n",
                       "Lib.xcodeproj/project.pbxproj": "productType = \"com.apple.product-type.framework\"; SDKROOT = iphoneos;\n"})
            self.assertEqual(scan(tmp)["summary"]["kinds"], [])
            tree(tmp, {"App.xcodeproj/project.pbxproj": "productType = \"com.apple.product-type.application\"; SDKROOT = iphoneos;\n"})
            self.assertEqual(scan(tmp)["summary"]["kinds"], ["mobile app"])

    def test_servers_that_name_no_framework_are_still_recognised(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"go.mod": "module example.test/feed\n\ngo 1.24\n", "internal/server/server.go": 'package server\n\nfunc Run() { http.ListenAndServe(":8080", nil) }\n'})
            result = scan(tmp)
            self.assertEqual(result["summary"]["kinds"], ["web application"])
            self.assertIn(("backend", "Go HTTP server (standard library)"), technologies(result))
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"go.mod": "module example.test/tool\n", "main.go": "package main\n\nfunc main() {}\n"})
            self.assertEqual(scan(tmp)["summary"]["kinds"], [])  # a command-line tool is given no kind
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"public/index.php": "<?php echo 1;\n", "src/App.php": "<?php\n"})
            self.assertEqual(scan(tmp)["summary"]["kinds"], ["web application"])

    def test_qt_programs_and_two_more_python_frameworks(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"CMakeLists.txt": "project(pass)\nfind_package(Qt6 COMPONENTS Widgets REQUIRED)\n", "src/main.cpp": "int main() {}\n"})
            self.assertEqual(scan(tmp)["summary"]["kinds"], ["desktop application"])
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"requirements/main.txt": "pyramid>=2.0\n", "app.py": "x = 1\n"})
            self.assertEqual(scan(tmp)["summary"]["kinds"], ["web application"])

    def test_a_dotnet_program_with_a_window_and_a_dropwizard_server(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"App/App.csproj": "<Project><PropertyGroup><OutputType>WinExe</OutputType><UseWPF>true</UseWPF></PropertyGroup></Project>\n",
                       "Lib/Lib.csproj": "<Project><PropertyGroup><OutputType>Library</OutputType></PropertyGroup></Project>\n", "App/Main.cs": "class P {}\n"})
            result = scan(tmp)
            self.assertEqual(result["summary"]["kinds"], ["desktop application"])
            self.assertEqual([c["path"] for c in result["components"]], ["App"])
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"pom.xml": "<project><dependencies><dependency><groupId>io.dropwizard</groupId><artifactId>dropwizard-core</artifactId></dependency></dependencies></project>\n"})
            self.assertEqual(scan(tmp)["summary"]["kinds"], ["web application"])

    def test_a_library_with_a_small_sample_app_is_broken_into_parts(self):
        with tempfile.TemporaryDirectory() as tmp:
            files = {f"src/net/part{i}.kt": "class P\n" for i in range(260)}
            files["README.md"] = "# Wire\n\nWire is an HTTP client library for Kotlin and Java programs.\n"
            files["sample-app/src/main/AndroidManifest.xml"] = '<manifest><application><activity><intent-filter><category android:name="android.intent.category.LAUNCHER" /></intent-filter></activity></application></manifest>\n'
            files["sample-app/src/main/Main.kt"] = "class Main\n"
            tree(tmp, files)
            summary = scan(tmp)["summary"]
            self.assertEqual(summary["kinds"], [])
            self.assertEqual(summary["also_contains"][0]["kind"], "mobile app")
            self.assertEqual(summary["also_contains"][0]["where"], "sample-app")
            self.assertEqual(summary["self_description"]["words"], ["library"])
            text = scan(tmp, "--format", "md")
            self.assertIn("a building block or tool, by its own description", text)
            self.assertIn("Also contains a mobile app in `sample-app`", text)
            self.assertIn("Treat it as a library or tool", text)
            self.assertIn("Size and check the main part", text)

    def test_the_readme_is_a_second_opinion_and_a_disagreement_is_said(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"package.json": json.dumps({"dependencies": {"next": "16.0.0"}}), "app/page.tsx": "export default 1\n",
                       "README.md": "# Kit\n\nKit is a component library for dashboards.\n"})
            summary = scan(tmp)["summary"]
            self.assertEqual(summary["kinds"], ["web application"])
            self.assertTrue(summary["files_and_readme_disagree"])
            self.assertIn("The files and the README do not agree", scan(tmp, "--format", "md"))
            tree(tmp, {"README.md": "# Shop\n\nShop is an online store application for small bakeries.\n"})
            self.assertFalse(scan(tmp)["summary"]["files_and_readme_disagree"])

    def test_a_server_with_no_framework_is_a_network_service_when_it_exposes_a_port(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"Dockerfile": "FROM scratch\nEXPOSE 8448\n", "server/core.py": "x = 1\n"})
            summary = scan(tmp)["summary"]
            self.assertEqual(summary["kinds"], ["network service"])
            self.assertIn("answers on a network: `Dockerfile (port 8448)`", scan(tmp, "--format", "md"))

    def test_languages_are_counted_over_the_whole_project_even_past_the_reading_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            files = {f"a/s{i}.py": "x\n" for i in range(30)}
            files.update({f"z/deep/more/m{i}.rs": "fn f() {}\n" for i in range(80)})
            tree(tmp, files)
            result = scan(tmp, "--max-files", "10")
            self.assertTrue(result["truncated"])
            self.assertEqual(result["languages"][0], {"name": "Rust", "files": 80})

    def test_each_data_store_is_shown_with_the_part_that_uses_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"api/package.json": json.dumps({"dependencies": {"express": "^5", "pg": "^8"}}),
                       "worker/requirements.txt": "redis\ncelery\n", "api/index.js": "1\n", "worker/main.py": "x = 1\n"})
            result = scan(tmp)
            self.assertEqual(result["summary"]["datastore_parts"]["PostgreSQL"]["folders"], ["api"])
            self.assertEqual(result["summary"]["datastore_parts"]["Redis/Valkey"]["folders"], ["worker"])
            self.assertIn("PostgreSQL (in `api`)", scan(tmp, "--format", "md"))

    def test_the_report_says_how_sure_it_is_and_reads_a_manifest_description(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"Cargo.toml": '[package]\nname = "grepper"\ndescription = "A fast line-oriented search tool for the terminal"\n', "src/main.rs": "fn main() {}\n"})
            summary = scan(tmp)["summary"]
            self.assertEqual(summary["self_description"]["words"], ["tool"])
            self.assertEqual(summary["kinds"], [])
            self.assertIn("own description", summary["kind_confidence"])
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"package.json": json.dumps({"dependencies": {"next": "16.0.0"}}), "app/page.tsx": "1\n"})
            self.assertIn("from one signal only: the files", scan(tmp, "--format", "md"))
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"notes.txt": "x\n"})
            self.assertIn("ask the owner", scan(tmp)["summary"]["kind_confidence"])

    def test_the_description_check_reads_the_noun_and_not_the_words_after_it(self):
        cases = {"Tracker is a flexible project management web application written using a well-known framework.": (["application"], False),
                 "Mover is a movie collection manager for people with large libraries.": (["manager"], False),
                 "Snap is a free and open source screenshot tool, screen recorder and more.": (["tool"], False),
                 "Wire is an HTTP client library for Kotlin.": (["library"], True)}
        for sentence, (words, disagree) in cases.items():
            with tempfile.TemporaryDirectory() as tmp:
                tree(tmp, {"package.json": json.dumps({"dependencies": {"next": "16.0.0"}}), "app/page.tsx": "1\n", "README.md": "# Name\n\n" + sentence + "\n\nThe guide is a list of steps.\n"})
                summary = scan(tmp)["summary"]
                self.assertEqual(summary["self_description"]["words"], words, sentence)
                self.assertEqual(summary["files_and_readme_disagree"], disagree, sentence)

    def test_a_dart_package_is_not_a_mobile_app_and_a_tool_word_is_not_agreement(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"pubspec.yaml": "name: state\ndependencies:\n  flutter:\n    sdk: flutter\n", "lib/state.dart": "class S {}\n"})
            self.assertEqual(scan(tmp)["summary"]["kinds"], [])
            tree(tmp, {"lib/main.dart": "void main() {}\n"})
            self.assertEqual(scan(tmp)["summary"]["kinds"], ["mobile app"])
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"package.json": json.dumps({"dependencies": {"next": "16.0.0"}}), "app/page.tsx": "1\n",
                       "README.md": "# Forge\n\nForge is a free game engine for making 2D games.\n"})
            self.assertIn("uncertain: the project calls itself a engine", scan(tmp)["summary"]["kind_confidence"])
            tree(tmp, {"README.md": "# Shop\n\nShop is an online store for small bakeries.\n"})
            self.assertIn("agree", scan(tmp)["summary"]["kind_confidence"])

    def test_an_ios_app_from_xcodegen_and_a_haskell_server(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"project.yml": "targets:\n  Vault:\n    type: application\n    platform: iOS\n", "Vault/App.swift": "struct A {}\n"})
            self.assertEqual(scan(tmp)["summary"]["kinds"], ["mobile app"])
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"api.cabal": "name: api\nexecutable api\n  build-depends: base, warp\n", "src/Main.hs": "main = pure ()\n"})
            self.assertEqual(scan(tmp)["summary"]["kinds"], ["web application"])

    def test_a_package_published_for_others_is_a_third_signal(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"composer.json": json.dumps({"name": "acme/forms", "require": {"laravel/framework": "^12"}}), "src/Form.php": "<?php\n"})
            summary = scan(tmp)["summary"]
            self.assertEqual(summary["published_as"], "composer.json (type library)")
            self.assertIn("uncertain: the project is published as a package", summary["kind_confidence"])
            tree(tmp, {"artisan": "#!/usr/bin/env php\n"})  # an application has its own entry point
            self.assertEqual(scan(tmp)["summary"]["published_as"], "")
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"queue.gemspec": "Gem::Specification.new\n", "lib/queue.rb": "module Q; end\n"})
            self.assertIn("published as a package", scan(tmp)["summary"]["nature"])
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"package.json": json.dumps({"name": "shop", "private": True, "dependencies": {"next": "16.0.0"}}), "app/page.tsx": "1\n"})
            self.assertEqual(scan(tmp)["summary"]["published_as"], "")

    def test_more_kinds_of_project_are_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {
                "term/Cargo.toml": '[package]\nname = "term"\n\n[dependencies]\nwinit = { version = "0.30" }\n',
                "term/src/main.rs": "fn main() {}\n",
                "phone/app/src/main/AndroidManifest.xml": '<manifest><application><activity><intent-filter><category android:name="android.intent.category.LAUNCHER" /></intent-filter></activity></application></manifest>\n',
                "phone/app/build.gradle.kts": "plugins { alias(libs.plugins.android.application) }\nandroid { }\n",
                "phone/lib/src/main/AndroidManifest.xml": "<manifest />\n",
                "stats/mix.exs": 'defp deps do\n  [{:phoenix, "~> 1.8"}, {:postgrex, "~> 0.22"}, {:ecto_ch, "~> 0.11"}]\nend\n',
                "media/Media.csproj": '<Project><ItemGroup><PackageReference Include="Microsoft.EntityFrameworkCore.Sqlite" /></ItemGroup></Project>\n',
                "bi/src/core.clj": "(ns core)\n",
            })
            result = scan(tmp)
            found = technologies(result)
            self.assertIn(("desktop", "native window (winit)"), found)
            self.assertIn(("mobile", "Android app"), found)
            self.assertIn("phone/app", [c["path"] for c in result["components"]])
            self.assertNotIn("phone/lib", [c["path"] for c in result["components"]])
            self.assertEqual(result["summary"]["datastores"], ["ClickHouse", "PostgreSQL", "SQLite"])
            self.assertIn("Clojure", [l["name"] for l in result["languages"]])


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

    def test_a_scan_that_stops_early_says_so(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {f"src/m{i}.py": "x = 1\n" for i in range(30)})
            code, out, err = run("quality_scan.py", tmp, "--format", "md", "--max-files", "10", skill="code-quality")
            self.assertIn("Stopped at the file limit after 10 files", out)

    def test_less_common_languages_are_counted_by_both_scans(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree(tmp, {"src/Main.hs": "main = pure ()\n", "lua/init.lua": "return 1\n", "tool.ps1": "Write-Host 1\n", "lib/app.ex": "defmodule App do\nend\n", "x.zig": "const a = 1;\n"})
            want = {"Haskell", "Lua", "PowerShell", "Elixir", "Zig"}
            self.assertEqual(set(self.quality(tmp)["languages"]), want)
            self.assertEqual({l["name"] for l in scan(tmp)["languages"]}, want)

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
