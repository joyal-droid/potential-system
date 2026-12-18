#!/usr/bin/env python3
"""Audit how the reference guides cover the topics of ByteByteGo's "System Design 101".

    tools/coverage_audit.py /path/to/system-design-101 [--json] [--list-unmapped]

For every guide in that repository (title, category and tags only; the text is not copied),
find the reference file here that teaches the same topic, and confirm that the reference
really mentions the topic's key term. Guides about interview preparation, command-line
cheat sheets and general computing background are counted as outside the skills' scope.
The source repository is licensed CC BY-NC-ND 4.0; this tool reads it and writes only counts
and titles.
"""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, "skills", "system-design", "references")
CQ = os.path.join(ROOT, "skills", "code-quality", "references")

# (reference file, topic pattern in the guide's title or tags, term that must appear in the reference)
RULES = [
    ("ai-systems.md", r"\b(ai|llm|gpt|chatgpt|rag|machine learning|ml|agent|agents|agentic|transformer|vector|embedding|prompt|mcp|generative|genai|deep learning|neural)\b", r"model|retriev|agent"),
    ("security-and-compliance.md", r"secur|\bauth|oauth|jwt|\bsso\b|encrypt|https|\btls\b|\bssl\b|password|token|session|cookie|firewall|ddos|xss|csrf|injection|vulnerab|zero trust|\biam\b|rbac|certificat|passkey|2fa|saml|hash|credential|cybersec|devsecops|vpn|ransom|phishing|permission|access control|\bkeys?\b|privacy", r"authenticat|authoriz|encrypt"),
    ("caching-and-performance.md", r"cach|\bcdn\b|redis|memcached|latency|performance|speed up|faster|optimi[sz]|load time|bloom", r"cache|latency"),
    ("messaging-and-async.md", r"kafka|queue|messag|pub.?sub|event|stream|rabbitmq|\bcdc\b|change data|saga|outbox|delivery semant|exactly.once|at.least.once|dead.letter|batch|pipeline|etl|scheduler|\bcron\b|workflow|notification|webhook", r"queue|idempot|outbox"),
    ("data-design.md", r"database|\bdb\b|sql|nosql|index|shard|partition|replica|acid|transaction|isolation|postgres|mysql|storage|b-?tree|lsm|data model|schema|normali[sz]|object stor|\bs3\b|blob|file system|erasure|consisten|\borm\b|data structure|key.value|document|graph db|time.series|warehouse|data lake|olap|oltp|lock|mvcc|deadlock|big data|hadoop|spark|vacuum|query|join|cursor|upload", r"index|transaction|partition"),
    ("api-and-realtime.md", r"\bapi\b|apis|rest|graphql|grpc|websocket|http|polling|\bsse\b|gateway|\brpc\b|soap|paginat|versioning|\burl\b|\bdns\b|\btcp\b|\budp\b|\bosi\b|protocol|network|proxy|\bip\b|rate.limit|throttl|status code|cors|swagger|openapi|real.?time|\bquic\b|ssh|domain|browser|web page|frontend|front-end|react|javascript|html|css|mobile|ios|android|client", r"REST|pagination|WebSocket"),
    ("reliability-and-scaling.md", r"scal|availab|fault|resilien|load balanc|failover|disaster|backup|circuit|retry|retries|timeout|redundan|\bcap\b|consensus|raft|paxos|gossip|heartbeat|leader|distributed|consistent hash|capacity|\bsla\b|\bslo\b|reliab|high.traffic|bottleneck|single point|\bha\b|recover|degrad|unique id|snowflake", r"failover|backoff|recovery"),
    ("operations.md", r"devops|ci/?cd|deploy|docker|kubernetes|k8s|container|monitor|observab|logging|\blogs?\b|tracing|metric|terraform|gitops|release|rollout|canary|blue.green|\bsre\b|incident|on.call|\bcost|finops|cloud|aws|azure|gcp|infrastructure|\biac\b|virtuali[sz]|\bvm\b|serverless|lambda|nginx|linux|production|environment|config", r"pipeline|alert|rollback"),
    ("architecture-styles.md", r"microservice|monolith|architectur|event.driven|\bmvc\b|\bmvp\b|mvvm|\bddd\b|domain.driven|hexagonal|clean arch|cqrs|event sourcing|design pattern|\bsoa\b|layered|micro.?frontend|pattern|modular|coupling|cohesion|service mesh|sidecar|system design|component", r"monolith|module|service"),
    ("archetypes.md", r"how (does|do|did|is|are|to|netflix|uber|discord|slack|twitter|x|youtube|google|amazon|meta|linkedin|airbnb|stripe|paypal|instagram|whatsapp|tiktok|reddit|shopify|pinterest|figma|notion|zoom|spotify)\b|design (a|an|the)\b|payment|wallet|ledger|\bupi\b|swift|visa|credit card|reconcil|fintech|stock exchange|trading|bank|money|e-?commerce|checkout|chat|feed|search engine|maps|ride|booking|ticket|live stream|video|url shortener|leaderboard|crawler|news feed|typeahead|autocomplete|case stud|proximity|geo|location|nearby|elasticsearch|netflix|uber|discord|slack|twitter|youtube|amazon|linkedin|airbnb|stripe|paypal|instagram|whatsapp|tiktok|reddit|shopify|figma|google|meta|apple|microsoft|disney|quora|pinterest|tinder|zoom|spotify|levels\.fyi|stack overflow|gmail|email|git ?hub|chatgpt|openai|deepseek", r"ledger|feed|marketplace"),
    ("requirements-and-estimation.md", r"latency numbers|back.of.the.envelope|estimat|\bqps\b|capacity planning|numbers every|powers of|requirement|non.functional|trade.?off|cheat ?sheet for system|system design (interview|cheat|blueprint|101)", r"estimat|quality attribute|assumption"),
    ("stack-selection.md", r"tech stack|\bstack\b|framework|programming language|language|\bvs\.?\b|versus|compar|choos|which|tools?\b|roadmap|ecosystem|open.?source", r"criteria|default"),
    ("code-quality:code-review.md", r"code review|clean code|coding principle|code quality|readab|\bsolid\b|\bdry\b|kiss|yagni|\boop\b|object.oriented|functional programming|concurren|thread|async|memory|garbage|compil|interpret|paradigm|\bbug|debug", r"review|finding"),
    ("code-quality:quality-guardrails.md", r"test|\btdd\b|\bqa\b|lint|git workflow|branch|merge|rebase|pull request|commit|version control|\bgit\b|agile|scrum|kanban|sdlc|software development|engineering practice|productiv|estimation of work|project|team", r"pipeline|branch|test"),
    ("code-quality:codebase-health.md", r"refactor|technical debt|legacy|maintain|complexity|dependency|package|monorepo|library", r"hotspot|refactor|debt"),
]
OUT_OF_SCOPE = {"technical-interviews": "interview preparation", "devtools-productivity": "tool and command cheat sheets", "computer-fundamentals": "general computing background"}


def frontmatter(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        head = fh.read(3000)
    block = re.match(r"^---\n(.*?)\n---", head, re.S)
    meta = {"title": "", "categories": [], "tags": []}
    if not block:
        return meta
    key = None
    for line in block.group(1).splitlines():
        top = re.match(r"^([A-Za-z]+):\s*(.*)$", line)
        item = re.match(r"^\s*-\s*(.+)$", line)
        if top:
            key = top.group(1)
            if key == "title":
                meta["title"] = top.group(2).strip().strip("\"'")
        elif item and key in ("categories", "tags"):
            meta[key].append(item.group(1).strip().strip("\"'"))
    return meta


def _utf8_console() -> None:
    """Print UTF-8 everywhere: piped output on Windows otherwise uses a legacy code page and fails on some characters."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def main() -> int:
    _utf8_console()
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        return 2
    guides_dir = os.path.join(args[0], "data", "guides")
    if not os.path.isdir(guides_dir):
        print(f"coverage_audit.py: {guides_dir} not found", file=sys.stderr)
        return 2
    texts = {}
    for name, _, _ in RULES:
        folder, file = (CQ, name.split(":")[1]) if name.startswith("code-quality:") else (REF, name)
        with open(os.path.join(folder, file), encoding="utf-8") as fh:
            texts[name] = fh.read()
    per_ref, unmapped, out_scope, weak, total = {}, [], {}, [], 0
    for file in sorted(os.listdir(guides_dir)):
        if not file.endswith(".md"):
            continue
        total += 1
        meta = frontmatter(os.path.join(guides_dir, file))
        hay = (meta["title"] + " | " + " ".join(meta["tags"])).lower()
        hits = [name for name, pattern, _ in RULES if re.search(pattern, hay)]
        if hits:
            for name in hits[:2]:
                per_ref[name] = per_ref.get(name, 0) + 1
            continue
        scope = next((OUT_OF_SCOPE[c] for c in meta["categories"] if c in OUT_OF_SCOPE), None)
        if scope:
            out_scope[scope] = out_scope.get(scope, 0) + 1
        else:
            unmapped.append(meta["title"])
    for name, _, term in RULES:
        if not re.search(term, texts[name], re.I):
            weak.append(name)
    covered = total - len(unmapped) - sum(out_scope.values())
    result = {"guides": total, "covered_by_a_reference": covered, "outside_scope": out_scope, "unmapped": len(unmapped),
              "per_reference": dict(sorted(per_ref.items(), key=lambda kv: -kv[1])), "references_missing_their_key_terms": weak,
              "unmapped_titles": unmapped}
    if "--json" in sys.argv:
        print(json.dumps(result, indent=2))
    else:
        print(f"{total} guides: {covered} covered by a reference, {sum(out_scope.values())} outside scope {out_scope}, {len(unmapped)} unmapped")
        for name, count in result["per_reference"].items():
            print(f"  {count:4}  {name}")
        if weak:
            print("  references missing their key terms:", ", ".join(weak))
        if "--list-unmapped" in sys.argv:
            for title in unmapped:
                print("  ?", title)
    return 0


if __name__ == "__main__":
    sys.exit(main())
