#!/usr/bin/env python3
"""Read-only scan of a repository's quality guardrails and health signals.

    quality_scan.py [path] [--format md|json] [--max-files N] [--since "12 months ago"]

Reports which guardrails exist (formatter, linter, types, tests, CI, secret scanning, ...),
where the repository sits on the guardrail ladder, and health signals: large files, long
functions (Python), test ratio, TODO and suppression markers, skipped tests, and the files
that change most often (from git history, when available).

It never modifies anything and never opens .env files: it only checks whether one is
tracked by git. Standard library only.
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import re
import subprocess
import sys

SKIP_DIRS = {".git", "node_modules", "dist", "build", "out", ".next", ".nuxt", ".svelte-kit", "target", "vendor",
             ".venv", "venv", "env", "__pycache__", ".tox", ".mypy_cache", ".pytest_cache", ".ruff_cache", "coverage",
             ".terraform", ".gradle", ".idea", ".vscode", "bower_components", ".cache", "Pods", ".dart_tool", "bin", "obj"}
LANGS = {".py": "Python", ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript",
         ".ts": "TypeScript", ".tsx": "TypeScript", ".go": "Go", ".rs": "Rust", ".java": "Java", ".kt": "Kotlin",
         ".rb": "Ruby", ".php": "PHP", ".cs": "C#", ".swift": "Swift", ".dart": "Dart", ".ex": "Elixir", ".exs": "Elixir",
         ".scala": "Scala", ".c": "C", ".h": "C", ".cpp": "C++", ".hpp": "C++", ".vue": "Vue", ".svelte": "Svelte",
         ".sql": "SQL", ".sh": "Shell", ".gd": "GDScript", ".clj": "Clojure", ".cljs": "Clojure", ".cljc": "Clojure",
    ".hs": "Haskell", ".erl": "Erlang", ".lua": "Lua", ".pl": "Perl", ".pm": "Perl", ".r": "R", ".jl": "Julia", ".zig": "Zig", ".fs": "F#", ".vb": "Visual Basic", ".groovy": "Groovy", ".sol": "Solidity", ".f90": "Fortran", ".mm": "Objective-C", ".hh": "C++", ".cxx": "C++", ".mts": "TypeScript", ".cts": "TypeScript", ".ps1": "PowerShell", ".astro": "Astro", ".nim": "Nim", ".ml": "OCaml", ".cr": "Crystal"}
# A manifest in a folder of examples, test material or documentation belongs to something else, not to this project.
SUPPORT_DIRS = {"examples", "example", "samples", "sample", "fixtures", "fixture", "__fixtures__", "testdata", "test-data", "test_data",
                "demo", "demos", "evals", "benchmarks", "benchmark", "tests", "test", "__tests__", "spec", "e2e", "docs", "doc", "documentation"}
INLINE_TEST = re.compile(r"^[ \t]*#\[(?:\w+::)?test\b", re.M)  # Rust keeps unit tests beside the code they test
TYPED = {"TypeScript", "Go", "Rust", "Java", "Kotlin", "C#", "Swift", "Dart", "Scala"}
TEST_PATH = re.compile(r"(^|/)(tests?|__tests__|spec|specs|e2e|cypress|playwright)(/|$)|(^|/)test_[^/]+\.py$|_test\.(py|go|rb|exs?)$"
                       r"|\.(test|spec)\.[cm]?[jt]sx?$|Tests?\.(java|kt|cs|swift)$|_spec\.rb$", re.I)
MARKERS = re.compile(r"\b(TODO|FIXME|HACK|XXX)\b")
SUPPRESS = re.compile(r"eslint-disable|@ts-ignore|@ts-expect-error|@ts-nocheck|#\s*noqa|#\s*type:\s*ignore|//\s*nolint|"
                      r"@SuppressWarnings|#\s*pragma:\s*no cover|rubocop:disable|phpcs:ignore|#\s*pylint:\s*disable")
SKIPPED = re.compile(r"\b(it|test|describe)\.skip\(|\bx(it|describe)\(|@pytest\.mark\.skip|@unittest\.skip|\bt\.Skip\(|@Disabled\b|@Ignore\b|\.only\(")
LARGE_FILE, LONG_FUNC = 500, 60


SECRET_NAMES = {"id_rsa", "id_dsa", "id_ecdsa", "id_ed25519", "credentials", "credentials.json", "secrets.json", "secrets.yaml", "secrets.yml",
                "secrets.toml", ".npmrc", ".netrc", ".pypirc", ".htpasswd", ".pgpass", "terraform.tfvars", "service-account.json", "export_credentials.cfg",
                "wp-config.php", "local_settings.py", "database.yml", "master.key", "keystore.properties"}
SECRET_ENDINGS = (".pem", ".key", ".p12", ".pfx", ".jks", ".keystore", ".tfvars", ".tfstate", ".kdbx")
SECRET_FOLDERS = {".ssh", ".aws", ".gnupg", ".azure", ".kube"}
SOURCE_CODE = {".go", ".rs", ".java", ".kt", ".kts", ".scala", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".c", ".cc", ".cpp", ".h", ".hpp",
               ".cs", ".swift", ".m", ".mm", ".ex", ".exs", ".erl", ".hs", ".dart", ".vue", ".svelte", ".py", ".rb", ".php", ".lua", ".zig", ".clj"}


def is_secret(path: str) -> bool:
    """A file that by its name or place is likely to hold keys or passwords. Such a file is never opened."""
    parts = path.replace("\\", "/").lower().split("/")
    name = parts[-1]
    if name.startswith(".env"):
        return not name.endswith((".example", ".sample", ".template", ".dist"))
    stem, ext = os.path.splitext(name)
    if ("secret" in name or "credential" in name) and not name.endswith((".md", ".rst", ".txt", ".adoc", ".html", ".example", ".sample", ".template")):
        # program code that handles secrets (secret.go, credential.rs) is code, not a secret; a settings script named for them is not
        if ext not in SOURCE_CODE or (ext in (".py", ".rb", ".php", ".js", ".mjs", ".cjs") and stem in ("secret", "secrets", "credential", "credentials", "client_secret")):
            return True
    if (re.match(r"(?:application|appsettings|config|settings|values|database|db|env|environment|secrets?)[._-](?:[\w.-]*[._-])?(?:prod|production|staging|live)(?:[._-]|$)", name)
            and name.endswith((".yml", ".yaml", ".properties", ".json", ".toml", ".ini", ".conf", ".cfg", ".xml"))):
        return True  # settings for a real environment, which tend to carry its passwords
    return name in SECRET_NAMES or name.endswith(SECRET_ENDINGS) or any(part in SECRET_FOLDERS for part in parts[:-1])


def git_ignored(root: str):
    """Paths that git is told to ignore: not part of the shared project, and often local settings with keys in them.
    Returns (files, folders) relative to root, or two empty sets when root is not in a git repository."""
    import subprocess
    try:
        done = subprocess.run(["git", "-C", root, "ls-files", "--others", "--ignored", "--exclude-standard", "--directory", "-z"],
                              capture_output=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return set(), set()
    if done.returncode != 0:
        return set(), set()
    names = [n.decode("utf-8", "replace") for n in done.stdout.split(b"\0") if n]
    return {n for n in names if not n.endswith("/")}, {n.rstrip("/") for n in names if n.endswith("/")}


def is_ignored(rel: str, ignored) -> bool:
    files, folders = ignored
    if rel in files:
        return True
    parts = rel.split("/")
    return any("/".join(parts[:i]) in folders for i in range(1, len(parts) + 1))


def read(path: str, limit: int = 400_000) -> str:
    if is_secret(path):
        return ""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read(limit)
    except OSError:
        return ""


def git(root: str, *args: str) -> str:
    try:
        out = subprocess.run(["git", "-C", root, *args], capture_output=True, encoding="utf-8", errors="replace", timeout=60)
        return out.stdout if out.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def walk(root: str, max_files: int):
    files, truncated = [], False
    ignored = git_ignored(root)  # files git ignores are local, not shared, and often hold keys: never read
    for base, dirs, names in os.walk(root):
        rel_base = os.path.relpath(base, root).replace(os.sep, "/")
        rel_base = "" if rel_base == "." else rel_base + "/"
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.endswith(".egg-info") and not is_ignored(rel_base + d, ignored))
        for name in sorted(names):
            if len(files) >= max_files:
                truncated = True
                return files, truncated
            if not is_ignored(rel_base + name, ignored):
                files.append(rel_base + name)
    return files, truncated


def python_long_functions(path: str, text: str):
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return []
    out = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            length = (getattr(node, "end_lineno", node.lineno) or node.lineno) - node.lineno + 1
            if length > LONG_FUNC:
                out.append({"file": path, "function": node.name, "line": node.lineno, "lines": length})
    return out


def detect_guardrails(root: str, files: list, langs: dict) -> dict:
    names = set(files)
    lower = {f.lower() for f in files}
    base = {os.path.basename(f).lower() for f in files}

    def has(*patterns: str) -> list:
        hits = []
        for pat in patterns:
            rx = re.compile(pat, re.I)
            hits += [f for f in files if rx.search(f)]
        return sorted(set(hits))[:3]

    pkg = {}
    if "package.json" in names:
        try:
            pkg = json.loads(read(os.path.join(root, "package.json")) or "{}")
        except ValueError:
            pkg = {}
    if not isinstance(pkg, dict):  # a package.json that holds a list or a number is not ours to interpret
        pkg = {}

    def table(key):
        return pkg.get(key) if isinstance(pkg.get(key), dict) else {}
    deps = {**table("dependencies"), **table("devDependencies")}
    scripts = table("scripts")
    pyproject = read(os.path.join(root, "pyproject.toml")) if "pyproject.toml" in names else ""
    ci_files = has(r"^\.github/workflows/.+\.ya?ml$", r"^\.gitlab-ci\.yml$", r"^\.circleci/config\.yml$", r"^azure-pipelines\.yml$",
                   r"^bitbucket-pipelines\.yml$", r"(^|/)Jenkinsfile$")
    all_ci = [f for f in files if re.search(r"^\.github/workflows/.+\.ya?ml$|^\.gitlab-ci\.yml$|^\.circleci/config\.yml$", f)]
    ci_text = "\n".join(read(os.path.join(root, f)) for f in all_ci[:20]).lower()
    precommit = read(os.path.join(root, ".pre-commit-config.yaml")).lower() if ".pre-commit-config.yaml" in names else ""
    makefile = read(os.path.join(root, "Makefile")) if "Makefile" in names else ""
    typed_share = sum(n for lang, n in langs.items() if lang in TYPED) / max(1, sum(langs.values()))
    tsconfig = read(os.path.join(root, "tsconfig.json")) if "tsconfig.json" in names else ""

    g = {}
    g["version_control"] = [".git"] if os.path.isdir(os.path.join(root, ".git")) else []
    g["gitignore"] = has(r"^\.gitignore$")
    g["readme"] = has(r"^readme(\.\w+)?$")
    g["lockfile"] = has(r"^(package-lock\.json|pnpm-lock\.yaml|yarn\.lock|bun\.lockb?|poetry\.lock|uv\.lock|Pipfile\.lock|go\.sum|Cargo\.lock|Gemfile\.lock|composer\.lock|mix\.lock|pubspec\.lock)$")
    manifests = has(r"(^|/)(package\.json|pyproject\.toml|requirements[\w.-]*\.txt|Pipfile|go\.mod|Cargo\.toml|Gemfile|composer\.json|mix\.exs|pubspec\.yaml|pom\.xml|build\.gradle(\.kts)?|[\w.-]+\.csproj)$")
    manifests = [m for m in manifests if not any(part.lower() in SUPPORT_DIRS for part in m.replace("\\", "/").split("/")[:-1])]
    if not g["lockfile"] and not manifests:
        g["lockfile"] = ["not applicable: no dependency manifest found"]
    g["formatter"] = has(r"(^|/)\.prettierrc", r"^prettier\.config\.", r"^biome\.jsonc?$", r"^rustfmt\.toml$", r"^\.clang-format$",
                         r"^\.php-cs-fixer", r"^\.rubocop\.yml$", r"^\.editorconfig$", r"^ruff\.toml$", r"^\.scalafmt\.conf$")
    if not g["formatter"]:
        if "prettier" in deps or "@biomejs/biome" in deps:
            g["formatter"] = ["package.json"]
        elif re.search(r"\[tool\.(black|ruff)", pyproject):
            g["formatter"] = ["pyproject.toml"]
        elif sum(langs.get(k, 0) for k in ("Go", "Dart", "Elixir")) / max(1, sum(langs.values())) > 0.5:
            g["formatter"] = ["built into the language toolchain"]
    g["linter"] = has(r"(^|/)\.eslintrc", r"^eslint\.config\.", r"^biome\.jsonc?$", r"^\.golangci\.ya?ml$", r"^\.rubocop\.yml$", r"^phpstan\.neon",
                      r"^\.flake8$", r"^\.pylintrc$", r"^ruff\.toml$", r"^clippy\.toml$", r"^analysis_options\.yaml$", r"^\.credo\.exs$")
    if not g["linter"]:
        if any(k in deps for k in ("eslint", "@biomejs/biome", "oxlint")):
            g["linter"] = ["package.json"]
        elif re.search(r"\[tool\.(ruff|pylint|flake8)", pyproject):
            g["linter"] = ["pyproject.toml"]
    g["type_checking"] = has(r"^tsconfig\.json$", r"^mypy\.ini$", r"^pyrightconfig\.json$")
    if not g["type_checking"]:
        if re.search(r"\[tool\.(mypy|pyright)", pyproject):
            g["type_checking"] = ["pyproject.toml"]
        elif typed_share > 0.6:
            g["type_checking"] = ["statically typed language"]
    g["strict_types"] = ["tsconfig.json"] if re.search(r'"strict"\s*:\s*true', tsconfig) else (["pyproject.toml"] if re.search(r"strict\s*=\s*true", pyproject) else [])
    g["tests"] = [f for f in files if TEST_PATH.search(f) and os.path.splitext(f)[1] in LANGS][:3]
    g["ci"] = ci_files
    g["secret_scanning"] = has(r"^\.gitleaks\.toml$", r"^\.secrets\.baseline$", r"^\.trufflehog")
    if not g["secret_scanning"] and re.search(r"gitleaks|trufflehog|detect-secrets|secret[-_ ]scan", ci_text + precommit):
        g["secret_scanning"] = ["pipeline or pre-commit"]
    g["dependency_updates"] = has(r"^\.github/dependabot\.ya?ml$", r"^renovate\.json5?$", r"^\.renovaterc", r"^\.github/renovate\.json5?$")
    g["dependency_audit"] = ["pipeline"] if re.search(r"npm audit|pnpm audit|yarn audit|pip-audit|osv-scanner|trivy|snyk|cargo audit|govulncheck|bundler-audit|dependency-review", ci_text) else []
    g["pre_commit_hooks"] = has(r"^\.pre-commit-config\.yaml$", r"^\.husky/", r"^lefthook\.ya?ml$")
    g["pull_request_template"] = [f for f in files if re.search(r"pull_request_template", f, re.I)][:1]
    g["code_owners"] = [f for f in files if os.path.basename(f) == "CODEOWNERS"][:1]
    g["agent_rules"] = has(r"^AGENTS\.md$", r"^CLAUDE\.md$", r"^\.cursor/rules", r"^\.github/copilot-instructions\.md$")
    g["design_docs"] = has(r"^docs/architecture/", r"(^|/)adr/", r"(^|/)ARCHITECTURE\.md$", r"(^|/)DESIGN\.md$")
    one_cmd = []
    if re.search(r"^(check|test|lint)\s*:", makefile, re.M):
        one_cmd.append("Makefile")
    if any(k in scripts for k in ("check", "test", "lint", "typecheck")):
        one_cmd.append("package.json scripts: " + ", ".join(k for k in ("check", "lint", "typecheck", "test") if k in scripts))
    g["one_command_checks"] = one_cmd
    g["static_security_analysis"] = ["pipeline"] if re.search(r"codeql|semgrep|sonar|bandit|gosec|brakeman", ci_text) else []
    g["coverage_reporting"] = ["pipeline or config"] if re.search(r"coverage|codecov|coveralls", ci_text) or any("coverage" in k for k in scripts) else []
    tracked_env = [l for l in git(root, "ls-files").splitlines() if re.search(r"(^|/)\.env(\.[\w-]+)?$", l) and not re.search(r"example|sample|template|dist", l, re.I)]
    return g, tracked_env, base, lower


LADDER = [
    (0, "Always", ["version_control", "gitignore", "formatter", "lockfile", "readme"]),
    (1, "A real product", ["linter", "type_checking", "tests", "ci", "secret_scanning", "dependency_updates", "pull_request_template"]),
    (2, "Customers depend on it", ["dependency_audit", "code_owners", "coverage_reporting", "one_command_checks"]),
    (3, "Scale or regulation", ["static_security_analysis"]),
]
LABELS = {"version_control": "version control", "gitignore": ".gitignore", "formatter": "formatter", "lockfile": "lockfile",
          "readme": "README", "linter": "linter", "type_checking": "type checking", "tests": "automated tests",
          "ci": "continuous integration", "secret_scanning": "secret scanning", "dependency_updates": "automated dependency updates",
          "pull_request_template": "pull-request template", "dependency_audit": "dependency audit in the pipeline",
          "code_owners": "code owners", "coverage_reporting": "coverage reporting", "one_command_checks": "one command to run the checks",
          "static_security_analysis": "static security analysis", "pre_commit_hooks": "pre-commit hooks",
          "agent_rules": "rules for coding agents (AGENTS.md)", "design_docs": "design docs or decision records", "strict_types": "strict type checking"}


def scan(root: str, max_files: int, since: str) -> dict:
    files, truncated = walk(root, max_files)
    langs, loc_by_file, test_loc, code_loc = {}, {}, 0, 0
    markers = {"TODO": 0, "FIXME": 0, "HACK": 0, "XXX": 0}
    suppressions, skipped, long_funcs, inline_tests = 0, [], [], 0
    for rel in files:
        ext = os.path.splitext(rel)[1].lower()
        lang = LANGS.get(ext)
        if not lang or rel.endswith((".min.js", ".d.ts")) or re.search(r"(^|/)(migrations?|generated|__generated__|snapshots?)(/|$)", rel):
            continue
        text = read(os.path.join(root, rel))
        loc = sum(1 for line in text.splitlines() if line.strip())
        if not loc:
            continue
        is_test = bool(TEST_PATH.search(rel))
        langs[lang] = langs.get(lang, 0) + loc
        loc_by_file[rel] = loc
        if is_test:
            test_loc += loc
            hits = len(SKIPPED.findall(text))
            if hits:
                skipped.append({"file": rel, "count": hits})
        else:
            code_loc += loc
            for m in MARKERS.findall(text):
                markers[m] += 1
            suppressions += len(SUPPRESS.findall(text))
            if ext == ".py":
                long_funcs += python_long_functions(rel, text)
            elif ext == ".rs":
                inline_tests += len(INLINE_TEST.findall(text))
    guard, tracked_env, _, _ = detect_guardrails(root, files, langs)
    if inline_tests and not guard.get("tests"):
        guard["tests"] = [f"{inline_tests} test functions inside source files"]
    level, missing_next, ladder = -1, [], []
    for num, name, keys in LADDER:
        missing = [LABELS[k] for k in keys if not guard.get(k)]
        ladder.append({"level": num, "name": name, "met": not missing, "missing": missing})
        if not missing and level == num - 1:
            level = num
        elif not missing_next and missing and level == num - 1:
            missing_next = missing
    churn = {}
    if guard["version_control"]:
        for line in git(root, "log", f"--since={since}", "--name-only", "--pretty=format:").splitlines():
            line = line.strip()
            if line in loc_by_file and not TEST_PATH.search(line):
                churn[line] = churn.get(line, 0) + 1
    hotspots = sorted(({"file": f, "commits": c, "lines": loc_by_file[f], "score": c * loc_by_file[f]} for f, c in churn.items() if c >= 3),
                      key=lambda h: -h["score"])[:10]
    large = sorted(({"file": f, "lines": n} for f, n in loc_by_file.items() if n > LARGE_FILE and not TEST_PATH.search(f)), key=lambda x: -x["lines"])[:10]
    return {
        "root": os.path.abspath(root), "files_scanned": len(files), "truncated": truncated,
        "languages": dict(sorted(langs.items(), key=lambda kv: -kv[1])),
        "lines": {"code": code_loc, "tests": test_loc, "test_to_code_ratio": round(test_loc / code_loc, 2) if code_loc else None,
                  "inline_test_functions": inline_tests},
        "guardrails": {k: v for k, v in guard.items()},
        "ladder": {"level_met": level, "levels": ladder, "missing_for_next_level": missing_next},
        "warnings": ([f"{len(tracked_env)} .env file(s) are tracked by git ({', '.join(tracked_env[:3])}): remove them from history and rotate anything they contain"] if tracked_env else []),
        "signals": {"large_files": large, "long_functions_python": sorted(long_funcs, key=lambda x: -x["lines"])[:10],
                    "markers": markers, "suppressed_checks": suppressions, "skipped_or_focused_tests": skipped[:10],
                    "hotspots": hotspots, "hotspot_window": since if guard["version_control"] else None},
        "notes": ["Thresholds are prompts to look closer, not rules.",
                  "Function length is measured for Python only; read the largest files in other languages by hand.",
                  "Hotspots are files changed in at least 3 commits in the window, ranked by commits x lines."],
    }


def to_markdown(r: dict) -> str:
    L = [f"### Quality scan: `{r['root']}`", ""]
    langs = ", ".join(f"{k} ({v:,} lines)" for k, v in list(r["languages"].items())[:5]) or "no source code detected"
    L.append(f"- Languages: {langs}")
    ratio = r["lines"]["test_to_code_ratio"]
    L.append(f"- Code: {r['lines']['code']:,} lines; tests: {r['lines']['tests']:,} lines" + (f" (ratio {ratio})" if ratio is not None else ""))
    if r.get("truncated"):
        L.append(f"- _Stopped at the file limit after {r['files_scanned']:,} files: the line counts and the list of large files cover only part of the project._")
    if r["lines"].get("inline_test_functions"):
        L.append(f"- Test functions written beside the code: {r['lines']['inline_test_functions']:,} (not in the line counts above, which only see test files)")
    lad = r["ladder"]
    met = lad["level_met"]
    L.append(f"- Guardrail ladder: " + (f"level {met} met ({lad['levels'][met]['name']})" if met >= 0 else "level 0 not yet met"))
    if lad["missing_for_next_level"]:
        L.append(f"- Missing for the next level: {', '.join(lad['missing_for_next_level'])}")
    for w in r["warnings"]:
        L.append(f"- **Warning:** {w}")
    L += ["", "| Guardrail | Present | Evidence |", "|---|---|---|"]
    for key, label in LABELS.items():
        ev = r["guardrails"].get(key) or []
        L.append(f"| {label} | {'yes' if ev else 'no'} | {', '.join(f'`{e}`' for e in ev[:2])} |")
    s = r["signals"]
    L += ["", "**Health signals**", ""]
    L.append(f"- Markers: " + ", ".join(f"{k} {v}" for k, v in s["markers"].items()) + f"; suppressed checks: {s['suppressed_checks']}")
    if s["skipped_or_focused_tests"]:
        L.append("- Skipped or focused tests: " + ", ".join(f"`{x['file']}` ({x['count']})" for x in s["skipped_or_focused_tests"][:5]))
    if s["large_files"]:
        L += ["", f"Files over {LARGE_FILE} lines of code:", "", "| File | Lines |", "|---|---|"] + [f"| `{x['file']}` | {x['lines']:,} |" for x in s["large_files"]]
    if s["long_functions_python"]:
        L += ["", f"Python functions over {LONG_FUNC} lines:", "", "| Function | File | Lines |", "|---|---|---|"] + \
             [f"| `{x['function']}` | `{x['file']}:{x['line']}` | {x['lines']} |" for x in s["long_functions_python"]]
    if s["hotspots"]:
        L += ["", f"Change hotspots (since {s['hotspot_window']}):", "", "| File | Commits | Lines |", "|---|---|---|"] + \
             [f"| `{x['file']}` | {x['commits']} | {x['lines']:,} |" for x in s["hotspots"]]
    elif s["hotspot_window"] is None:
        L += ["", "No git history available, so change hotspots were not computed."]
    L += [""] + [f"_{n}_" for n in r["notes"]]
    return "\n".join(L)


def _utf8_console() -> None:
    """Print UTF-8 everywhere: piped output on Windows otherwise uses a legacy code page and fails on some characters."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def main(argv=None) -> int:
    _utf8_console()
    ap = argparse.ArgumentParser(description="Read-only scan of quality guardrails and codebase health signals.")
    ap.add_argument("path", nargs="?", default=".")
    ap.add_argument("--format", choices=["md", "json"], default="md")
    ap.add_argument("--max-files", type=int, default=20000)
    ap.add_argument("--since", default="12 months ago", help="git history window for hotspots")
    args = ap.parse_args(sys.argv[1:] if argv is None else argv)
    if not os.path.isdir(args.path):
        print(f"quality_scan.py: not a directory: {args.path}", file=sys.stderr)
        return 2
    result = scan(args.path, args.max_files, args.since)
    print(json.dumps(result, indent=2) if args.format == "json" else to_markdown(result))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except UnicodeDecodeError as exc:  # say it plainly; a traceback helps nobody here
        sys.exit(f"{os.path.basename(__file__)}: a file it had to read is not UTF-8 text ({exc.reason}, byte {exc.start}). Save it as UTF-8 and run this again.")
    except OSError as exc:
        sys.exit(f"{os.path.basename(__file__)}: could not read or write {exc.filename or 'a file'}: {exc.strerror or exc}.")
