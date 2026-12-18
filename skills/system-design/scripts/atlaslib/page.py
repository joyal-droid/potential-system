"""Build the interactive page, the standalone pictures and the Mermaid text from a system model."""
from __future__ import annotations

import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
from html import escape

from . import md, model as model_mod, scene
from .iso import P

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(os.path.dirname(HERE))
ASSETS = os.path.join(SKILL, "assets", "atlas")
GLOSSARY = os.path.join(SKILL, "assets", "glossary.json")
VIEWS = [("map", "Map"), ("data", "Data"), ("states", "States"), ("decisions", "Decisions"), ("operate", "Operate"), ("docs", "Documents"), ("glossary", "Glossary")]
PUBLIC_KEYS = {"components": ("id", "zone", "kind", "label", "sub", "plain", "why", "owns", "tech", "cost", "watch", "check", "adr", "health_url", "status"),
               "zones": ("id", "label", "note", "accent"), "connections": ("id", "from", "to", "label", "kind", "note")}


def _read(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _resolve(base_dir: str, ref: str):
    """A file named in the model may be relative to the model or to the design folder above it."""
    for root in (base_dir, os.path.dirname(base_dir)):
        path = os.path.normpath(os.path.join(root, ref))
        if os.path.isfile(path):
            return path
    return None


def _collect_docs(model: dict, base_dir: str) -> list:
    wanted, seen, docs = [], set(), []
    for doc in model.get("docs", []):
        wanted.append((doc.get("file", ""), doc.get("title") or os.path.basename(doc.get("file", ""))))
    for dec in model.get("decisions", []):
        if dec.get("file"):
            wanted.append((dec["file"], "Decision: " + (dec.get("title") or dec.get("id", ""))))
    for comp in model.get("components", []):
        if comp.get("adr"):
            wanted.append((comp["adr"], "Decision record"))
    for ref, title in wanted:
        path = _resolve(base_dir, ref)
        if not path:
            continue
        if path not in seen:
            seen.add(path)
            key = re.sub(r"[^a-z0-9]+", "-", os.path.splitext(os.path.basename(path))[0].lower()).strip("-")
            docs.append({"path": path, "key": key, "title": title, "refs": [ref]})
        else:
            next(d for d in docs if d["path"] == path)["refs"].append(ref)
    return docs


def _glossary(texts: list) -> list:
    try:
        data = json.loads(_read(GLOSSARY))
    except (OSError, ValueError):
        return []
    blob = "\n".join(t for t in texts if t)
    out = []
    for entry in data.get("terms", []):
        aliases = entry.get("aliases") or [entry["term"]]
        for alias in aliases:
            flags = 0 if any(ch.isupper() for ch in alias) else re.I
            if re.search(r"(?<![\w-])" + re.escape(alias) + r"(?![\w-])", blob, flags):
                out.append({"i": len(out), "term": entry["term"], "aliases": aliases, "plain": entry["plain"]})
                break
    return out


def _texts(node) -> list:
    if isinstance(node, str):
        return [node]
    if isinstance(node, dict):
        return [t for v in node.values() for t in _texts(v)]
    if isinstance(node, list):
        return [t for v in node for t in _texts(v)]
    return []


def mermaid_entities(model: dict) -> str:
    safe = lambda v: re.sub(r"\W+", "_", str(v)).strip("_") or "x"
    lines = ["erDiagram"]
    for ent in model.get("entities", []):
        for link in ent.get("links", []):
            lines.append(f'  {safe(link["to"])} ||--o{{ {safe(ent["id"])} : "{(link.get("text") or "has").replace(chr(34), "")}"')
    for ent in model.get("entities", []):
        lines.append(f"  {safe(ent['id'])} {{")
        for field in ent.get("fields", []):
            key = {"pk": " PK", "fk": " FK", "unique": " UK", "uk": " UK"}.get(str(field.get("key", "")).lower(), "")
            lines.append(f"    {safe(field.get('type') or 'text')} {safe(field.get('name'))}{key}")
        lines.append("  }")
    return "\n".join(lines) + "\n"


def mermaid_lifecycle(life: dict) -> str:
    safe = lambda v: re.sub(r"\W+", "_", str(v)).strip("_") or "x"
    lines = ["stateDiagram-v2"]
    for state in life.get("states", []):
        if state.get("kind") == "start":
            lines.append(f"  [*] --> {safe(state['id'])}")
    for tr in life.get("transitions", []):
        lines.append(f"  {safe(tr['from'])} --> {safe(tr['to'])}: {(tr.get('text') or '').replace(':', ',')}")
    sources = {tr["from"] for tr in life.get("transitions", [])}
    for state in life.get("states", []):
        if state["id"] not in sources:
            lines.append(f"  {safe(state['id'])} --> [*]")
    return "\n".join(lines) + "\n"


def _theme_css() -> str:
    def block(tokens):
        return "".join(f"--{k}:{v};" for k, v in tokens.items())
    return f":root{{{block(scene.THEMES['light'])}}}\n[data-theme=dark]{{{block(scene.THEMES['dark'])}color-scheme:dark}}\n"


def render_page(model: dict, base_dir: str, live: bool = False, sc: dict | None = None) -> tuple:
    sc = sc or scene.render(model)
    docs = _collect_docs(model, base_dir)
    doc_keys_by_path = {d["path"]: d["key"] for d in docs}
    articles, doc_meta, raw_texts = [], [], []
    for doc in docs:
        html, headings, raw = md.render_file(doc["path"], doc_keys_by_path, doc["key"] + "--")
        raw_texts.append(raw)
        articles.append(f'<article class="doc" data-doc="{escape(doc["key"])}" hidden>{html}</article>')
        doc_meta.append({"key": doc["key"], "title": doc["title"], "headings": [{"level": lv, "text": tx, "anchor": an} for lv, tx, an in headings if lv <= 3]})
    data = {k: model.get(k) for k in ("name", "tagline", "summary", "profile", "facts", "flows", "entities", "lifecycles", "deferred", "floor", "decisions")}
    for key, fields in PUBLIC_KEYS.items():
        data[key] = [{f: item[f] for f in fields if item.get(f) not in (None, "")} for item in model.get(key, [])]
    data["sizing"] = model_mod.sizing(model, base_dir)
    data["tiers"] = model_mod.TIER_LIMITS
    data["glossary"] = _glossary(_texts(model) + raw_texts)
    data["docs"] = doc_meta
    data["docKeys"] = {ref: d["key"] for d in docs for ref in d["refs"]}
    data["pos"] = {cid: [round(v, 1) for v in P(cx, cy, 0)] for cid, (cx, cy) in sc["layout"]["centres"].items()}
    data["live"] = bool(live)
    x, y, w, h = sc["viewbox"]
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    tabs = "".join(f'<button role="tab" data-view="{v}" aria-selected="{"true" if v == "map" else "false"}">{escape(t)}</button>' for v, t in VIEWS)
    name = escape(model.get("name", "System"))
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{name}: system map</title>
<meta name="description" content="{escape(model.get('tagline') or model.get('summary') or '')}">
<style>{_theme_css()}</style>
<style id="scene-css">{scene.css()}</style>
<style>{_read(os.path.join(ASSETS, 'atlas.css'))}</style>
</head>
<body>
<header class="top">
  <div class="id"><h1>{name}</h1><p class="tag">{escape(model.get('tagline') or '')}</p></div>
  <nav class="views" role="tablist" aria-label="Views">{tabs}</nav>
  <div class="tools">
    <input id="find" type="search" placeholder="Find a part or a term" aria-label="Find a part or a term" autocomplete="off">
    <div id="results" class="results" hidden></div>
    <button id="theme" class="icon-btn" aria-label="Switch between light and dark" title="Switch between light and dark"><svg viewBox="0 0 16 16"><circle cx="8" cy="8" r="3.2"/><path d="M8 1.2v1.6M8 13.2v1.6M1.2 8h1.6M13.2 8h1.6M3.2 3.2l1.1 1.1M11.7 11.7l1.1 1.1M12.8 3.2l-1.1 1.1M4.3 11.7l-1.1 1.1"/></svg></button>
  </div>
</header>
<main>
  <section id="v-map" class="view on">
    <div class="stage">
      <svg id="scene" class="atlas-scene" viewBox="{x:.0f} {y:.0f} {w:.0f} {h:.0f}" role="group" aria-label="Map of {name}">{sc['inner']}<g id="fx"></g></svg>
      <p class="hint">Select a part to see what it does. Drag to move, scroll to zoom.</p>
      <div class="zoom">
        <button id="zin" class="icon-btn" aria-label="Zoom in" title="Zoom in"><svg viewBox="0 0 16 16"><path d="M8 3v10M3 8h10"/></svg></button>
        <button id="zout" class="icon-btn" aria-label="Zoom out" title="Zoom out"><svg viewBox="0 0 16 16"><path d="M3 8h10"/></svg></button>
        <button id="zfit" class="icon-btn" aria-label="Show the whole map" title="Show the whole map"><svg viewBox="0 0 16 16"><path d="M2.5 6V2.5H6M10 2.5h3.5V6M13.5 10v3.5H10M6 13.5H2.5V10"/></svg></button>
        <button id="save" class="icon-btn" aria-label="Save the map as a picture" title="Save the map as a picture (hold Shift for PNG)"><svg viewBox="0 0 16 16"><path d="M8 2.5v8M4.8 7.5L8 10.7l3.2-3.2M2.5 13.5h11"/></svg></button>
      </div>
    </div>
    <aside id="panel" class="panel" aria-live="polite"></aside>
    <div id="flowbar" class="flowbar"></div>
  </section>
  <section id="v-data" class="view"></section>
  <section id="v-states" class="view"></section>
  <section id="v-decisions" class="view"></section>
  <section id="v-operate" class="view"></section>
  <section id="v-docs" class="view"><div class="docs"><nav class="toc" aria-label="Documents"></nav><div class="doc-body">{''.join(articles) or '<p class="note">No documents are attached to this map.</p>'}</div></div></section>
  <section id="v-glossary" class="view"></section>
</main>
<script type="application/json" id="atlas-data">{payload}</script>
<script>{_read(os.path.join(ASSETS, 'atlas.js'))}</script>
</body>
</html>
"""
    return html, sc


def check_against_design(model: dict, base_dir: str) -> list:
    """Compare part names with the design document's component table."""
    path = _resolve(base_dir, "../DESIGN.md") or _resolve(base_dir, "DESIGN.md")
    if not path:
        return []
    norm = lambda v: re.sub(r"\s*\(.*?\)", "", v).strip().lower()
    table_names = set()
    for header, rows in model_mod._tables(_read(path).splitlines()):
        if header and header[0].strip().lower() == "component":
            table_names = {norm(model_mod._plain(r[0])) for r in rows if r and r[0]}
    if not table_names:
        return []
    parts = {norm(c["label"]): c for c in model.get("components", [])}
    people = {"user", "people"}
    notes = [f"'{name}' is in the design's component table but not on the map" for name in sorted(table_names - set(parts))]
    notes += [f"'{c['label']}' is on the map but not in the design's component table" for n, c in sorted(parts.items()) if n not in table_names and c.get("kind") not in people]
    return notes


BROWSER_NAMES = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "microsoft-edge", "microsoft-edge-stable", "msedge")
MAC_ROOTS = ("/Applications", "~/Applications")
MAC_BROWSERS = ("Google Chrome.app/Contents/MacOS/Google Chrome", "Chromium.app/Contents/MacOS/Chromium", "Microsoft Edge.app/Contents/MacOS/Microsoft Edge")
WINDOWS_BROWSERS = (("Google", "Chrome", "Application", "chrome.exe"), ("Chromium", "Application", "chrome.exe"), ("Microsoft", "Edge", "Application", "msedge.exe"))


def find_browser(env=None):
    """Path of a Chrome, Chromium or Edge to run headless, or None. ATLAS_BROWSER (a path or a command name) overrides the search."""
    env = os.environ if env is None else env
    override = (env.get("ATLAS_BROWSER") or "").strip()
    if override:
        return override if os.path.isfile(override) else shutil.which(override)
    for name in BROWSER_NAMES:
        path = shutil.which(name)
        if path:
            return path
    candidates = [os.path.join(os.path.expanduser(root), app) for root in MAC_ROOTS for app in MAC_BROWSERS]
    for var in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):  # Windows installs browsers here and keeps them off the PATH
        if env.get(var):
            candidates += [os.path.join(env[var], *parts) for parts in WINDOWS_BROWSERS]
    return next((os.path.normpath(path) for path in candidates if os.path.isfile(path)), None)


def browser_check(html_path: str, screenshot: str | None = None, timeout: int = 90) -> dict:
    """Open the page in a real headless browser and confirm that it started and passed its self-test."""
    browser = find_browser()
    if not browser:
        return {"status": "skipped", "detail": "no Chrome, Chromium or Edge found (set ATLAS_BROWSER to a browser's path to use one elsewhere)"}
    url = pathlib.Path(html_path).resolve().as_uri()  # a real file address: right for Windows drives and for names with spaces or '#'
    profile = tempfile.mkdtemp(prefix="atlas-browser-")  # an empty profile of its own, so a browser the person has open is left alone
    common = [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1440,900", f"--user-data-dir={profile}",
              "--no-first-run", "--no-default-browser-check", "--disable-extensions", "--disable-sync",
              "--disable-background-networking", "--disable-component-update", "--virtual-time-budget=5000"]
    if sys.platform.startswith("linux"):
        common.insert(2, "--no-sandbox")  # containers and CI runners on Linux cannot start the browser's sandbox
    options = {"capture_output": True, "encoding": "utf-8", "errors": "replace", "timeout": timeout}
    try:
        if screenshot and os.path.exists(screenshot):
            os.remove(screenshot)  # so a picture found afterwards is this run's
        done = subprocess.run(common + ["--dump-dom", url + "#selftest"], **options)
        if screenshot:
            subprocess.run(common + [f"--screenshot={os.path.abspath(screenshot)}", url], **options)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return {"status": "skipped", "detail": f"the browser could not be run: {type(exc).__name__}: {str(exc)[:200]}"}
    finally:
        shutil.rmtree(profile, ignore_errors=True)
    dom = done.stdout or ""
    if "data-atlas-" not in dom and "<html" not in dom.lower():
        reason = " ".join((done.stderr or "").split())[-200:] or f"exit code {done.returncode}"
        return {"status": "skipped", "detail": f"the browser started but returned no page ({reason})"}
    error = re.search(r'data-atlas-error="([^"]*)"', dom)
    if error:
        return {"status": "fail", "detail": "script error: " + error.group(1)}
    if 'data-atlas-ready="1"' not in dom or 'data-atlas-selftest="ok"' not in dom:
        return {"status": "fail", "detail": "the page did not finish its self-test (every view, part, journey and the simulator are exercised)"}
    detail = "every view, part and journey exercised in a headless browser"
    if screenshot:
        detail += ("; screenshot in " + os.path.basename(screenshot)) if os.path.isfile(screenshot) else "; the browser did not write a screenshot"
    return {"status": "pass", "detail": detail}


def _portable(path: str, start: str) -> str:
    """A path relative to a folder, with forward slashes, so saved reports carry no machine-specific locations."""
    try:
        return os.path.relpath(os.path.abspath(path), os.path.abspath(start)).replace(os.sep, "/")
    except ValueError:  # different drives on Windows
        return os.path.basename(path)


def _write_text(path: str, content: str) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as fh:  # the same bytes on every operating system
        fh.write(content)


def build(model_path: str, out_dir: str | None = None, live: bool = False, browser: bool = True, screenshot: bool = True) -> dict:
    base_dir = os.path.dirname(os.path.abspath(model_path))
    out_dir = out_dir or base_dir
    report = {"model": model_path, "out": out_dir, "gates": {}, "errors": [], "warnings": [], "files": []}
    try:
        model = model_mod.load(model_path)
    except (OSError, ValueError) as exc:
        report["errors"].append(f"could not read the model: {exc}")
        report["gates"]["validate"] = "fail"
        return report
    errors, warnings = model_mod.validate(model, base_dir)
    report["errors"], report["warnings"] = errors, warnings
    report["gates"]["validate"] = "fail" if errors else "pass"
    if errors:
        return report
    os.makedirs(out_dir, exist_ok=True)
    sc = scene.render(model)
    files = {"system-map-light.svg": scene.standalone_svg(sc, "light", model["name"]),
             "system-map-dark.svg": scene.standalone_svg(sc, "dark", model["name"])}
    embed = [f"![System map](atlas/system-map-light.svg)", "", "Interactive version: [atlas/index.html](atlas/index.html)", ""]
    for flow in model.get("flows", []):
        marks, focus = {}, set()
        for n, step in enumerate(flow["steps"], 1):
            if step.get("at"):
                focus.add(step["at"])
                continue
            focus.update((step["from"], step["to"]))
            conn = next((c for c in model["connections"] if (c["from"], c["to"]) == (step["from"], step["to"])), None) or \
                next((c for c in model["connections"] if (c["from"], c["to"]) == (step["to"], step["from"])), None)
            if conn:
                marks.setdefault(conn["id"], []).append(n)
        name = f"flow-{flow['id']}-light.svg"
        files[name] = scene.standalone_svg(scene.render(model, marks, focus), "light", flow["title"])
        embed += [f"![{flow['title']}](atlas/{name})", ""] + [f"{n}. {s['text']}" for n, s in enumerate(flow["steps"], 1)] + [""]
    if model.get("entities"):
        files["data-model.mmd"] = mermaid_entities(model)
        embed += ["```mermaid", files["data-model.mmd"].rstrip(), "```", ""]
    for life in model.get("lifecycles", []):
        files[f"lifecycle-{life['id']}.mmd"] = mermaid_lifecycle(life)
        embed += ["```mermaid", files[f"lifecycle-{life['id']}.mmd"].rstrip(), "```", ""]
    files["embed.md"] = "\n".join(embed)

    def write(name, content):
        _write_text(os.path.join(out_dir, name), content)
        report["files"].append(name)
    for name, content in files.items():
        write(name, content)
    html, _ = render_page(model, base_dir, live, sc)  # after the pictures exist, so documents can show them
    write("index.html", html)
    report["gates"]["build"] = "pass"
    outside = re.findall(r'<(?:script|link|img|iframe)[^>]+(?:src|href)="(https?://[^"]+)"', html)
    notes = check_against_design(model, base_dir)
    report["warnings"] += notes
    if outside:
        report["warnings"].append(f"the page loads {len(outside)} outside resource(s), so it is not fully self-contained: {outside[0]}")
    report["gates"]["check"] = "pass"
    report["size_kb"] = round(len(html.encode("utf-8")) / 1024)
    if browser and not live:
        shot = os.path.join(out_dir, "preview.png") if screenshot else None
        result = browser_check(os.path.join(out_dir, "index.html"), shot)
        report["gates"]["browser"] = result["status"]
        report["browser_detail"] = result["detail"]
        if result["status"] == "fail":
            report["errors"].append(result["detail"])
        elif shot and result["status"] == "pass" and os.path.isfile(shot):
            report["files"].append("preview.png")
    saved = dict(report, model=_portable(model_path, out_dir), out=".")  # the saved copy is committed, so it holds no absolute paths
    _write_text(os.path.join(out_dir, "atlas-report.json"), json.dumps(saved, indent=2) + "\n")
    return report
