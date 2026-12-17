import copy
import json
import os
import shutil
import tempfile
import unittest

from helpers import EXAMPLE_DESIGN, ROOT, run

from atlaslib import iso, md, model, page, scene

MODEL = os.path.join(EXAMPLE_DESIGN, "atlas", "system.atlas.json")
HOW = os.path.join(ROOT, "docs", "how-it-works", "atlas", "system.atlas.json")
TRAIL = os.path.join(ROOT, "examples", "trailbook", "docs", "architecture", "trailbook", "atlas", "system.atlas.json")


class ModelRules(unittest.TestCase):
    def setUp(self):
        self.model = model.load(MODEL)
        self.base = os.path.dirname(MODEL)

    def errors(self, m):
        return model.validate(model.normalise(m), self.base)[0]

    def test_examples_are_valid(self):
        for path in (MODEL, HOW, TRAIL):
            errors, _ = model.validate(model.load(path), os.path.dirname(path))
            self.assertEqual(errors, [], path)

    def test_a_journey_step_must_follow_a_real_connection(self):
        m = copy.deepcopy(self.model)
        m["flows"][0]["steps"][0] = {"from": "patient", "to": "db", "text": "The patient talks to the database."}
        self.assertTrue(any("no connection between 'patient' and 'db'" in e for e in self.errors(m)))

    def test_unknown_references_are_errors(self):
        m = copy.deepcopy(self.model)
        m["components"][0]["zone"] = "nowhere"
        m["connections"].append({"from": "app", "to": "ghost", "label": "x"})
        m["deferred"].append({"label": "Thing", "trigger": "later", "when": {"metric": "speed", "gte": 1}})
        errors = self.errors(m)
        for needle in ("zone 'nowhere'", "'ghost'", "'when' needs a metric"):
            self.assertTrue(any(needle in e for e in errors), needle)

    def test_missing_plain_words_is_a_warning(self):
        m = copy.deepcopy(self.model)
        del m["components"][0]["plain"]
        self.assertTrue(any("no 'plain' sentence" in w for w in model.validate(m, self.base)[1]))

    def test_draft_from_a_design_document(self):
        draft = model.draft_from_design(EXAMPLE_DESIGN)
        labels = {c["label"] for c in draft["components"]}
        self.assertIn("PostgreSQL database", labels)
        self.assertGreaterEqual(len(draft["deferred"]), 8)
        self.assertEqual(draft["profile"]["criticality"], "C2")
        kinds = {c["label"]: c["kind"] for c in draft["components"]}
        self.assertEqual(kinds["PostgreSQL database"], "database")
        self.assertEqual(kinds["Payment provider"], "payment")


class Drawing(unittest.TestCase):
    def check_routes(self, m):
        lay = scene.layout(m)
        paths = scene.route(m, lay)
        self.assertEqual(set(paths), {c["id"] for c in m["connections"]})
        pads = {cid: c for cid, c in lay["centres"].items()}
        for conn in m["connections"]:
            pts = paths[conn["id"]]
            self.assertGreaterEqual(len(pts), 2)
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                self.assertTrue(abs(x1 - x2) < 1e-6 or abs(y1 - y2) < 1e-6, "segments run along the grid")
                for cid, (cx, cy) in pads.items():
                    if cid in (conn["from"], conn["to"]):
                        continue
                    for t in (0.25, 0.5, 0.75):
                        px, py = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
                        inside = abs(px - cx) < iso.PAD - 0.05 and abs(py - cy) < iso.PAD - 0.05
                        self.assertFalse(inside, f"{conn['id']} crosses the pad of {cid}")

    def test_roads_never_cross_another_part(self):
        for path in (MODEL, HOW, TRAIL):
            with self.subTest(os.path.basename(os.path.dirname(os.path.dirname(path)))):
                self.check_routes(model.load(path))

    def test_every_kind_can_be_drawn(self):
        for kind in iso.KINDS:
            svg = iso.draw_object(kind, 2.5, 2.5)
            self.assertTrue(svg.startswith("<"), kind)
        self.assertIn("class=\"cl\"", iso.draw_object("auth", 2.5, 2.5, external=True))

    def test_standalone_pictures_have_literal_colours(self):
        sc = scene.render(model.load(MODEL))
        svg = scene.standalone_svg(sc, "dark", "x")
        self.assertNotIn("var(--", svg)
        self.assertNotIn("@", scene.css("light").replace("@media", ""))

    def test_generated_mermaid(self):
        m = model.load(MODEL)
        er = page.mermaid_entities(m)
        self.assertTrue(er.startswith("erDiagram"))
        self.assertIn('patient ||--o{ booking : "made by"', er)
        life = page.mermaid_lifecycle(m["lifecycles"][0])
        self.assertIn("[*] --> held", life)
        self.assertIn("attended --> [*]", life)


class Page(unittest.TestCase):
    def test_build_writes_a_self_contained_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(EXAMPLE_DESIGN, os.path.join(tmp, "d"))
            target = os.path.join(tmp, "d", "atlas", "system.atlas.json")
            report = page.build(target, browser=False)
            self.assertEqual(report["errors"], [])
            self.assertEqual(report["gates"], {"validate": "pass", "build": "pass", "check": "pass"})
            with open(os.path.join(tmp, "d", "atlas", "index.html"), encoding="utf-8") as fh:
                html = fh.read()
            self.assertNotRegex(html, r'<(script|link)[^>]+(src|href)="https?://')
            data = json.loads(html.split('id="atlas-data">')[1].split("</script>")[0].replace("<\\/", "</"))
            self.assertEqual(len(data["components"]), 10)
            self.assertGreater(len(data["glossary"]), 20)
            self.assertIn("design", [d["key"] for d in data["docs"]])
            self.assertEqual([t[0] for t in data["tiers"]], ["S", "M", "L"])

    def test_an_invalid_model_stops_the_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "m.json")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump({"name": "X", "zones": [{"id": "a"}], "components": [{"id": "p", "zone": "b"}]}, fh)
            report = page.build(path, browser=False)
            self.assertEqual(report["gates"]["validate"], "fail")
            self.assertFalse(os.path.exists(os.path.join(tmp, "index.html")))
            self.assertEqual(run("atlas.py", "build", path, "--no-browser")[0], 1)

    def test_browser_gate_when_a_browser_is_available(self):
        if not page.find_browser():
            self.skipTest("no Chrome, Chromium or Edge installed")
        result = page.browser_check(os.path.join(EXAMPLE_DESIGN, "atlas", "index.html"))
        self.assertEqual(result["status"], "pass", result)


class Markdown(unittest.TestCase):
    def test_text_is_escaped_and_links_are_limited(self):
        html = md.Renderer().render("# Hi <script>alert(1)</script>\n\nA [link](javascript:alert(1)) and [ok](https://example.com) and `<b>`.\n")
        self.assertNotIn("<script>", html)
        self.assertNotIn("javascript:", html)
        self.assertIn('href="https://example.com"', html)
        self.assertIn("&lt;b&gt;", html)

    def test_tables_lists_and_checkboxes(self):
        html = md.Renderer().render("| A | B |\n|---|---|\n| 1 | 2 |\n\n- [x] done\n- [ ] not yet\n  - nested\n\n1. one\n2. two\n")
        for needle in ("<table>", "<td>1</td>", 'class="box done"', "<ol>", "nested"):
            self.assertIn(needle, html)


if __name__ == "__main__":
    unittest.main()
