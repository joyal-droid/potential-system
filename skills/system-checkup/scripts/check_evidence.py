#!/usr/bin/env python3
"""Check that what a document states is tied to evidence that exists.

    check_evidence.py DOC [DOC ...] [--root DIR] [--policy refuse|label] [--paths evidence|all]
                      [--claims auto|error|warn|off] [--max-age 90] [--today YYYY-MM-DD]
                      [--require-table] [--strict] [--json]

It reads the three lists described in references/grounding.md:

    evidence        a table with a "Basis" column; rows E1, E2 ...
    assumptions     a table with an "Assumption" column; rows A1, A2 ...
    not confirmed   a table with a "Missing" column; rows U1, U2 ...

and verifies what a program can verify:

    - every basis is one of Seen, Ran, Checked, Calculated, Said, Practice, Judgment
    - a Seen row names a file that exists (exact spelling and case), a line inside it,
      and any quoted text really is in that file
    - a Checked row has an address and a date, and the date is recent
    - Practice and Judgment rows, assumptions and gaps do not carry a price, limit or version
    - every reference such as [E3] points at a row that exists
    - every price, limit, rate and version in the text points at a confirming row
    - with --paths all, every file named in backticks exists (write "(new)" after one you propose to create)

It cannot tell whether a page says what the document claims. That check is the author's.
Read-only. Files that look like secrets are never opened. Standard library only.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys

CONFIRMING = ("seen", "ran", "checked", "calculated", "said")
OTHER_BASES = ("practice", "judgment")
ALIASES = {"you said": "said", "standard practice": "practice", "judgement": "judgment", "run": "ran", "measured": "ran", "pasted": "said"}
ID = re.compile(r"\[([EAU]\d+)\]")
ROW_ID = re.compile(r"^[EAU]\d+$")
URL = re.compile(r"https?://[^\s|)>\]]+")
DATE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
TICK = re.compile(r"`([^`]+)`")
QUOTE = re.compile(r"\"([^\"]{3,})\"|\u201c([^\u201d]{3,})\u201d")
PLACEHOLDER_HOST = re.compile(r"https?://(?:www\.)?(?:example\.(?:com|org|net)|localhost|127\.0\.0\.1|your-|xxx)", re.I)
LABEL = re.compile(r"\((?:seen|ran|checked|calculated|said|you said|practice|our target|our trigger|our choice|our budget|example)\b[^)]*\)", re.I)
MEMORY_LABEL = re.compile(r"\(from memory[^)]*\)", re.I)
SEEN_LABEL = re.compile(r"\(seen\b([^)]*)\)", re.I)
NEW_MARK = re.compile(r"^\s*\((?:new|to create|proposed)\)", re.I)
SPECIFICS = [
    ("price", re.compile(r"[$\u20ac\u00a3\u20b9\u00a5]\s?\d|\b\d[\d,]*(?:\.\d+)?\s?(?:USD|EUR|GBP|INR|dollars?|euros?|pounds?|rupees?|cents?)\b"
                         r"|\b\d[\d,]*(?:\.\d+)?\s?(?:a|per|/)\s?(?:month|mo|year|yr|seat)\b", re.I)),
    ("percentage", re.compile(r"\b\d+(?:\.\d+)?\s?(?:%|percent\b)", re.I)),
    ("version", re.compile(r"\bv\d+(?:\.\d+)+\b|\b\d+\.\d+\.\d+\b|\bversion\s+\d"
                           r"|\b(?:PostgreSQL|Postgres|MySQL|MariaDB|SQLite|MongoDB|Redis|Node(?:\.js)?|Python|Java|Ruby|PHP|Rust|Next\.js|React|Django|Rails|Laravel"
                           r"|Ubuntu|Debian|Godot|Unity|Kubernetes|Docker|Android|iOS|Windows|macOS)\s+v?\d+(?:\.\d+)*\b|\bGo\s+\d+\.\d+", re.I)),
    ("size or quota", re.compile(r"\b\d[\d,]*(?:\.\d+)?\s?(?:KB|MB|GB|TB|MiB|GiB)\b")),
    ("rate", re.compile(r"\b\d[\d,]*(?:\.\d+)?\s?(?:requests?|reqs?|calls?|queries|writes|reads|messages|emails|tokens)\s?(?:/|per|a)\s?(?:s|sec|second|min|minute|hour|day|month)\b"
                        r"|\b\d[\d,]*\s?(?:rps|qps|tps)\b|\b\d[\d,]*\s?/\s?(?:s|sec|min|minute|hour|hr|day|month)\b", re.I)),
    ("time limit", re.compile(r"\b\d[\d,]*(?:\.\d+)?\s?(?:ms|milliseconds?)\b"
                              r"|\b(?:after|within|under|over|every|for|is|of|than|to|lasts?|expires?(?:\s+(?:after|in))?|timeout(?:\s+of)?|retention(?:\s+(?:is|of))?)\s+\d[\d,]*(?:\.\d+)?\s?(?:seconds?|secs?|minutes?|mins?|hours?|days?)\b", re.I)),
    ("count limit", re.compile(r"\b\d{2}[\d,]*\s?(?:concurrent\s+)?(?:users|connections|seats|instances|nodes|replicas|devices|tenants)\b", re.I)),
]
PATH_EXT = (".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".json", ".yml", ".yaml", ".toml", ".md", ".sql", ".go", ".rs", ".rb", ".java", ".kt",
            ".cs", ".php", ".html", ".css", ".scss", ".sh", ".tf", ".prisma", ".graphql", ".proto", ".xml", ".ini", ".cfg", ".lock", ".txt", ".csv", ".svelte", ".vue")


def _utf8_console() -> None:
    """Print UTF-8 everywhere: piped output on Windows otherwise uses a legacy code page and fails on some characters."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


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


def find_root(start: str) -> str:
    folder = os.path.abspath(start)
    while True:
        if os.path.exists(os.path.join(folder, ".git")):
            return folder
        parent = os.path.dirname(folder)
        if parent == folder:
            return os.getcwd()
        folder = parent


def read_policy(root: str) -> str:
    try:
        with open(os.path.join(root, "docs", "architecture", "project-profile.json"), encoding="utf-8") as fh:
            value = json.load(fh).get("unverified_facts")
    except (OSError, ValueError, AttributeError):
        value = None
    return value if value in ("refuse", "label") else "refuse"


def resolve(base: str, rel: str):
    """Find rel under base with exact spelling and case, so the answer is the same on every operating system."""
    rel = rel.replace("\\", "/").strip()
    parts = [p for p in rel.split("/") if p not in ("", ".")]
    if rel.startswith(("/", "~")) or re.match(r"^[A-Za-z]:", rel) or ".." in parts or not parts:
        return None, "is not a path inside the project"
    current = base
    for part in parts:
        try:
            names = os.listdir(current)
        except OSError:
            return None, "is not in the project"
        if part not in names:
            near = next((n for n in names if n.lower() == part.lower()), None)
            return None, f"is not in the project (there is a '{near}' with different capitals)" if near else "is not in the project"
        current = os.path.join(current, part)
    return current, None


def split_path(token: str):
    match = re.match(r"^(.*?):(\d+)(?:-(\d+))?$", token)
    if match:
        return match.group(1), int(match.group(2)), int(match.group(3) or match.group(2))
    return token, None, None


def looks_like_path(token: str, top_level: set) -> bool:
    if " " in token or token.startswith(("-", "@", "/", "~", "http", "$", ".", "#")) and not token.startswith(("./", ".github", ".claude", ".agents")):
        return False
    if any(ch in token for ch in "*<>{}()=|;,") or "://" in token:
        return False
    path = split_path(token)[0]
    if path.endswith("/"):
        return "/" in path.rstrip("/") or path.rstrip("/") in top_level
    first = re.sub(r"^\./", "", path.replace("\\", "/")).split("/")[0]
    if "/" in path:
        return first in top_level or path.lower().endswith(PATH_EXT)
    return path in top_level and "." in path


def is_file_token(token: str) -> bool:
    """A backticked token in a Where cell that names a file or folder, as opposed to a function or a command."""
    path = split_path(token)[0]
    return not token.startswith(("http", "-")) and " " not in path and ("/" in path or bool(re.search(r"\.\w{1,8}$", path)))


def squash(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def specifics_in(text: str) -> list:
    text = re.sub(r"https?://\S+", " ", DATE.sub(" ", TICK.sub(" ", text)))
    return [name for name, pattern in SPECIFICS if pattern.search(text)]


class Document:
    def __init__(self, path: str, root: str, policy: str, today: datetime.date, max_age: int, paths: str, claims: str, require_table: bool):
        self.path, self.root, self.policy, self.today, self.max_age = path, root, policy, today, max_age
        self.paths, self.require_table = paths, require_table
        self.claims = {"auto": "error" if policy == "refuse" else "warn"}.get(claims, claims)
        self.folder = os.path.dirname(os.path.abspath(path))
        self.findings, self.rows, self.table_lines = [], {}, set()
        self.ignored = None
        self.counts = {"confirmed": 0, "practice": 0, "judgment": 0, "from_memory": 0, "assumptions": 0, "not_confirmed": 0}
        try:
            self.top_level = set(os.listdir(root))
        except OSError:
            self.top_level = set()
        with open(path, encoding="utf-8") as fh:
            self.lines = fh.read().splitlines()
        self.prose = self._prose_lines()

    def add(self, level: str, code: str, message: str, line: int = 0):
        self.findings.append({"level": level, "code": code, "message": message, "line": line})

    # ---- reading
    def _prose_lines(self) -> list:
        """(line number, text) for every line outside code fences and HTML comments."""
        out, fence, comment = [], None, False
        for number, line in enumerate(self.lines, 1):
            stripped = line.strip()
            if fence:
                if stripped.startswith(fence):
                    fence = None
                continue
            if stripped.startswith(("```", "~~~")):
                fence = stripped[:3]
                continue
            text = line
            if comment:
                if "-->" not in text:
                    continue
                text, comment = text.split("-->", 1)[1], False
            text = re.sub(r"<!--.*?-->", " ", text)
            # a comment mark inside backticks or quotes is text being cited, not the start of a comment that would hide what follows
            masked = re.sub(r"`[^`]*`|\"[^\"]*\"", lambda m: "x" * len(m.group(0)), text)
            if "<!--" in masked:
                text, comment = text[:masked.index("<!--")], True
            out.append((number, text))
        return out

    def _tables(self):
        block = []
        for number, text in self.prose + [(0, "")]:
            if text.strip().startswith("|"):
                block.append((number, [c.strip() for c in text.strip().strip("|").split("|")]))
                continue
            if len(block) >= 2 and all(re.fullmatch(r":?-{2,}:?", c) for c in block[1][1] if c):
                yield block[0][0], [c.lower() for c in block[0][1]], block[2:]
            block = []

    def _is_project_file(self, token: str) -> bool:
        """A name the shape test does not take for a file (no extension, or a space in it) that is one in this project."""
        return not token.startswith(("http", "-")) and self._file_for(token)[3] is not None

    def _file_for(self, token: str):
        rel, first, last = split_path(token)
        full, problem = resolve(self.root, rel)
        if not full and self.folder != self.root:
            beside, _ = resolve(self.folder, rel)
            full, problem = (beside, None) if beside else (full, problem)
        return rel, first, last, full, problem

    def _check_cited_file(self, row: str, token: str, quotes: list, line: int, code: str = "seen"):
        rel, first, last, full, problem = self._file_for(token)
        if not full:
            self.add("error", code, f"{row} cites `{rel}`, which {problem}", line)
            return
        if os.path.isdir(full):
            return
        if is_secret(full):
            if quotes:
                self.add("error", code, f"{row} quotes from `{rel}`, which looks like a secrets file: cite its name only, never its contents", line)
            return
        if self.ignored is None:
            self.ignored = git_ignored(self.root)
        if is_ignored(os.path.relpath(full, self.root).replace(os.sep, "/"), self.ignored):
            if quotes:  # git ignores it, so it is local to one machine and may hold keys: never opened
                self.add("error", code, f"{row} quotes from `{rel}`, which git ignores: it is not part of the shared project and may hold local secrets. Cite a tracked file", line)
            return
        try:
            with open(full, encoding="utf-8", errors="replace") as fh:
                content = fh.read()
        except OSError as exc:
            self.add("error", code, f"{row} cites `{rel}`, which could not be read: {exc.strerror}", line)
            return
        total = content.count("\n") + 1
        if first and (first < 1 or last > total):
            self.add("error", code, f"{row} cites line {first if first == last else f'{first}-{last}'} of `{rel}`, which has {total} lines", line)
        flat = squash(content)
        for quote in quotes:
            if squash(quote) not in flat:
                self.add("error", "quote", f"{row} quotes \"{quote[:60]}\" from `{rel}`, and that text is not in the file", line)

    # ---- the three lists
    def check_tables(self):
        evidence = 0
        for start, header, rows in self._tables():
            col = lambda *names: next((i for i, h in enumerate(header) if any(h == n or h.startswith(n) for n in names)), None)
            basis_col = col("basis")
            kind = "evidence" if basis_col is not None else "assumption" if col("assumption") is not None else "gap" if col("missing", "not confirmed") is not None else None
            if not kind or not header or header[0] not in ("#", "id", "no", "no."):
                continue  # the three lists always start with an identifier column; other tables are ordinary text
            for number, cells in rows:
                self.table_lines.add(number)
                cell = lambda i: cells[i] if i is not None and i < len(cells) else ""
                row = cells[0] if cells else ""
                if not any(cells):
                    continue
                if not ROW_ID.match(row):
                    self.add("error", "id", f"the first cell of a row in the {kind} table should be an identifier such as {'EAU'[['evidence', 'assumption', 'gap'].index(kind)]}1 (found '{row[:20]}')", number)
                    continue
                if row in self.rows:
                    self.add("error", "id", f"{row} is used twice (also on line {self.rows[row]['line']})", number)
                self.rows[row] = {"line": number, "basis": None}
                if kind == "evidence":
                    evidence += 1
                    self._evidence_row(row, cell(col("fact", "claim", "finding", "what")) or cell(1), cell(basis_col), cell(col("where", "source", "evidence", "reference")), cell(col("checked", "date", "when")), number)
                elif kind == "assumption":
                    self.counts["assumptions"] += 1
                    text = cell(col("assumption"))
                    if not cell(col("if it is wrong", "if wrong", "what breaks")) or not cell(col("cheapest way", "how to check", "test")):
                        self.add("error", "assumption", f"{row} needs both what breaks if it is wrong and the cheapest way to check it", number)
                    found = specifics_in(text)
                    if found and self.policy == "refuse":
                        self.add("error", "assumption", f"{row} carries a {found[0]}: a figure or version cannot be assumed. Confirm it, or list it under what could not be confirmed, without the value", number)
                else:
                    self.counts["not_confirmed"] += 1
                    if not cell(col("where to confirm", "where", "how to")):
                        self.add("error", "gap", f"{row} should say where it can be confirmed", number)
                    found = specifics_in(cell(col("missing", "not confirmed")))
                    if found and self.policy == "refuse":
                        self.add("warning", "gap", f"{row} states a {found[0]} while saying it is not confirmed: name what is missing and leave the value out", number)
        if self.require_table and not evidence:
            self.add("error", "table", "no evidence table found: add 'What we know' with the columns #, Fact, Basis, Where, Checked (references/grounding.md)")

    def _evidence_row(self, row, fact, basis_text, where, checked, line):
        word = re.sub(r"[^a-z ]", " ", basis_text.lower()).strip()
        basis = next((ALIASES.get(w, w) for w in (word, " ".join(word.split()[:2]), word.split()[0] if word else "") if ALIASES.get(w, w) in CONFIRMING + OTHER_BASES), None)
        self.rows[row]["basis"] = basis
        if basis is None:
            if word.startswith(("assumed", "from memory", "memory")):
                if self.policy == "label":
                    self.counts["from_memory"] += 1
                    self.add("warning", "memory", f"{row} is from memory and not checked: confirm it before relying on it", line)
                    if not where:
                        self.add("error", "memory", f"{row} should say where it can be confirmed", line)
                else:
                    self.add("error", "memory", f"{row} is not confirmed. Confirm it, or move it to 'What could not be confirmed' and leave the value out", line)
            elif word.startswith(("unknown", "not confirmed")):
                self.add("error", "basis", f"{row} is unknown: it belongs in 'What could not be confirmed', not in the evidence", line)
            else:
                self.add("error", "basis", f"{row} has the basis '{basis_text[:30]}'. Use one of: Seen, Ran, Checked, Calculated, Said, Practice, Judgment", line)
            return
        self.counts["confirmed" if basis in CONFIRMING else basis] += 1
        ticks = TICK.findall(where)
        quotes = [a or b for a, b in QUOTE.findall(TICK.sub(" ", where))]
        if basis == "seen":
            files = [t for t in ticks if is_file_token(t) or self._is_project_file(t)]
            if not files:
                self.add("error", "seen", f"{row} is Seen but names no file: put the path in backticks", line)
            for index, token in enumerate(files):
                self._check_cited_file(row, token, quotes if index == 0 and len(files) == 1 else [], line)
            if len(files) > 1 and quotes:
                self._check_quote_in_any(row, files, quotes, line)
        elif basis == "ran":
            if not ticks:
                self.add("error", "ran", f"{row} is Ran but shows no command: put the command in backticks", line)
        elif basis == "checked":
            urls = URL.findall(where)
            if not urls:
                self.add("error", "checked", f"{row} is Checked but gives no address", line)
            elif any(PLACEHOLDER_HOST.match(u) for u in urls):
                self.add("error", "checked", f"{row} cites a placeholder address ({urls[0][:50]})", line)
            self._check_date(row, checked or where, line)
        elif basis == "calculated":
            files = [t for t in ticks if looks_like_path(t, self.top_level) or t.lower().endswith(PATH_EXT)]
            for token in files:
                self._check_cited_file(row, token, [], line, "calculated")
            if not files and not re.search(r"\d", where):
                self.add("error", "calculated", f"{row} is Calculated but shows neither the sum nor the estimate file", line)
        elif not where:
            self.add("error", basis, f"{row} should say where it comes from" + (": the developer's words or when they said it" if basis == "said" else ""), line)
        if basis in OTHER_BASES:
            found = specifics_in(fact)
            if found:
                self.add("error", basis, f"{row} states a {found[0]} on the basis of {basis}: confirm it (Seen, Ran, Checked, Calculated or Said), or leave the value out", line)

    def _check_quote_in_any(self, row, files, quotes, line):
        texts = []
        for token in files:
            full = self._file_for(token)[3]
            if full and os.path.isfile(full) and not is_secret(full):
                try:
                    with open(full, encoding="utf-8", errors="replace") as fh:
                        texts.append(squash(fh.read()))
                except OSError:
                    pass
        for quote in quotes:
            if not any(squash(quote) in text for text in texts):
                self.add("error", "quote", f"{row} quotes \"{quote[:60]}\", and that text is in none of the files it cites", line)

    def _check_date(self, row, text, line):
        match = DATE.search(text)
        if not match:
            self.add("error", "checked", f"{row} is Checked but has no date (write it as YYYY-MM-DD)", line)
            return
        try:
            when = datetime.date(*map(int, match.groups()))
        except ValueError:
            self.add("error", "checked", f"{row} has an impossible date ({match.group(0)})", line)
            return
        age = (self.today - when).days
        if age < -1:
            self.add("error", "checked", f"{row} was checked on {when}, which is in the future", line)
        elif age > self.max_age:
            self.add("warning", "stale", f"{row} was checked on {when}, {age} days ago: check it again before relying on it", line)

    # ---- the text
    def check_references(self):
        for number, text in self.prose:
            for ref in ID.findall(text):
                if ref not in self.rows:
                    self.add("error", "reference", f"the text refers to [{ref}], and there is no such row", number)

    def check_claims(self):
        if self.claims == "off":
            return
        for number, text in self.prose:
            if number in self.table_lines or text.lstrip().startswith("#") or not text.strip():
                continue
            found = specifics_in(text)
            if not found:
                continue
            cited = [self.rows[r] for r in ID.findall(text) if r in self.rows]
            if any(r["basis"] in CONFIRMING for r in cited) or LABEL.search(text) or (self.policy == "label" and (MEMORY_LABEL.search(text) or cited)):
                continue
            hint = "it cites only rows that do not confirm a figure" if cited else "cite the row that confirms it, such as [E2], or take the value out"
            self.add("warning" if self.claims == "warn" else "error", "claim", f"a {found[0]} is stated without a confirmed basis: {hint}. Text: \"{squash(text)[:70]}\"", number)

    def check_labels_and_paths(self):
        for number, text in self.prose:
            for inner in SEEN_LABEL.findall(text):
                for token in TICK.findall(inner):
                    self._check_cited_file("the text", token, [], number, "seen")
            if self.paths != "all" or number in self.table_lines:
                continue
            for match in TICK.finditer(text):
                token = match.group(1)
                if not looks_like_path(token, self.top_level) or NEW_MARK.match(text[match.end():]):
                    continue
                rel, _, _, full, problem = self._file_for(token)
                if not full:
                    self.add("error", "path", f"`{rel}` {problem}. If you propose to create it, write (new) after it", number)

    def run(self) -> dict:
        self.check_tables()
        self.check_references()
        self.check_claims()
        self.check_labels_and_paths()
        self.findings.sort(key=lambda f: (f["line"], f["level"]))
        return {"path": self.path, "policy": self.policy, "counts": self.counts, "findings": self.findings}


def check(path: str, root=None, policy=None, today=None, max_age: int = 90, paths: str = "evidence", claims: str = "auto", require_table: bool = False) -> dict:
    root = os.path.abspath(root) if root else find_root(os.path.dirname(os.path.abspath(path)))
    return Document(path, root, policy or read_policy(root), today or datetime.date.today(), max_age, paths, claims, require_table).run()


def summary(result: dict) -> str:
    c = result["counts"]
    parts = [f"{c['confirmed']} confirmed", f"{c['practice']} practice", f"{c['judgment']} judgment"]
    if c["from_memory"]:
        parts.append(f"{c['from_memory']} from memory")
    return f"evidence: {', '.join(parts)}; {c['assumptions']} assumption(s); {c['not_confirmed']} not confirmed; policy: {result['policy']}"


def main(argv=None) -> int:
    _utf8_console()
    ap = argparse.ArgumentParser(description="Check that a document's statements are tied to evidence that exists.")
    ap.add_argument("docs", nargs="+", help="Markdown documents to check")
    ap.add_argument("--root", help="the project folder that cited paths are relative to (default: the enclosing git repository)")
    ap.add_argument("--policy", choices=["refuse", "label"], help="what to do about unconfirmed specifics (default: the project profile, else refuse)")
    ap.add_argument("--paths", choices=["evidence", "all"], default="evidence", help="'all' also requires every file named in backticks to exist")
    ap.add_argument("--claims", choices=["auto", "error", "warn", "off"], default="auto", help="how to treat a price, limit or version with no confirmed basis")
    ap.add_argument("--max-age", type=int, default=90, help="days after which a Checked row is stale")
    ap.add_argument("--today", help="treat this date (YYYY-MM-DD) as today")
    ap.add_argument("--require-table", action="store_true", help="fail when the document has no evidence table")
    ap.add_argument("--strict", action="store_true", help="treat warnings as errors")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        today = datetime.date.fromisoformat(args.today) if args.today else None
    except ValueError:
        print("check_evidence.py: --today must be YYYY-MM-DD", file=sys.stderr)
        return 2
    results = []
    for path in args.docs:
        try:
            results.append(check(path, args.root, args.policy, today, args.max_age, args.paths, args.claims, args.require_table))
        except OSError as exc:
            print(f"check_evidence.py: {path}: {exc.strerror or exc}", file=sys.stderr)
            return 2
    errors = sum(1 for r in results for f in r["findings"] if f["level"] == "error")
    warnings = sum(1 for r in results for f in r["findings"] if f["level"] == "warning")
    if args.json:
        print(json.dumps({"documents": results, "errors": errors, "warnings": warnings}, indent=2))
    else:
        for result in results:
            print(f"{result['path']}: {summary(result)}")
            for f in result["findings"]:
                print(f"  {f['level'].upper():7} [{f['code']}]" + (f" line {f['line']}:" if f["line"] else "") + f" {f['message']}")
        print(f"{errors} error(s), {warnings} warning(s)" + (" - nothing unconfirmed found" if not errors and not warnings else ""))
    return 1 if errors or (args.strict and warnings) else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except UnicodeDecodeError as exc:  # say it plainly; a traceback helps nobody here
        sys.exit(f"{os.path.basename(__file__)}: a file it had to read is not UTF-8 text ({exc.reason}, byte {exc.start}). Save it as UTF-8 and run this again.")
    except OSError as exc:
        sys.exit(f"{os.path.basename(__file__)}: could not read or write {exc.filename or 'a file'}: {exc.strerror or exc}.")
