"""The system model behind the map: load it, fill defaults, validate it, and draft one from a design."""
from __future__ import annotations

import json
import os
import re

from .iso import KINDS

METRICS = {"dau": "daily users", "peak_rps": "requests a second at the busiest moment", "peak_write_tps": "changes a second at the busiest moment",
           "data_gb": "GB of stored data after a year", "realtime_conns": "live connections"}
TIER_LIMITS = [("S", {"peak_rps": 50, "peak_write_tps": 10, "data_gb": 50, "realtime_conns": 5000, "dau": 20000}),
               ("M", {"peak_rps": 1000, "peak_write_tps": 200, "data_gb": 1000, "realtime_conns": 100000, "dau": 1000000}),
               ("L", {"peak_rps": 20000, "peak_write_tps": 5000, "data_gb": 50000, "realtime_conns": 2000000, "dau": 20000000})]
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
STATE_KINDS = {"start", "active", "waiting", "success", "failure", "neutral"}


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "item"


LIST_KEYS = ("zones", "components", "connections", "flows", "entities", "lifecycles", "deferred", "floor", "decisions", "docs", "facts")
OBJECT_LISTS = ("zones", "components", "connections", "flows", "entities", "lifecycles")
TEXT_KEYS = ("id", "label", "title", "kind", "from", "to", "zone")


def shape(model) -> list:
    """Wrong types, named in plain words, before anything else relies on them."""
    if not isinstance(model, dict):
        return ["the model must be one object in braces, with zones, components and connections inside it"]
    problems = []
    for key in LIST_KEYS:
        if key in model and not isinstance(model[key], list):
            problems.append(f"'{key}' must be a list in square brackets")
    for key in OBJECT_LISTS:
        for index, item in enumerate(model.get(key) if isinstance(model.get(key), list) else []):
            if not isinstance(item, dict):
                problems.append(f"{key}[{index}] must be an object in braces")

    def walk(node, where):
        if isinstance(node, dict):
            for key, value in node.items():
                if key in TEXT_KEYS and not isinstance(value, str):
                    problems.append(f"{where}.{key} must be text in quotes")
                elif key == "lane" and (isinstance(value, bool) or not isinstance(value, (int, float))):
                    problems.append(f"{where}.lane must be a number")
                walk(value, f"{where}.{key}")
        elif isinstance(node, list):
            for index, value in enumerate(node[:500]):
                walk(value, f"{where}[{index}]")
    walk(model, "model")
    return problems[:20]


def load(path: str) -> dict:
    with open(path, encoding="utf-8-sig") as fh:
        model = json.load(fh)
    problems = shape(model)
    if problems:
        raise ValueError("; ".join(problems))
    return normalise(model)


def normalise(model: dict) -> dict:
    """Fill ids and defaults so the rest of the engine can rely on them."""
    for index, zone in enumerate(model.setdefault("zones", [])):
        zone.setdefault("id", slug(zone.get("label", f"zone-{index}")))
        zone.setdefault("label", zone["id"])
        zone.setdefault("lane", index)
    for comp in model.setdefault("components", []):
        comp.setdefault("id", slug(comp.get("label", "part")))
        comp.setdefault("label", comp["id"])
        comp.setdefault("kind", "generic")
    seen = set()
    for conn in model.setdefault("connections", []):
        base = conn.get("id") or f"c-{conn.get('from')}-{conn.get('to')}"
        cid, n = base, 2
        while cid in seen:
            cid, n = f"{base}-{n}", n + 1
        conn["id"] = cid
        seen.add(cid)
    for flow in model.setdefault("flows", []):
        flow.setdefault("id", slug(flow.get("title", "flow")))
        flow.setdefault("title", flow["id"])
    for ent in model.setdefault("entities", []):
        ent.setdefault("label", ent.get("id", "table"))
        ent["fields"] = [f if isinstance(f, dict) else dict(zip(("name", "type", "key"), f)) for f in ent.get("fields", [])]
        ent["links"] = [l if isinstance(l, dict) else dict(zip(("to", "text"), l)) for l in ent.get("links", [])]
    for life in model.setdefault("lifecycles", []):
        life.setdefault("id", slug(life.get("title", "lifecycle")))
        for state in life.get("states", []):
            state.setdefault("label", state.get("id", "state"))
            state.setdefault("kind", "active")
    for key in ("deferred", "floor", "decisions", "docs", "facts"):
        model.setdefault(key, [])
    return model


def validate(model: dict, base_dir: str = ".") -> tuple:
    """Return (errors, warnings). Errors stop a build; warnings are advice on clarity."""
    errors, warnings = [], []
    if not model.get("name"):
        errors.append("the model needs a 'name'")
    zones = {z["id"]: z for z in model.get("zones", [])}
    comps = {}
    if not zones:
        errors.append("add at least one zone (an area of the map such as 'People' or 'Hosting platform')")
    for zid in zones:
        if not ID_RE.match(zid):
            errors.append(f"zone id '{zid}' may only contain letters, digits, '-' and '_'")
    for comp in model.get("components", []):
        cid = comp["id"]
        if not ID_RE.match(cid):
            errors.append(f"component id '{cid}' may only contain letters, digits, '-' and '_'")
        if cid in comps:
            errors.append(f"two components share the id '{cid}'")
        comps[cid] = comp
        if comp.get("zone") not in zones:
            errors.append(f"component '{cid}' is in zone '{comp.get('zone')}', which is not defined")
        if comp.get("kind") not in KINDS:
            warnings.append(f"component '{cid}' has unknown kind '{comp.get('kind')}'; it is drawn as a plain block (see `atlas.py kinds`)")
        if not comp.get("plain"):
            warnings.append(f"component '{cid}' has no 'plain' sentence: say what it does in everyday words")
        if len(comp.get("label", "")) > 34:
            warnings.append(f"component '{cid}': the label is long; keep it under about 34 characters and move detail to 'sub' or 'plain'")
    if not comps:
        errors.append("add at least one component")
    for zid in zones:
        if not any(c.get("zone") == zid for c in comps.values()):
            errors.append(f"zone '{zid}' has no components")
    if len(comps) > 18:
        warnings.append(f"{len(comps)} components on one map is hard to read; aim for 8 to 14 and group the rest")
    linked, pairs = set(), set()
    for conn in model.get("connections", []):
        a, b = conn.get("from"), conn.get("to")
        for end in (a, b):
            if end not in comps:
                errors.append(f"connection '{conn['id']}' refers to '{end}', which is not a component")
        if a == b:
            errors.append(f"connection '{conn['id']}' starts and ends at '{a}'")
        if not conn.get("label"):
            warnings.append(f"connection {a} -> {b} has no label: say what flows (an action or the data)")
        linked.update((a, b))
        pairs.add((a, b))
    for cid in comps:
        if cid not in linked and len(comps) > 1:
            warnings.append(f"component '{cid}' is not connected to anything")
    for flow in model.get("flows", []):
        if not flow.get("steps"):
            errors.append(f"flow '{flow['id']}' has no steps")
        for n, step in enumerate(flow.get("steps", []), 1):
            if not step.get("text"):
                errors.append(f"flow '{flow['id']}' step {n} needs 'text' in plain words")
            if step.get("at"):
                if step["at"] not in comps:
                    errors.append(f"flow '{flow['id']}' step {n}: '{step['at']}' is not a component")
                continue
            a, b = step.get("from"), step.get("to")
            if a not in comps or b not in comps:
                errors.append(f"flow '{flow['id']}' step {n}: needs 'from' and 'to' naming components (or 'at' for work inside one)")
            elif (a, b) not in pairs and (b, a) not in pairs:
                errors.append(f"flow '{flow['id']}' step {n}: there is no connection between '{a}' and '{b}' on the map; add one, or route the step through the parts that are connected")
    if comps and not model.get("flows"):
        warnings.append("no flows: add the one or two journeys that matter most, so readers can step through them")
    ents = {e.get("id") for e in model.get("entities", [])}
    for ent in model.get("entities", []):
        for link in ent.get("links", []):
            if link.get("to") not in ents:
                errors.append(f"entity '{ent.get('id')}' links to '{link.get('to')}', which is not an entity")
    for life in model.get("lifecycles", []):
        states = {s.get("id") for s in life.get("states", [])}
        for state in life.get("states", []):
            if state.get("kind") not in STATE_KINDS:
                warnings.append(f"lifecycle '{life['id']}': state '{state.get('id')}' has unknown kind '{state.get('kind')}'")
        for tr in life.get("transitions", []):
            if tr.get("from") not in states or tr.get("to") not in states:
                errors.append(f"lifecycle '{life['id']}': transition {tr.get('from')} -> {tr.get('to')} names an unknown state")
    for item in model.get("deferred", []):
        if not item.get("label") or not item.get("trigger"):
            errors.append("every 'deferred' item needs a 'label' and a 'trigger' (the measurable sign that it is time to add it)")
        when = item.get("when")
        if when and (when.get("metric") not in METRICS or not isinstance(when.get("gte"), (int, float))):
            errors.append(f"deferred item '{item.get('label')}': 'when' needs a metric from {sorted(METRICS)} and a number in 'gte'")
        if item.get("attach_to") and item["attach_to"] not in comps:
            errors.append(f"deferred item '{item.get('label')}': attach_to '{item['attach_to']}' is not a component")
    for doc in model.get("docs", []):
        if not os.path.exists(os.path.join(base_dir, doc.get("file", ""))):
            warnings.append(f"document '{doc.get('file')}' was not found next to the model")
    if not model.get("summary"):
        warnings.append("no 'summary': add two or three plain sentences on what the system is")
    return errors, warnings


# ------------------------------------------------------------------ drafting a model from a design document
def _tables(lines: list):
    tables, i = [], 0
    while i < len(lines):
        if lines[i].strip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            header = [c.strip() for c in lines[i].strip().strip("|").split("|")]
            rows, j = [], i + 2
            while j < len(lines) and lines[j].strip().startswith("|"):
                rows.append([c.strip() for c in lines[j].strip().strip("|").split("|")])
                j += 1
            tables.append((header, rows))
            i = j
        else:
            i += 1
    return tables


def _plain(cell: str) -> str:
    cell = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", cell)
    return re.sub(r"[*`_]", "", cell).strip()


KIND_HINTS = [(r"patient|customer|visitor|staff|admin|user|people|member|shopper|driver", "user"), (r"postgres|mysql|database|sql", "database"),
              (r"redis|cache", "cache"), (r"queue|broker|kafka|stream", "queue"), (r"bucket|storage|files", "storage"),
              (r"function|helper|lambda", "function"),
              (r"payment|checkout|billing", "payment"), (r"email|mail", "email"), (r"sms|text message", "sms"),
              (r"monitor|error track|uptime|observab|logging", "monitoring"), (r"cdn", "cdn"), (r"login|sign-in|auth|identity", "auth"),
              (r"search", "search"), (r"\bai\b|model|llm", "ai"), (r"job|worker|cron|scheduler|timer", "scheduler"),
              (r"mobile|ios|android", "mobile"), (r"site|console|page|front.?end|web app|dashboard|portal", "browser"),
              (r"gateway|firewall", "gateway"), (r"balancer", "loadbalancer"), (r"api|service|application|backend|server|app", "service")]
ZONE_OF_KIND = {"user": "people", "people": "people", "database": "data", "cache": "data", "queue": "data", "storage": "data",
                "payment": "outside", "email": "outside", "sms": "outside", "monitoring": "outside", "cdn": "outside"}
ZONE_LABELS = {"people": ("People", 0, "magenta"), "system": ("Our system", 1, "teal"), "data": ("Data", 2, "blue"), "outside": ("Services we rent", 3, "orange")}


def draft_from_design(design_dir: str) -> dict:
    """Read DESIGN.md (and estimate.json) and return a first model for the author to refine."""
    path = os.path.join(design_dir, "DESIGN.md")
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    lines = text.splitlines()
    title = re.search(r"^#\s+(.+?)(?::\s*System Design)?\s*$", text, re.M)
    model = {"atlas_version": 1, "name": title.group(1).strip() if title else os.path.basename(os.path.abspath(design_dir))}
    plain = re.search(r"\*\*In plain words:\*\*\s*(.+)", text)
    if plain:
        sentences = re.split(r"(?<=[.!?])\s+", plain.group(1).strip())
        model["tagline"] = sentences[0]
        model["summary"] = " ".join(sentences[1:3]) or sentences[0]
    load_m, crit, team = re.search(r"\bLoad\s+(XL|S|M|L)\b", text), re.search(r"\bCriticality\s+(C[0-2])\b", text), re.search(r"\bTeam\s+(T[0-2])\b", text)
    budget = re.search(r"\|\s*Budget\s*\|\s*(B[0-3])\b", text)
    model["profile"] = {"load": load_m.group(1) if load_m else None, "criticality": crit.group(1) if crit else None,
                        "team": team.group(1) if team else None, "budget": budget.group(1) if budget else None}
    comps, deferred, decisions, floor = [], [], [], []
    for header, rows in _tables(lines):
        head = [h.lower() for h in header]
        if head and head[0] == "component" and any("responsib" in h for h in head):
            for row in rows:
                label = _plain(row[0])
                kind = next((k for pattern, k in KIND_HINTS if re.search(pattern, label, re.I)), "generic")
                comps.append({"id": slug(label)[:28], "zone": ZONE_OF_KIND.get(kind, "system"), "kind": kind, "label": re.sub(r"\s*\(.*?\)", "", label),
                              "plain": _plain(row[1]) if len(row) > 1 else "", "owns": _plain(row[2]) if len(row) > 2 else "",
                              "_depends": _plain(row[3]) if len(row) > 3 else ""})
        elif head and head[0].startswith("not building"):
            deferred += [{"label": _plain(r[0]), "instead": _plain(r[1]) if len(r) > 1 else "", "trigger": _plain(r[2]) if len(r) > 2 else ""} for r in rows if r and r[0]]
        elif head and head[0] == "adr":
            for row in rows:
                link = re.search(r"\[([^\]]+)\]\(([^)]+)\)", row[0])
                decisions.append({"id": link.group(1) if link else _plain(row[0]), "title": _plain(row[1]) if len(row) > 1 else "",
                                  "file": ("../" + link.group(2)) if link else "", "status": _plain(row[2]) if len(row) > 2 else ""})
    for line in lines:
        item = re.match(r"^\s*[-*]\s*\[([ xX])\]\s*(.+)$", line)
        if item and ":" in item.group(2) and len(floor) < 30:
            what, how = item.group(2).split(":", 1)
            floor.append({"label": _plain(what), "how": _plain(how), "done": item.group(1) != " "})
    connections = []
    for comp in comps:
        depends = comp.pop("_depends", "").lower()
        for other in comps:
            if other is comp:
                continue
            name = other["label"].lower()
            words = name.split()
            last = words[-1] if words and len(words[-1]) >= 6 and words[-1] not in ("service", "provider", "server", "system") else None
            if name in depends or (len(words[0]) >= 5 and re.search(r"\b" + re.escape(words[0]) + r"\b", depends)) or (last and re.search(r"\b" + re.escape(last) + r"\b", depends)):
                connections.append({"from": comp["id"], "to": other["id"], "label": ""})
    used = [z for z in ("people", "system", "data", "outside") if any(c["zone"] == z for c in comps)]
    model["zones"] = [{"id": z, "label": ZONE_LABELS[z][0], "lane": ZONE_LABELS[z][1], "accent": ZONE_LABELS[z][2], "note": ""} for z in used]
    model.update({"components": comps, "connections": connections, "flows": [], "entities": [], "lifecycles": [],
                  "deferred": deferred, "floor": floor, "decisions": decisions, "facts": []})
    model["docs"] = [{"title": t, "file": "../" + f} for t, f in (("Design", "DESIGN.md"), ("Operating guide", "RUNBOOK.md")) if os.path.exists(os.path.join(design_dir, f))]
    est_path = os.path.join(design_dir, "estimate.json")
    if os.path.exists(est_path):
        model["estimate"] = "../estimate.json"
    model["_todo"] = ["Check every component's kind and zone (run `atlas.py kinds` for the list).", "Label each connection with what flows.",
                      "Add 'flows' for the one or two journeys that matter, in plain words, with 'fails' notes.",
                      "Add 'entities' and 'lifecycles' from the data design.", "Give deferred items a 'when' (metric and number) where the trigger is a size.",
                      "Add 'facts': three or four numbers a newcomer should know.", "Delete this _todo list."]
    return normalise(model)


def sizing(model: dict, base_dir: str) -> dict | None:
    """Inputs for the growth simulator: from the model, or from the estimator's output file."""
    if isinstance(model.get("sizing"), dict):
        return model["sizing"]
    ref = model.get("estimate")
    if not isinstance(ref, str):
        return None
    try:
        with open(os.path.join(base_dir, ref), encoding="utf-8") as fh:
            est = json.load(fh)
    except (OSError, ValueError):
        return None
    inputs = est.get("inputs") if isinstance(est.get("inputs"), dict) else {}
    keys = ("dau", "reads_per_user_per_day", "writes_per_user_per_day", "peak_factor", "record_kb", "index_overhead")
    out = {k: inputs[k] for k in keys if isinstance(inputs.get(k), (int, float))}
    realtime = inputs.get("realtime") or {}
    if isinstance(realtime.get("peak_concurrent_fraction"), (int, float)):
        out["concurrent_fraction"] = realtime["peak_concurrent_fraction"]
    return out if out.get("dau") else None
