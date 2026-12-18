#!/usr/bin/env python3
"""Lint a system design document produced from assets/design-doc-template.md.

    check_design_doc.py docs/architecture/<slug>/DESIGN.md [--json] [--strict] [--validate-mermaid]

Errors are things that make the document unfinished or broken: leftover template
guidance, missing sections, empty stack cells, dead local links. Warnings are
judgment calls worth a second look, including the two proportionality checks:

  * possible overbuilding  - heavyweight technology the sizing profile has not earned
  * possible underbuilding - essentials the load or criticality level calls for but
                             the document never addresses

Exit status: 0 clean (or warnings only), 1 errors (or warnings with --strict), 2 usage.
Standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field

LOAD_ORDER = ["S", "M", "L", "XL"]
MERMAID_TYPES = (
    "flowchart", "graph", "sequenceDiagram", "erDiagram", "stateDiagram", "classDiagram", "C4Context",
    "C4Container", "C4Component", "gantt", "journey", "timeline", "mindmap", "architecture-beta", "block-beta",
    "quadrantChart", "pie", "requirementDiagram", "gitGraph", "sankey-beta", "xychart-beta",
)

COMMON_SECTIONS = [
    ("Summary", r"summary"), ("Context and goals", r"context|goals"), ("Requirements", r"requirement"),
    ("Sizing", r"sizing"), ("Architecture overview", r"architecture"), ("Technology stack", r"stack"),
    ("Data design", r"\bdata\b"), ("Key flows", r"flow"), ("Security and privacy", r"security"),
    ("Cost", r"cost"), ("Delivery plan", r"delivery|roadmap|\bplan\b"), ("Risks and open questions", r"risk"),
    ("Decision log", r"decision"), ("Next steps", r"next steps"), ("Glossary", r"glossary"),
]
RUNBOOK_SECTIONS = [
    ("The system at a glance", r"glance"), ("Shipping a change", r"shipping|deploy"), ("Is it healthy?", r"health"),
    ("When something breaks", r"breaks|incident"), ("Backups and recovery", r"backup"),
    ("Growth watchlist", r"watchlist|growth"), ("Routine care", r"routine"),
]
LEAN_SECTIONS = [("Running it", r"running|operations|run and scale")]
FULL_SECTIONS = [
    ("Interfaces", r"interface|\bapis?\b"), ("Scalability and performance", r"scalab|performance"),
    ("Reliability", r"reliab"), ("Operations", r"operation"),
]


@dataclass
class Profile:
    load: str = "M"
    crit: str = "C1"
    team: str = "T0"
    depth: str = "standard"

    def load_at_least(self, tier: str) -> bool:
        return LOAD_ORDER.index(self.load) >= LOAD_ORDER.index(tier)


# (pattern, label, earned_if(profile), cheaper alternative)
HEAVY = [
    (r"kubernetes|\bk8s\b|\beks\b|\bgke\b|\baks\b", "Kubernetes",
     lambda p: p.load_at_least("L") or p.team in ("T1", "T2"),
     "a managed container service or PaaS runs a handful of services with far less to operate"),
    (r"kafka|pulsar|kinesis|redpanda|event hubs", "an event-streaming log",
     lambda p: p.load_at_least("L"),
     "a queue, or a database-backed queue, covers background jobs and simple events"),
    (r"microservice|service mesh|istio|linkerd", "microservices or a service mesh",
     lambda p: p.team in ("T1", "T2"),
     "a modular monolith stays one deployable until team count forces a split"),
    (r"shard|vitess|citus|cockroach|spanner|yugabyte|tidb|cassandra|scylla", "sharding or a distributed database",
     lambda p: p.load_at_least("L"),
     "one primary with a standby, replicas and table partitioning goes a long way"),
    (r"multi-region|multi region|active-active|active/active", "multi-region deployment",
     lambda p: p.load_at_least("L") or p.crit == "C2",
     "several availability zones in one region meet most availability targets"),
    (r"elasticsearch|opensearch|\bsolr\b", "a dedicated search cluster",
     lambda p: p.load_at_least("M"),
     "database full-text search handles small catalogs"),
    (r"\bcqrs\b|event sourcing|event-sourc", "CQRS or event sourcing",
     lambda p: False,
     "plain CRUD with an audit table is simpler unless history is the product"),
    (r"data lake|lakehouse|snowflake|databricks|\bspark\b|\bflink\b|redshift|bigquery", "a data warehouse or lake platform",
     lambda p: p.load_at_least("M"),
     "a read replica plus SQL covers early analytics"),
    (r"graphql federation|federated graph", "GraphQL federation",
     lambda p: p.team == "T2",
     "one schema, or REST, is enough until several teams own parts of the graph"),
]

ALL = lambda p: True  # noqa: E731
C1_UP = lambda p: p.crit in ("C1", "C2")  # noqa: E731
C2 = lambda p: p.crit == "C2"  # noqa: E731
# (id, applies(profile), [patterns that must ALL appear somewhere], message)
FLOOR = [
    ("backups", ALL, [r"backup", r"restor"], "backups and a tested restore"),
    ("transport-encryption", ALL, [r"\btls\b|https|in transit"], "encryption in transit (TLS)"),
    ("secrets", ALL, [r"secret"], "how secrets are stored and rotated"),
    ("authentication", ALL, [r"authenticat|sign-?in|log-?in|\bsso\b|oauth|oidc|passkey"], "how users and services authenticate"),
    ("monitoring", ALL, [r"alert", r"monitor|metric|observab"], "monitoring and alerting"),
    ("rollback", ALL, [r"roll ?back|revert"], "how a bad release is rolled back"),
    ("rate-limiting", C1_UP, [r"rate.?limit|throttl"], "rate limiting or abuse protection"),
    ("staging", C1_UP, [r"staging|pre-?prod|preview environment"], "a pre-production environment"),
    ("idempotency", C1_UP, [r"idempot"], "idempotent handling of retries"),
    ("schema-migrations", C1_UP, [r"migration"], "how schema changes are migrated"),
    ("recovery-objectives", C2, [r"\brpo\b", r"\brto\b"], "explicit RPO and RTO with a recovery plan"),
    ("failover", C2, [r"multi-az|multi-zone|availability zone|standby|failover"], "redundancy across availability zones with failover"),
    ("audit-trail", C2, [r"audit"], "an audit trail for sensitive actions"),
    ("encryption-at-rest", C2, [r"at rest|\bkms\b|key management"], "encryption at rest and key management"),
    ("threat-model", C2, [r"threat"], "a threat model, even a short one"),
    ("service-levels", lambda p: p.load_at_least("M") or p.crit == "C2", [r"\bslos?\b|service level|error budget"], "service level objectives"),
    ("async-work", lambda p: p.load_at_least("M"), [r"queue|worker|background job"], "where slow or failure-prone work runs (queue and workers, or why not)"),
    ("caching", lambda p: p.load_at_least("M"), [r"cach"], "the caching strategy (or an explicit decision not to cache)"),
    ("load-testing", lambda p: p.load_at_least("L"), [r"load.?test|performance test|soak test"], "load testing before launch"),
    ("autoscaling", lambda p: p.load_at_least("L"), [r"auto-?scal"], "autoscaling policy"),
    ("data-growth", lambda p: p.load_at_least("L"), [r"partition|shard|archiv"], "how large tables are partitioned, sharded or archived"),
]
PAYMENT_WORDS = r"payment|checkout|billing|wallet|payout|refund|ledger|invoice|card charge"


@dataclass
class Finding:
    level: str
    code: str
    message: str
    line: int = 0


@dataclass
class Section:
    title: str
    start: int
    end: int
    lines: list = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n".join(self.lines)


@dataclass
class Table:
    header: list
    rows: list
    line: int


def _cells(line: str) -> list:
    inner = line.strip()
    if inner.startswith("|"):
        inner = inner[1:]
    if inner.endswith("|"):
        inner = inner[:-1]
    return [c.strip() for c in re.split(r"(?<!\\)\|", inner)]


def parse_tables(lines: list, offset: int = 0) -> list:
    tables, i = [], 0
    while i < len(lines):
        if lines[i].lstrip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|?\s*:?-{2,}", lines[i + 1]):
            header, rows, start = _cells(lines[i]), [], i
            i += 2
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append(_cells(lines[i]))
                i += 1
            tables.append(Table(header, rows, offset + start + 1))
        else:
            i += 1
    return tables


def _blank(cell: str) -> bool:
    return re.sub(r"<!--.*?-->", "", cell).strip().lower() in ("", "-", "--", "n/a", "na", "none", "tbd", "todo", "?")


def _words(text: str) -> int:
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.S)
    return len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'%./-]*", text))


class Doc:
    def __init__(self, path: str):
        self.path = path
        self.dir = os.path.dirname(os.path.abspath(path))
        with open(path, encoding="utf-8") as fh:
            self.raw = fh.read()
        self.lines = self.raw.splitlines()
        self.findings: list = []
        self.fences = []  # (lang, start_line, body)
        self.prose = []  # lines with fenced code blanked out
        self._split_fences()
        self.sections = self._split_sections()
        self.profile = self._read_profile()

    def add(self, level, code, message, line=0):
        self.findings.append(Finding(level, code, message, line))

    def _split_fences(self):
        in_fence, lang, start, body = False, "", 0, []
        for idx, line in enumerate(self.lines):
            stripped = line.strip()
            if stripped.startswith("```") or stripped.startswith("~~~"):
                if not in_fence:
                    in_fence, lang, start, body = True, stripped[3:].strip().split(" ")[0].lower(), idx + 1, []
                else:
                    in_fence = False
                    self.fences.append((lang, start, "\n".join(body)))
                self.prose.append("")
            elif in_fence:
                body.append(line)
                self.prose.append("")
            else:
                self.prose.append(line)
        if in_fence:
            self.add("error", "unclosed-code-fence", "a fenced code block is never closed", start)

    def _split_sections(self) -> list:
        sections, current = [], None
        for idx, line in enumerate(self.prose):
            m = re.match(r"^##\s+(?:\d+\.\s*)?(.+?)\s*$", line)
            if m and not line.startswith("###"):
                if current:
                    current.end = idx
                    sections.append(current)
                current = Section(m.group(1), idx + 1, len(self.prose))
            elif current is not None:
                current.lines.append(line)
        if current:
            sections.append(current)
        return sections

    def section(self, pattern: str):
        for s in self.sections:
            if re.search(pattern, s.title, re.I):
                return s
        return None

    def _read_profile(self) -> Profile:
        head = "\n".join(self.prose[:40])
        p = Profile()
        found = True
        m = re.search(r"\bLoad\s+(XL|S|M|L)\b", head)
        p.load, found = (m.group(1), found) if m else (p.load, False)
        m = re.search(r"\bCriticality\s+(C[0-2])\b", head)
        p.crit, found = (m.group(1), found) if m else (p.crit, False)
        m = re.search(r"\bTeam\s+(T[0-2])\b", head)
        p.team, found = (m.group(1), found) if m else (p.team, False)
        m = re.search(r"Doc depth\s*\|\s*(lean|standard|deep)\b", head, re.I)
        p.depth, found = (m.group(1).lower(), found) if m else (p.depth, False)
        if not found:
            self.add("error", "profile-header", "the header table must state 'Sizing profile | Load <S|M|L|XL> · Criticality <C0-C2> · Team <T0-T2>' and 'Doc depth | lean|standard|deep'", 1)
        return p

    # ------------------------------------------------------------ checks
    def check_placeholders(self):
        open_q = self.section(r"risk|open question")
        for idx, line in enumerate(self.prose):
            n = idx + 1
            if "{{" in line or "}}" in line:
                self.add("error", "placeholder", "unfilled {{placeholder}}", n)
            if "GUIDE:" in line:
                self.add("error", "template-guidance", "template guidance comment was left in; replace it with content or delete it", n)
            if re.search(r"<!--\s*(BEGIN:|END\s*-->)", line):
                self.add("error", "template-marker", "template depth marker was left in", n)
            if re.search(r"\b(TBD|TODO|FIXME|XXX)\b|lorem ipsum", line, re.I if "lorem" in line.lower() else 0):
                inside_open = open_q is not None and open_q.start <= n <= open_q.end
                if not inside_open:
                    self.add("error", "unfinished", "TBD/TODO outside 'Risks and open questions'; resolve it, or record it there as an open question", n)

    def check_sections(self):
        required = list(COMMON_SECTIONS) + (LEAN_SECTIONS if self.profile.depth == "lean" else FULL_SECTIONS)
        for label, pattern in required:
            s = self.section(pattern)
            if s is None:
                self.add("error", "missing-section", f"missing section '{label}' (required at doc depth '{self.profile.depth}')")
            elif _words(s.text) < 25 and not re.search(r"decision|appendix|glossary|next steps", s.title, re.I):
                self.add("error", "thin-section", f"section '{s.title}' has almost no content", s.start)

    def check_requirements(self):
        s = self.section(r"requirement")
        if not s:
            return
        ids = set(re.findall(r"\bA\d{1,2}\b", s.text))
        need = 2 if self.profile.depth == "lean" else 3
        if len(ids) < need:
            self.add("error", "assumptions", f"the assumptions table lists {len(ids)} assumption(s); record at least {need} (everything inferred rather than stated by the user)", s.start)
        targets = re.findall(r"\d[\d,.]*\s?(?:%|ms\b|s\b|sec|min|h\b|hours?|days?|rps|qps|tps|/s|GB|TB|MB|users|requests)", s.text, re.I)
        if len(targets) < 3:
            self.add("warning", "unquantified-targets", "quality attributes need numbers: fewer than three quantified targets found in Requirements", s.start)

    def check_sizing(self):
        s = self.section(r"sizing")
        if not s:
            return
        tables = parse_tables(s.lines, s.start)
        deferred = next((t for t in tables if any(re.search(r"add it when|trigger", h, re.I) for h in t.header)), None)
        built = next((t for t in tables if any(re.search(r"earns it|earned", h, re.I) for h in t.header)), None)
        need = 2 if self.profile.depth == "lean" else 3
        rows = [r for r in (deferred.rows if deferred else []) if not all(_blank(c) for c in r)]
        if deferred is None:
            self.add("error", "complexity-budget", "Sizing needs a 'Deliberately not built' table with an 'Add it when (trigger)' column", s.start)
        else:
            if len(rows) < need:
                self.add("error", "complexity-budget", f"'Deliberately not built' lists {len(rows)} item(s); name at least {need} things you chose not to build and the trigger that would add each", deferred.line)
            for r in rows:
                if len(r) < 3 or _blank(r[-1]):
                    self.add("error", "complexity-budget", f"'{r[0]}' is deferred without a trigger for when to add it", deferred.line)
        if built is None or not [r for r in built.rows if not all(_blank(c) for c in r)]:
            self.add("warning", "complexity-budget", "'Built now' table is missing or empty: list each non-trivial component and what earns it at this size", s.start)
        floor_items = [l for l in s.lines if re.match(r"^\s*[-*]\s*\[[ xX]\]\s*\S", l)]
        unchecked = [l for l in floor_items if re.match(r"^\s*[-*]\s*\[ \]", l)]
        if len(floor_items) < 4:
            self.add("error", "floor", f"the floor checklist has {len(floor_items)} item(s); list the essentials for criticality {self.profile.crit} and how each is covered", s.start)
        if unchecked:
            deviations = self.deviation_text()
            open_items = []
            for item in unchecked:
                words = {w for w in re.findall(r"[a-z][a-z-]{4,}", item.lower())} - {"accepted", "deviation", "partly", "covered", "section", "which", "their", "there"}
                if sum(1 for w in words if w in deviations) >= 2:
                    self.add("accepted", "floor", "a floor item is not fully covered and is recorded as an accepted deviation: " + re.sub(r"^\s*[-*]\s*\[ \]\s*", "", item)[:90], s.start)
                else:
                    open_items.append(item)
            if open_items:
                self.add("warning", "floor", f"{len(open_items)} floor item(s) are unchecked and not recorded under accepted deviations: cover them, or record the gap with its risk", s.start)
        self._built_table = built

    def stack_table(self):
        s = self.section(r"stack")
        if not s:
            return None, None
        for t in parse_tables(s.lines, s.start):
            if any(re.fullmatch(r"choice", h, re.I) for h in t.header):
                return s, t
        return s, None

    def check_stack(self):
        s, t = self.stack_table()
        if not s:
            return
        if t is None:
            self.add("error", "stack-table", "Technology stack needs a table with columns Layer | Choice | Why | Alternatives considered | Revisit when", s.start)
            return
        header = [h.lower() for h in t.header]
        for col in ("why", "alternatives", "revisit"):
            if not any(col in h for h in header):
                self.add("error", "stack-table", f"stack table is missing a '{col}' column", t.line)
        rows = [r for r in t.rows if not all(_blank(c) for c in r)]
        need = 3 if self.profile.depth == "lean" else 4
        if len(rows) < need:
            self.add("error", "stack-table", f"stack table has {len(rows)} row(s); expected at least {need} layers", t.line)
        for r in rows:
            for h, cell in zip(header, r + [""] * (len(header) - len(r))):
                if _blank(cell):
                    self.add("error", "stack-table", f"stack row '{r[0]}': empty '{h}' cell (every choice needs a reason, the alternatives weighed and a trigger to revisit)", t.line)
        m = re.search(r"checked on:\s*(.*)", s.text, re.I)
        if not m or len(re.sub(r"<!--.*?-->", "", m.group(1)).strip()) < 4:
            self.add("warning", "stack-currency", "say when and how versions, pricing and licences were verified (or that they were not)", s.start)

    def check_links(self):
        seen = set()
        pattern = re.compile(r"!?\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)|(?:src|srcset|href)=\"([^\"]+)\"")
        for idx, line in enumerate(self.prose):
            for m in pattern.finditer(line):
                target = (m.group(1) or m.group(2) or "").strip()
                if not target or re.match(r"^(?:[a-z][a-z0-9+.-]*:|#|//)", target, re.I):
                    continue
                local = target.split("#")[0].split("?")[0]
                if not local or (local, idx) in seen:
                    continue
                seen.add((local, idx))
                if not os.path.exists(os.path.join(self.dir, local.replace("%20", " "))):
                    self.add("error", "broken-link", f"linked file does not exist: {target}", idx + 1)

    def check_diagrams(self):
        images = [l for l in self.prose if re.search(r"!\[[^\]]*\]\([^)]+\)|<img\s", l)]
        mermaid = [f for f in self.fences if f[0] == "mermaid"]
        total = len(images) + len(mermaid)
        need = {"lean": 2, "standard": 3, "deep": 4}[self.profile.depth]
        arch = self.section(r"architecture")
        if arch:
            in_arch = [l for l in arch.lines if re.search(r"!\[[^\]]*\]\([^)]+\)|<img\s", l)]
            in_arch_fence = [f for f in mermaid if arch.start <= f[1] <= arch.end]
            if not in_arch and not in_arch_fence:
                self.add("error", "diagram", "Architecture overview has no diagram (embed the rendered SVG or a Mermaid block)", arch.start)
        if total < need:
            self.add("warning", "diagram", f"{total} diagram(s) found; a '{self.profile.depth}' doc usually needs at least {need} (overview, key flow, data model)")
        for lang, start, body in mermaid:
            first = next((l.strip() for l in body.splitlines() if l.strip() and not l.strip().startswith("%%") and not l.strip().startswith("---")), "")
            if not first:
                self.add("error", "mermaid", "empty Mermaid block", start)
            elif not first.startswith(MERMAID_TYPES):
                self.add("error", "mermaid", f"Mermaid block does not start with a diagram type (found '{first[:30]}')", start)

    def validate_mermaid(self):
        mmdc = shutil.which("mmdc")
        blocks = [f for f in self.fences if f[0] == "mermaid"]
        if not blocks:
            return
        if not mmdc:
            self.add("warning", "mermaid", "--validate-mermaid requested but the mermaid CLI (mmdc) is not installed; syntax was not verified")
            return
        with tempfile.TemporaryDirectory() as tmp:
            for i, (_, start, body) in enumerate(blocks):
                src, out = os.path.join(tmp, f"d{i}.mmd"), os.path.join(tmp, f"d{i}.svg")
                with open(src, "w", encoding="utf-8") as fh:
                    fh.write(body + "\n")
                try:
                    proc = subprocess.run([mmdc, "-i", src, "-o", out, "-q"], capture_output=True, encoding="utf-8", errors="replace", timeout=90)
                except (OSError, subprocess.TimeoutExpired) as exc:
                    self.add("warning", "mermaid", f"could not run mmdc: {exc}", start)
                    return
                if proc.returncode != 0 or not os.path.exists(out):
                    detail = (proc.stderr or proc.stdout).strip().splitlines()
                    self.add("error", "mermaid", "Mermaid block fails to render: " + (detail[0][:160] if detail else "unknown error"), start)

    def check_decisions(self):
        s = self.section(r"decision")
        if not s:
            return
        tables = parse_tables(s.lines, s.start)
        rows = [r for t in tables for r in t.rows if not all(_blank(c) for c in r)]
        need = {"lean": 2, "standard": 4, "deep": 5}[self.profile.depth]
        if len(rows) < need:
            self.add("warning", "decisions", f"{len(rows)} decision(s) logged; a '{self.profile.depth}' doc usually records at least {need}", s.start)
        for link in sorted(set(re.findall(r"\]\(\s*(adr/[^)\s#]+\.md)", s.text))):
            path = os.path.join(self.dir, link)
            if not os.path.exists(path):
                continue  # reported by check_links
            with open(path, encoding="utf-8") as fh:
                adr = fh.read()
            if "GUIDE:" in adr or "{{" in adr:
                self.add("error", "adr", f"{link}: template guidance or placeholders left in")
            for heading in ("Context", "Decision", "Consequences"):
                if not re.search(rf"^##\s+{heading}\b", adr, re.M):
                    self.add("error", "adr", f"{link}: missing '## {heading}'")

    def check_risks(self):
        s = self.section(r"risk")
        if not s:
            return
        rows = [r for t in parse_tables(s.lines, s.start) for r in t.rows if not all(_blank(c) for c in r)]
        if len(rows) < 3:
            self.add("warning", "risks", f"{len(rows)} risk(s) listed; name at least the top three with a mitigation or next step", s.start)

    def check_estimate(self):
        path = os.path.join(self.dir, "estimate.json")
        s = self.section(r"sizing")
        if not os.path.exists(path) or not s:
            if s and self.profile.depth != "lean" and not re.search(r"\d[\d,.]*\s*/s", s.text):
                self.add("warning", "estimate", "Sizing shows no request-rate figures; run scripts/estimate.py and paste its tables", s.start)
            return
        try:
            with open(path, encoding="utf-8") as fh:
                est = json.load(fh)
        except (OSError, ValueError):
            self.add("warning", "estimate", "estimate.json next to the document is not readable JSON")
            return
        figures = [f for f in est.get("doc_figures", []) if f]
        if figures:
            hits = sum(1 for f in figures if f in s.text)
            if hits < max(1, (len(figures) + 1) // 2):
                self.add("warning", "estimate", f"only {hits} of {len(figures)} headline figures from estimate.json appear in Sizing; the numbers in the document may be stale", s.start)
        tier = (est.get("tier") or {}).get("now")
        if tier and tier != self.profile.load:
            self.add("warning", "estimate", f"header says Load {self.profile.load} but estimate.json computes tier {tier}; reconcile them or explain the difference in the sizing profile", 1)

    def check_overbuilding(self):
        _, stack = self.stack_table()
        built = getattr(self, "_built_table", None)
        chosen = []
        if stack:
            idx = next((i for i, h in enumerate(stack.header) if re.fullmatch(r"choice", h, re.I)), 1)
            chosen += [(r[idx], stack.line) for r in stack.rows if len(r) > idx]
        if built:
            chosen += [(r[0], built.line) for r in built.rows if r]
        for pattern, label, earned_if, cheaper in HEAVY:
            hit = next(((cell, line) for cell, line in chosen if re.search(pattern, cell, re.I)), None)
            if not hit or earned_if(self.profile):
                continue
            justified = False
            if built:
                for r in built.rows:
                    if r and re.search(pattern, r[0], re.I) and len(r) > 1 and _words(r[1]) >= 6:
                        justified = True
            if not justified and re.search(pattern, self.deviation_text(), re.I):
                self.add("accepted", "overbuilding", f"{label} is heavier than the profile calls for; recorded as an accepted deviation by the owner", hit[1])
            elif not justified:
                self.add("warning", "overbuilding",
                         f"possible overbuilding: {label} is in the design at Load {self.profile.load} / Team {self.profile.team} / Criticality {self.profile.crit}. "
                         f"Usually {cheaper}. If it is earned, say what earns it in 'Built now'; otherwise move it to 'Deliberately not built' with a trigger.", hit[1])

    def check_underbuilding(self):
        text = "\n".join(self.prose).lower()
        for code, applies, patterns, what in FLOOR:
            if applies(self.profile) and not all(re.search(p, text) for p in patterns):
                self.add("warning", "underbuilding",
                         f"possible underbuilding: the document never addresses {what} (expected at Load {self.profile.load} / Criticality {self.profile.crit}). Cover it or record the gap as an accepted risk. [{code}]")
        if len(re.findall(PAYMENT_WORDS, text)) >= 3:
            if not re.search(r"idempot", text) or not re.search(r"reconcil|ledger|double-entry", text):
                self.add("warning", "underbuilding",
                         "possible underbuilding: the design handles money but does not cover both idempotency keys and a ledger or reconciliation process. [payments-integrity]")

    def check_plain_language(self):
        s = self.section(r"summary")
        if s:
            m = re.search(r"in plain words\W*(.*)", s.text, re.I)
            if not m or _words(m.group(1)) < 30:
                self.add("error", "plain-words", "Summary needs an 'In plain words' paragraph of at least a few sentences that a non-engineer can follow", s.start)
        nxt = self.section(r"next steps")
        if nxt:
            items = [l for l in nxt.lines if re.match(r"^\s*(?:[-*]|\d+\.)\s+(?:\[[ xX]\]\s*)?\S", l)]
            if len(items) < 3:
                self.add("error", "next-steps", f"Next steps lists {len(items)} action(s); give at least three concrete first actions", nxt.start)
        g = self.section(r"glossary")
        if g:
            rows = [r for t in parse_tables(g.lines, g.start) for r in t.rows]
            if len(rows) < 5:
                self.add("error", "glossary", "the glossary is empty: run scripts/glossary.py <DESIGN.md> --write after the content is final", g.start)

    def deviation_text(self) -> str:
        s = self.section(r"risk")
        if not s:
            return ""
        for t in parse_tables(s.lines, s.start):
            if any(re.search(r"deviation", h, re.I) for h in t.header):
                return "\n".join(" | ".join(r) for r in t.rows).lower()
        return ""

    def check_runbook(self):
        path = os.path.join(self.dir, "RUNBOOK.md")
        if not os.path.exists(path):
            self.add("error", "runbook", "RUNBOOK.md is missing next to the design: fill it from assets/runbook-template.md (scripts/scaffold.py creates it)")
            return
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
        for idx, line in enumerate(lines):
            if "GUIDE:" in line or "{{" in line or re.search(r"<!--\s*(BEGIN:|END\s*-->)", line):
                self.add("error", "runbook", "RUNBOOK.md still contains template guidance or placeholders", idx + 1)
                break
        titles = [m.group(1) for l in lines if (m := re.match(r"^##\s+(?:\d+\.\s*)?(.+?)\s*$", l))]
        for label, pattern in RUNBOOK_SECTIONS:
            if not any(re.search(pattern, t, re.I) for t in titles):
                self.add("error", "runbook", f"RUNBOOK.md is missing the section '{label}'")
        tables = parse_tables(lines)
        watch = next((t for t in tables if any(re.search(r"threshold", h, re.I) for h in t.header)), None)
        watch_rows = [r for r in (watch.rows if watch else []) if not all(_blank(c) for c in r)]
        s = self.section(r"sizing")
        deferred = 0
        if s:
            d = next((t for t in parse_tables(s.lines, s.start) if any(re.search(r"add it when|trigger", h, re.I) for h in t.header)), None)
            deferred = len([r for r in (d.rows if d else []) if not all(_blank(c) for c in r)])
        if deferred and len(watch_rows) < deferred:
            self.add("warning", "runbook", f"the growth watchlist in RUNBOOK.md has {len(watch_rows)} row(s) but the design defers {deferred} item(s); every deferred item needs a row saying where to see its trigger")
        health = next((t for t in tables if any(re.search(r"healthy range", h, re.I) for h in t.header)), None)
        if not health or len([r for r in health.rows if not all(_blank(c) for c in r)]) < 3:
            self.add("warning", "runbook", "RUNBOOK.md 'Is it healthy?' should list at least three signals with a healthy range and an alert condition")

    def check_map(self):
        atlas_dir = os.path.join(self.dir, "atlas")
        report = os.path.join(atlas_dir, "atlas-report.json")
        if os.path.exists(report):
            try:
                with open(report, encoding="utf-8") as fh:
                    data = json.load(fh)
            except (OSError, ValueError):
                data = {}
            for err in data.get("errors", [])[:5]:
                self.add("error", "map", f"the system map did not build cleanly: {err}")
            for note in [w for w in data.get("warnings", []) if "component table" in w][:6]:
                self.add("warning", "map", f"map and document disagree: {note}")
            if data.get("gates", {}).get("browser") == "fail":
                self.add("error", "map", "the interactive page failed its browser check; rebuild it with scripts/atlas.py build")
        elif not os.path.isdir(os.path.join(self.dir, "diagrams")) and "```mermaid" not in self.raw:
            self.add("warning", "map", "no system map found: build one with scripts/atlas.py (references/diagrams.md), or add diagrams another way")

    def check_length(self):
        body = re.sub(r"<!-- glossary:start -->.*?<!-- glossary:end -->", " ", "\n".join(self.prose), flags=re.S)
        words = _words(body)  # the generated glossary does not count towards length
        depth = self.profile.depth
        if depth == "lean" and words > 3500:
            self.add("warning", "length", f"{words} words is long for a lean doc; cut it, or raise the depth if the system really needs it")
        floor = {"lean": 500, "standard": 1500, "deep": 2500}[depth]
        if words < floor:
            self.add("warning", "length", f"{words} words is thin for a '{depth}' doc (expected {floor}+); check that each section says something specific to this system")

    def run(self, validate_mermaid: bool = False, runbook: bool = True):
        self.check_placeholders()
        self.check_sections()
        self.check_requirements()
        self.check_sizing()
        self.check_stack()
        self.check_links()
        self.check_diagrams()
        if validate_mermaid:
            self.validate_mermaid()
        self.check_decisions()
        self.check_risks()
        self.check_estimate()
        self.check_overbuilding()
        self.check_underbuilding()
        self.check_plain_language()
        if runbook:
            self.check_runbook()
        self.check_map()
        self.check_length()
        return self.findings


def _utf8_console() -> None:
    """Print UTF-8 everywhere: piped output on Windows otherwise uses a legacy code page and fails on some characters."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def main(argv=None) -> int:
    _utf8_console()
    ap = argparse.ArgumentParser(description="Lint a system design document, including over- and under-building checks.")
    ap.add_argument("doc")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true", help="treat warnings as failures")
    ap.add_argument("--validate-mermaid", action="store_true", help="render Mermaid blocks with mmdc when available")
    ap.add_argument("--no-runbook", action="store_true", help="do not check the sibling RUNBOOK.md")
    args = ap.parse_args(sys.argv[1:] if argv is None else argv)
    if not os.path.isfile(args.doc):
        print(f"check_design_doc.py: no such file: {args.doc}", file=sys.stderr)
        return 2
    doc = Doc(args.doc)
    findings = doc.run(args.validate_mermaid, runbook=not args.no_runbook)
    errors = [f for f in findings if f.level == "error"]
    warnings = [f for f in findings if f.level == "warning"]
    if args.json:
        print(json.dumps({
            "doc": args.doc,
            "profile": doc.profile.__dict__,
            "errors": len(errors),
            "warnings": len(warnings),
            "findings": [f.__dict__ for f in findings],
        }, indent=2))
    else:
        p = doc.profile
        print(f"{args.doc}: Load {p.load} · Criticality {p.crit} · Team {p.team} · depth {p.depth}")
        for f in sorted(findings, key=lambda f: (f.level != "error", f.line)):
            where = f"line {f.line}: " if f.line else ""
            print(f"  {f.level.upper():7} [{f.code}] {where}{f.message}")
        accepted = [f for f in findings if f.level == "accepted"]
        tail = f", {len(accepted)} accepted deviation(s)" if accepted else ""
        print(f"{len(errors)} error(s), {len(warnings)} warning(s){tail}" + ("" if errors or warnings else " - document passes"))
    return 1 if errors or (args.strict and warnings) else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except UnicodeDecodeError as exc:  # say it plainly; a traceback helps nobody here
        sys.exit(f"{os.path.basename(__file__)}: a file it had to read is not UTF-8 text ({exc.reason}, byte {exc.start}). Save it as UTF-8 and run this again.")
    except OSError as exc:
        sys.exit(f"{os.path.basename(__file__)}: could not read or write {exc.filename or 'a file'}: {exc.strerror or exc}.")
