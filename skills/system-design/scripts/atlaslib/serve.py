"""A small local preview server: rebuilds when the model or the documents change, tells the
open page to reload, and (optionally) checks each part's health address."""
from __future__ import annotations

import http.server
import json
import os
import threading
import time
import urllib.request

from . import model as model_mod, page


class State:
    def __init__(self, model_path: str, out_dir: str, live: bool, interval: int):
        self.model_path, self.out_dir, self.live, self.interval = model_path, out_dir, live, max(5, interval)
        self.version, self.health, self.last_report = "0", {}, {}
        self.lock = threading.Lock()

    def sources(self) -> list:
        base = os.path.dirname(os.path.abspath(self.model_path))
        paths = [self.model_path, os.path.join(page.ASSETS, "atlas.css"), os.path.join(page.ASSETS, "atlas.js")]
        try:
            model = model_mod.load(self.model_path)
            paths += [d["path"] for d in page._collect_docs(model, base)]
        except (OSError, ValueError):
            pass
        return paths

    def stamp(self) -> str:
        total = 0.0
        for path in self.sources():
            try:
                total += os.path.getmtime(path)
            except OSError:
                pass
        return f"{total:.3f}"

    def rebuild(self):
        report = page.build(self.model_path, self.out_dir, live=True, browser=False)
        with self.lock:
            self.last_report = report
            self.version = self.stamp()
        status = "ok" if not report["errors"] else "errors: " + "; ".join(report["errors"][:3])
        print(f"[atlas] rebuilt ({status})", flush=True)

    def watch(self):
        while True:
            time.sleep(1.0)
            if self.stamp() != self.version:
                self.rebuild()

    def check_health(self):
        while True:
            try:
                model = model_mod.load(self.model_path)
            except (OSError, ValueError):
                model = {"components": []}
            result = {}
            for comp in model.get("components", []):
                url = comp.get("health_url")
                if not isinstance(url, str) or not url.lower().startswith(("http://", "https://")):
                    continue
                started = time.time()
                try:
                    request = urllib.request.Request(url, method="GET", headers={"User-Agent": "atlas-health-check"})
                    with urllib.request.urlopen(request, timeout=5) as response:
                        code = response.status
                    result[comp["id"]] = {"ok": 200 <= code < 400, "code": code, "ms": round((time.time() - started) * 1000)}
                except Exception as exc:  # any failure means "not answering"
                    result[comp["id"]] = {"ok": False, "code": getattr(exc, "code", 0), "error": type(exc).__name__, "ms": round((time.time() - started) * 1000)}
            with self.lock:
                self.health = result
            time.sleep(self.interval)


def run(model_path: str, out_dir: str, port: int = 4173, host: str = "127.0.0.1", live: bool = False, interval: int = 15) -> int:
    state = State(model_path, out_dir, live, interval)
    state.rebuild()

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=out_dir, **kwargs)

        def _send(self, body: bytes, kind: str):
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path.startswith("/__atlas/version"):
                with state.lock:
                    self._send(state.version.encode(), "text/plain")
            elif self.path.startswith("/__atlas/status"):
                with state.lock:
                    self._send(json.dumps(state.health).encode(), "application/json")
            else:
                super().do_GET()

        def end_headers(self):
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def log_message(self, *args):
            pass

    threading.Thread(target=state.watch, daemon=True).start()
    if live:
        threading.Thread(target=state.check_health, daemon=True).start()
    server = http.server.ThreadingHTTPServer((host, port), Handler)
    print(f"[atlas] preview at http://{host}:{port}/  (Ctrl+C to stop)" + ("; live health checks on" if live else ""), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0
