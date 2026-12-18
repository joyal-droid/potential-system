#!/usr/bin/env python3
"""Atlas: turn a system model into an isometric, interactive system map with its documentation.

    atlas.py init --design-dir docs/architecture/<slug>     draft a model from DESIGN.md
    atlas.py validate <model.json>                          check the model
    atlas.py build <model.json> [--out DIR]                 write index.html, pictures and Mermaid text
    atlas.py serve <model.json> [--live]                    preview that redraws as files change
    atlas.py kinds                                          list the objects that can be drawn

The page is one self-contained HTML file that opens offline. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.dont_write_bytecode = True  # leave no __pycache__ folder in the project this skill is installed in
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from atlaslib import iso, model as model_mod, page, serve  # noqa: E402


def cmd_init(args) -> int:
    out_dir = os.path.join(args.design_dir, "atlas")
    out = os.path.join(out_dir, "system.atlas.json")
    if os.path.exists(out) and not args.force:
        print(f"atlas.py: {out} already exists (use --force to replace it)", file=sys.stderr)
        return 2
    try:
        draft = model_mod.draft_from_design(args.design_dir)
    except OSError as exc:
        print(f"atlas.py: {exc}", file=sys.stderr)
        return 2
    os.makedirs(out_dir, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(draft, fh, indent=2)
        fh.write("\n")
    print(json.dumps({"model": out, "components": len(draft["components"]), "connections": len(draft["connections"]),
                      "deferred": len(draft["deferred"]), "next": draft.get("_todo", [])}, indent=2))
    return 0


def cmd_validate(args) -> int:
    try:
        model = model_mod.load(args.model)
    except (OSError, ValueError) as exc:
        print(f"atlas.py: could not read the model: {exc}", file=sys.stderr)
        return 2
    errors, warnings = model_mod.validate(model, os.path.dirname(os.path.abspath(args.model)))
    if args.json:
        print(json.dumps({"errors": errors, "warnings": warnings}, indent=2))
    else:
        for e in errors:
            print("  ERROR  ", e)
        for w in warnings:
            print("  WARNING", w)
        print(f"{len(errors)} error(s), {len(warnings)} warning(s)")
    return 1 if errors else 0


def cmd_build(args) -> int:
    report = page.build(args.model, args.out, browser=not args.no_browser, screenshot=not args.no_screenshot)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for gate in ("validate", "build", "check", "browser"):
            if gate in report["gates"]:
                print(f"  {report['gates'][gate].upper():7} {gate}" + (f"  ({report.get('browser_detail')})" if gate == "browser" else ""))
        for e in report["errors"]:
            print("  ERROR  ", e)
        for w in report["warnings"]:
            print("  WARNING", w)
        if report["files"]:
            print(f"  wrote {len(report['files'])} file(s) to {report['out']}: index.html is {report.get('size_kb', '?')} KB")
    return 1 if report["errors"] else 0


def cmd_serve(args) -> int:
    out = args.out or os.path.dirname(os.path.abspath(args.model))
    return serve.run(args.model, out, args.port, args.host, args.live, args.interval)


def cmd_kinds(_args) -> int:
    print("kind            drawn as   symbol      (set \"external\": true to draw a part as a cloud: run by someone else)")
    for kind, (shape, glyph, outside) in sorted(iso.KINDS.items()):
        print(f"{kind:15} {shape:10} {glyph or '-':11} {'outside service by default' if outside else ''}")
    return 0


def _utf8_console() -> None:
    """Print UTF-8 everywhere: piped output on Windows otherwise uses a legacy code page and fails on some characters."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass


def main(argv=None) -> int:
    _utf8_console()
    ap = argparse.ArgumentParser(description="Build an interactive isometric system map from a model file.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init", help="draft a model from a design document")
    p.add_argument("--design-dir", required=True)
    p.add_argument("--force", action="store_true")
    p.set_defaults(fn=cmd_init)
    p = sub.add_parser("validate", help="check a model")
    p.add_argument("model")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_validate)
    p = sub.add_parser("build", help="write the page, pictures and Mermaid text")
    p.add_argument("model")
    p.add_argument("--out", help="output folder (default: next to the model)")
    p.add_argument("--no-browser", action="store_true", help="skip the headless-browser check")
    p.add_argument("--no-screenshot", action="store_true", help="do not write preview.png")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_build)
    p = sub.add_parser("serve", help="local preview that redraws when files change")
    p.add_argument("model")
    p.add_argument("--out")
    p.add_argument("--port", type=int, default=4173)
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--live", action="store_true", help="also check each component's health_url and colour the map")
    p.add_argument("--interval", type=int, default=15, help="seconds between health checks")
    p.set_defaults(fn=cmd_serve)
    p = sub.add_parser("kinds", help="list drawable objects")
    p.set_defaults(fn=cmd_kinds)
    args = ap.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        return args.fn(args)
    except (TypeError, AttributeError, KeyError, IndexError, ValueError) as exc:
        # the shape check names the usual mistakes; this is for the ones it does not know, so that nobody is handed a traceback
        print(f"atlas.py: the model has a value the map cannot use ({type(exc).__name__}: {exc}). "
              "Compare the part you last changed with an example model, then run 'atlas.py validate'.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except UnicodeDecodeError as exc:  # say it plainly; a traceback helps nobody here
        sys.exit(f"{os.path.basename(__file__)}: a file it had to read is not UTF-8 text ({exc.reason}, byte {exc.start}). Save it as UTF-8 and run this again.")
    except OSError as exc:
        sys.exit(f"{os.path.basename(__file__)}: could not read or write {exc.filename or 'a file'}: {exc.strerror or exc}.")
