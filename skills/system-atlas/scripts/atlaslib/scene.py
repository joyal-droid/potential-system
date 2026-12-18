"""Lay out the system map, route its connections and draw the isometric scene as SVG."""
from __future__ import annotations

import math
import re
from html import escape

from . import iso
from .iso import P, PAD

S = 5.0                # one block of ground per component, in tiles
INSET = 0.38           # gap between a zone's platform edge and its block boundary
SLAB = 0.3             # platform thickness
ACCENTS = ["teal", "orange", "magenta", "blue", "violet", "amber"]


def sid(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]", "-", str(value))


# ------------------------------------------------------------------ layout
def layout(model: dict) -> dict:
    zones = model.get("zones", [])
    comps = model.get("components", [])
    by_zone = {z["id"]: [c for c in comps if c.get("zone") == z["id"]] for z in zones}
    lanes, lane_of = {}, {}
    for index, z in enumerate(zones):
        lanes.setdefault(z.get("lane", index), []).append(z)
        lane_of[z["id"]] = z.get("lane", index)
    zone_lane = {c["id"]: lane_of.get(c.get("zone"), 0) for c in comps}
    pull = {}
    for conn in model.get("connections", []):
        a, b = conn.get("from"), conn.get("to")
        if a in zone_lane and b in zone_lane:
            d = (zone_lane[b] > zone_lane[a]) - (zone_lane[b] < zone_lane[a])
            pull[a] = pull.get(a, 0) + d
            pull[b] = pull.get(b, 0) - d
    blocks, rects, x_cursor = {}, {}, 0
    for lane in sorted(lanes):
        members = sorted(lanes[lane], key=lambda z: z.get("row", 0))
        lane_cols, y_cursor = 1, 0
        for z in members:
            items = by_zone[z["id"]]
            n = max(len(items), 1)
            cols = int(z.get("cols") or math.ceil(n / 3))
            rows = math.ceil(n / cols)
            pinned = any(isinstance(c.get("at"), (list, tuple)) for c in items)
            if cols > 1 and not pinned:
                # things that talk to earlier lanes go in the first column, to later lanes in the last
                items = sorted(items, key=lambda c: pull.get(c["id"], 0))
                free = [(c, r) for c in range(cols) for r in range(rows)]
            else:
                free = [(c, r) for r in range(rows) for c in range(cols)]
            for comp in items:
                if isinstance(comp.get("at"), (list, tuple)) and len(comp["at"]) == 2:
                    cell = (int(comp["at"][0]), int(comp["at"][1]))
                    cols, rows = max(cols, cell[0] + 1), max(rows, cell[1] + 1)
                    if cell in free:
                        free.remove(cell)
                else:
                    cell = free.pop(0) if free else (0, rows)
                    rows = max(rows, cell[1] + 1)
                blocks[comp["id"]] = (x_cursor + cell[0], y_cursor + cell[1])
            rects[z["id"]] = [x_cursor, y_cursor, cols, rows]
            lane_cols = max(lane_cols, cols)
            y_cursor += rows
        x_cursor += lane_cols
    centres = {cid: (b[0] * S + S / 2, b[1] * S + S / 2) for cid, b in blocks.items()}
    slabs = {zid: (r[0] * S + INSET, r[1] * S + INSET, (r[0] + r[2]) * S - INSET, (r[1] + r[3]) * S - INSET) for zid, r in rects.items()}
    return {"blocks": blocks, "centres": centres, "slabs": slabs}


# ------------------------------------------------------------------ routing
HIDDEN_SLOTS = [0.7, 0.38, 1.0, 0.54, 0.86]
OPEN_SLOTS = [0.0, -0.5, 0.5, -0.9, 0.9, -0.25, 0.25, 0.7, -0.7]
LANES = [0.0, 0.45, -0.45, 0.9, -0.9, 0.22, -0.22]


def _take(taken: list, slots: list) -> float:
    for slot in slots:
        if all(abs(slot - used) >= 0.2 for used in taken):
            taken.append(slot)
            return slot
    taken.append(slots[0])
    return slots[0]


def route(model: dict, lay: dict) -> dict:
    """Return {connection id: [grid points]} using streets between blocks."""
    blocks, centres = lay["blocks"], lay["centres"]
    occupied = set(blocks.values())
    zone_of = {c["id"]: c.get("zone") for c in model.get("components", [])}
    ports, plans = {}, []
    conns = [c for c in model.get("connections", []) if c.get("from") in blocks and c.get("to") in blocks and c["from"] != c["to"]]
    for conn in conns:
        a, b = conn["from"], conn["to"]
        (ai, aj), (bi, bj) = blocks[a], blocks[b]
        di, dj = bi - ai, bj - aj
        between_free = dj == 0 and all((i, aj) not in occupied for i in range(min(ai, bi) + 1, max(ai, bi)))
        if dj == 0 and di != 0 and between_free:
            plans.append((conn, "sx", 1 if di > 0 else -1))
        elif di == 0 and abs(dj) == 1 and zone_of.get(a) == zone_of.get(b):
            plans.append((conn, "sy", 1 if dj > 0 else -1))
        else:
            plans.append((conn, "rt", (1 if di >= 0 else -1, -1 if di > 0 else 1)))
    plans.sort(key=lambda p: 0 if p[1] != "rt" else 1)
    ends, streets = {}, {}
    max_y = (max((b[1] for b in blocks.values()), default=0) + 1) * S
    for conn, kind, arg in plans:
        a, b = conn["from"], conn["to"]
        (ax, ay), (bx, by) = centres[a], centres[b]
        key = conn["id"]
        if kind in ("sx", "sy"):
            axis = "x" if kind == "sx" else "y"
            hidden = (b, "-" + axis) if arg > 0 else (a, "-" + axis)
            other = (a, "+" + axis) if arg > 0 else (b, "+" + axis)
            off = _take(ports.setdefault(hidden, []), HIDDEN_SLOTS)
            ports.setdefault(other, []).append(off)
            if kind == "sx":
                ends[key] = [(ax + arg * PAD, ay + off), (bx - arg * PAD, by + off)]
            else:
                ends[key] = [(ax + off, ay + arg * PAD), (bx + off, by - arg * PAD)]
            continue
        side_a, side_b = arg
        off_a = _take(ports.setdefault((a, "+x" if side_a > 0 else "-x"), []), OPEN_SLOTS if side_a > 0 else HIDDEN_SLOTS)
        off_b = _take(ports.setdefault((b, "+x" if side_b > 0 else "-x"), []), OPEN_SLOTS if side_b > 0 else HIDDEN_SLOTS)
        (ai, aj), (bi, bj) = blocks[a], blocks[b]
        xa = (ai + (1 if side_a > 0 else 0)) * S
        xb = (bi + (1 if side_b > 0 else 0)) * S
        start, end = (ax + side_a * PAD, ay + off_a), (bx + side_b * PAD, by + off_b)
        if xa == xb:
            streets.setdefault(("V", xa), []).append((key, min(start[1], end[1]), max(start[1], end[1])))
            ends[key] = [start, ("V", xa), end]
        else:
            lo_x, hi_x = min(xa, xb), max(xa, xb)
            candidates = sorted({j * S for j in range(min(aj, bj), max(aj, bj) + 2)})

            def street_cost(y):
                busy = sum(1 for (_, slo, shi) in streets.get(("H", y), []) if lo_x < shi and slo < hi_x)
                edge = 0 if y in (0, max_y) else 0.6
                return abs(start[1] - y) + abs(end[1] - y) + busy * 2.2 + edge
            yh = min(candidates, key=street_cost)
            streets.setdefault(("V", xa), []).append((key, min(start[1], yh), max(start[1], yh)))
            streets.setdefault(("H", yh), []).append((key, min(xa, xb), max(xa, xb)))
            streets.setdefault(("V", xb), []).append((key, min(end[1], yh), max(end[1], yh)))
            ends[key] = [start, ("V", xa), ("H", yh), ("V", xb), end]
    shift = {}
    for street, segments in streets.items():
        placed = []
        for key, lo, hi in sorted(segments, key=lambda s: (s[1], s[2])):
            used = {lane for (other, olo, ohi, lane) in placed if lo < ohi + 0.3 and olo < hi + 0.3}
            lane = next((i for i in range(len(LANES)) if i not in used), 0)
            placed.append((key, lo, hi, lane))
            shift[(key, street)] = LANES[lane]
    paths = {}
    for key, plan in ends.items():
        if len(plan) == 2:
            paths[key] = plan
            continue
        start, end = plan[0], plan[-1]
        mids = plan[1:-1]
        val = [coord + shift.get((key, (axis, coord)), 0.0) for axis, coord in mids]
        if len(mids) == 1:
            pts = [start, (val[0], start[1]), (val[0], end[1]), end]
        else:
            pts = [start, (val[0], start[1]), (val[0], val[1]), (val[2], val[1]), (val[2], end[1]), end]
        clean = [pts[0]]
        for point in pts[1:]:
            if abs(point[0] - clean[-1][0]) > 1e-6 or abs(point[1] - clean[-1][1]) > 1e-6:
                clean.append(point)
        paths[key] = clean
    return paths


# ------------------------------------------------------------------ drawing
def _path_d(points) -> str:
    screen = [P(x, y, 0.0) for x, y in points]
    return "M" + " L".join(f"{sx:.1f},{sy:.1f}" for sx, sy in screen), screen


def _arrow(screen, size: float = 7.0) -> str:
    """Arrowhead polygon at the end of a screen path."""
    (x1, y1), (x2, y2) = screen[-2], screen[-1]
    length = math.hypot(x2 - x1, y2 - y1) or 1.0
    ux, uy = (x2 - x1) / length, (y2 - y1) / length
    bx, by = x2 - ux * size * 1.5, y2 - uy * size * 1.5
    return iso.pts((x2 + ux, y2 + uy), (bx - uy * size * 0.7, by + ux * size * 0.7), (bx + uy * size * 0.7, by - ux * size * 0.7))


def _length(a, b) -> float:
    """Segment length, rounded so that the last-digit differences between Python versions never change an ordering."""
    return round(math.hypot(b[0] - a[0], b[1] - a[1]), 3)


def _mids(screen):
    """Candidate label spots along the path: the middle of the longest segment first."""
    segs = sorted(zip(screen, screen[1:]), key=lambda s: -_length(s[0], s[1]))
    spots = []
    for t in (0.5, 0.3, 0.7):
        for a, b in segs:
            if _length(a, b) >= (30 if t == 0.5 else 90):
                spots.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return spots or [((screen[0][0] + screen[-1][0]) / 2, (screen[0][1] + screen[-1][1]) / 2)]


class Bounds:
    def __init__(self):
        self.x0 = self.y0 = float("inf")
        self.x1 = self.y1 = float("-inf")

    def add(self, x, y):
        self.x0, self.y0, self.x1, self.y1 = min(self.x0, x), min(self.y0, y), max(self.x1, x), max(self.y1, y)

    def rect(self, x, y, w, h):
        self.add(x, y)
        self.add(x + w, y + h)


def _overlaps(rect, others) -> int:
    x, y, w, h = rect
    return sum(1 for (ox, oy, ow, oh) in others if x < ox + ow and ox < x + w and y < oy + oh and oy < y + h)


def _hits_slab(rect, slab) -> bool:
    x, y, w, h = rect
    x0, y0, x1, y1 = slab
    for sx, sy in ((x, y), (x + w, y), (x, y + h), (x + w, y + h), (x + w / 2, y + h / 2)):
        gx, gy = iso.unproject(sx, sy)
        if x0 < gx < x1 and y0 < gy < y1:
            return True
    return False


def render(model: dict, marks: dict | None = None, focus: set | None = None) -> dict:
    """Draw the scene. `marks` maps connection ids to step numbers and `focus` is a set of
    component ids; both are used for the static picture of one flow."""
    lay = layout(model)
    paths = route(model, lay)
    centres, slabs = lay["centres"], lay["slabs"]
    zones = model.get("zones", [])
    accent = {z["id"]: z.get("accent") or ACCENTS[i % len(ACCENTS)] for i, z in enumerate(zones)}
    comp_zone = {c["id"]: c.get("zone") for c in model.get("components", [])}
    bounds, out = Bounds(), []

    out.append("@@GRID@@")
    # platforms
    out.append('<g class="zones">')
    for z in sorted(zones, key=lambda z: slabs[z["id"]][0] + slabs[z["id"]][1]):
        x0, y0, x1, y1 = slabs[z["id"]]
        for gx, gy, gz in ((x0, y0, 0), (x1, y0, 0), (x0, y1, 0), (x1, y1, -SLAB)):
            bounds.add(*P(gx, gy, gz))
        out.append(f'<g class="zone za-{accent[z["id"]]}" id="z-{sid(z["id"])}" data-zone="{escape(z["id"])}">'
                   f'{iso.box(x0, y0, -SLAB, x1 - x0, y1 - y0, SLAB, "zn")}</g>')
    out.append("</g>")

    # roads
    dense = " dense" if len(model.get("connections", [])) > 16 else ""
    out.append(f'<g class="roads{dense}">')
    road_labels = []
    for conn in model.get("connections", []):
        pts = paths.get(conn["id"])
        if not pts:
            continue
        d, screen = _path_d(pts)
        for sx, sy in screen:
            bounds.add(sx, sy)
        kind = "async" if conn.get("kind") in ("async", "event", "background") else "sync"
        on = (" on" if conn["id"] in marks else " off") if marks else ""
        out.append(f'<g class="road k-{kind}{on}" id="r-{sid(conn["id"])}" data-id="{escape(conn["id"])}" data-from="{escape(conn["from"])}" '
                   f'data-to="{escape(conn["to"])}" tabindex="0" role="button" aria-label="{escape(conn.get("label") or "connection")}">'
                   f'<path class="hit" d="{d}"/><path class="band" d="{d}"/><path class="core" d="{d}"/>'
                   f'<polygon class="head" points="{_arrow(screen, 5.6 if dense else 7.0)}"/></g>')
        road_labels.append((conn, _mids(screen)))
    out.append("</g>")

    # objects, far to near
    out.append('<g class="comps">')
    label_rects, body_rects, tight_rects, labels = [], [], [], []
    for comp in sorted(model.get("components", []), key=lambda c: sum(centres.get(c["id"], (0, 0)))):
        if comp["id"] not in centres:
            continue
        cx, cy = centres[comp["id"]]
        shape, _ = iso.shape_of(comp.get("kind", "generic"), comp.get("external"))
        is_person = shape in ("person", "people")
        classes = ["comp", "s-" + shape, "za-" + accent.get(comp_zone.get(comp["id"]), "blue")]
        if comp.get("status") == "planned":
            classes.append("planned")
        if focus is not None:
            classes.append("on" if comp["id"] in focus else "dim")
        tip = comp.get("plain") or comp.get("sub") or ""
        out.append(f'<g class="{" ".join(classes)}" id="c-{sid(comp["id"])}" data-id="{escape(comp["id"])}" tabindex="0" role="button" '
                   f'aria-label="{escape(comp.get("label", comp["id"]))}"><title>{escape(tip)}</title>'
                   f'<g class="padg">{iso.pad(cx, cy, is_person)}</g>'
                   f'<g class="body">{iso.draw_object(comp.get("kind", "generic"), cx, cy, int(comp.get("count", 1) or 1), comp.get("external"), comp.get("glyph", ""))}</g></g>')
        sx, sy = P(cx, cy, 0)
        height = iso.HEIGHTS.get(shape, 1.2) * iso.ZU
        body_rects.append((sx - 44, sy - 20 - height, 88, height + 54))
        tight_rects.append((sx - 32, sy - 14 - height, 64, height + 18))
        bounds.rect(sx - PAD * iso.TW, sy - 24 - height, PAD * 2 * iso.TW, height + 60)
        lines = iso.wrap(comp.get("label", comp["id"]), 17, 2)
        sub = comp.get("sub", "")
        rows = [(line, "ct") for line in lines]
        if len(lines) == 1 and sub:
            rows.append((sub if len(sub) <= 26 else sub[:25].rstrip() + "…", "cs"))
        width = max(len(text) * (6.5 if cls == "ct" else 5.6) for text, cls in rows) + 18
        fx, fy = P(cx + PAD, cy + PAD, 0)
        rect = (fx - width / 2, fy - 5, width, 15 * len(rows) + 7)
        label_rects.append(rect)
        bounds.rect(*rect)
        dim = " dim" if focus is not None and comp["id"] not in focus else ""
        parts = [f'<g class="clabel{dim}" data-for="{escape(comp["id"])}"><rect class="pill" x="{rect[0]:.1f}" y="{rect[1]:.1f}" width="{rect[2]:.1f}" height="{rect[3]:.1f}" rx="7"/>']
        for row, (text, cls) in enumerate(rows):
            parts.append(iso.text(fx, fy + 9.5 + row * 15, text, cls))
        labels.append("".join(parts) + "</g>")
    out.append("</g>")

    # labels on top
    out.append('<g class="labels">')
    out.extend(labels)
    taken = list(label_rects) + body_rects
    tab_rects = []
    for z in zones:
        x0, y0, x1, y1 = slabs[z["id"]]
        title = z.get("label", z["id"])
        w, h = len(title) * 6.9 + 34, 24
        tx, ty = P(x0, y0, 0)
        fx, fy = P(x1, y1, -SLAB)
        lx, ly = P(x0, y1, 0)
        rx, ry = P(x1, y0, 0)
        options = [((tx - w / 2, ty - 16 - h, w, h), (tx, ty)), ((fx - w / 2, fy + 12, w, h), (fx, fy)),
                   ((lx - 12 - w, ly - h / 2 - 4, w, h), (lx, ly)), ((rx + 12, ry - h / 2 - 4, w, h), (rx, ry))]
        others = [s for zid, s in slabs.items() if zid != z["id"]]

        def cost(option):
            rect = option[0]
            return _overlaps(rect, taken) * 2 + sum(3 for s in others if _hits_slab(rect, s)) + (1 if _hits_slab(rect, slabs[z["id"]]) else 0)
        rect, (ax, ay) = min(options, key=cost)
        taken.append(rect)
        tab_rects.append(rect)
        bounds.rect(*rect)
        cxm, cym = rect[0] + rect[2] / 2, rect[1] + rect[3] / 2
        gem = iso.pts((rect[0] + 9, cym), (rect[0] + 15, cym - 4), (rect[0] + 21, cym), (rect[0] + 15, cym + 4))
        out.append(f'<g class="ztab za-{accent[z["id"]]}" data-zone="{escape(z["id"])}" tabindex="0" role="button" aria-label="{escape(title)}">'
                   f'<path class="lead" d="M{ax:.1f},{ay:.1f} L{cxm:.1f},{(rect[1] + rect[3] if rect[1] < ay else rect[1]):.1f}"/>'
                   f'<rect class="tab" x="{rect[0]:.1f}" y="{rect[1]:.1f}" width="{rect[2]:.1f}" height="{rect[3]:.1f}" rx="12"/>'
                   f'<polygon class="gem" points="{gem}"/>{iso.text(rect[0] + 27, cym + 4, title, "zt", "start")}</g>')
    taken = list(label_rects) + tight_rects + tab_rects
    spots = {}
    badge_spots = {}
    if marks:
        used = list(label_rects) + tight_rects + tab_rects
        for conn, mids in road_labels:
            numbers = marks.get(conn["id"])
            if not numbers:
                continue
            w = 24 * len(numbers)
            choice = mids[0]
            for mx, my in mids:
                rect = (mx - w / 2, my - 12, w, 24)
                if not _overlaps(rect, used):
                    choice = (mx, my)
                    break
            used.append((choice[0] - w / 2, choice[1] - 12, w, 24))
            badge_spots[conn["id"]] = choice
    for conn, mids in road_labels:
        text = conn.get("label") or ""
        text = text if len(text) <= 30 else text[:29].rstrip() + "…"
        w = len(text) * 5.5 + 8
        choice, hidden = mids[0], True
        for mx, my in mids:
            rect = (mx - w / 2, my - 19, w, 15)
            if not _overlaps(rect, taken):
                choice, hidden = (mx, my), False
                taken.append(rect)
                break
        spots[conn["id"]] = choice
        if marks:
            continue  # a flow picture carries numbers only; the step list beside it has the words
        if text:
            on = " on" if marks and conn["id"] in marks else ""
            quiet = " quiet" if hidden and not on else ""
            mx, my = choice
            out.append(f'<g class="rlabel{on}{quiet}" data-road="{escape(conn["id"])}">{iso.text(mx, my - 8, text, "rt halo")}{iso.text(mx, my - 8, text, "rt")}</g>')
    out.append("</g>")

    # numbered badges for a static flow picture
    if marks:
        out.append('<g class="marks">')
        for conn, _ in road_labels:
            numbers = marks.get(conn["id"])
            if not numbers:
                continue
            mx, my = badge_spots[conn["id"]]
            for k, number in enumerate(numbers):
                bx = mx + (k - (len(numbers) - 1) / 2) * 24
                out.append(f'<circle class="badge" cx="{bx:.1f}" cy="{my:.1f}" r="10.5"/>{iso.text(bx, my + 4, str(number), "bn")}')
        out.append("</g>")

    pad_px = 30
    vb = (bounds.x0 - pad_px, bounds.y0 - pad_px, bounds.x1 - bounds.x0 + 2 * pad_px, bounds.y1 - bounds.y0 + 2 * pad_px)
    grid = (f'<defs><pattern id="atlas-dots" width="{iso.TW:.0f}" height="{iso.TH:.0f}" patternUnits="userSpaceOnUse">'
            f'<circle class="gd" cx="0" cy="0" r="1"/><circle class="gd" cx="{iso.TW:.0f}" cy="0" r="1"/><circle class="gd" cx="0" cy="{iso.TH:.0f}" r="1"/>'
            f'<circle class="gd" cx="{iso.TW:.0f}" cy="{iso.TH:.0f}" r="1"/><circle class="gd" cx="{iso.TW / 2:.0f}" cy="{iso.TH / 2:.0f}" r="1"/></pattern></defs>'
            f'<rect class="grid" x="{vb[0] - 2000:.0f}" y="{vb[1] - 2000:.0f}" width="{vb[2] + 4000:.0f}" height="{vb[3] + 4000:.0f}" fill="url(#atlas-dots)"/>')
    return {"inner": "".join(out).replace("@@GRID@@", grid), "viewbox": vb, "layout": lay, "paths": paths}


# ------------------------------------------------------------------ themes
THEMES = {
    "light": {"paper": "#F2F5F8", "grid": "#D8E0E8", "ink": "#17253B", "muted": "#5E6E82", "line": "#17253B",
              "top": "#FFFFFF", "left": "#E3E9EF", "right": "#C9D4DF", "slab": "#FAFBFC", "pad-top": "#FFFFFF",
              "pad-left": "#D5DEE7", "pad-right": "#BCC8D5", "road": "#9DAFC4", "road-core": "#FFFFFF", "label": "#FFFFFF",
              "select": "#1F5FE0", "ok": "#12976B", "bad": "#D43D51", "warn": "#C98A00",
              "teal": "#10A896", "orange": "#F0692B", "magenta": "#D5237B", "blue": "#2D6CF0", "violet": "#7A4ADB", "amber": "#DDA000"},
    "dark": {"paper": "#0E1621", "grid": "#1D2A3A", "ink": "#E6EDF5", "muted": "#93A3B8", "line": "#C5D2E2",
             "top": "#26374D", "left": "#1C2A3C", "right": "#15202F", "slab": "#162231", "pad-top": "#2B3E57",
             "pad-left": "#1E2D41", "pad-right": "#172433", "road": "#3A4C63", "road-core": "#0E1621", "label": "#18263A",
             "select": "#6EA2FF", "ok": "#35C592", "bad": "#FF6B7F", "warn": "#F0BC42",
             "teal": "#2CC9B5", "orange": "#FF8A4F", "magenta": "#F0559F", "blue": "#5B93FF", "violet": "#A07BFF", "amber": "#F2C230"},
}

SCENE_CSS = """
.atlas-scene{font-family:"Avenir Next","Avenir","Segoe UI Variable Text","Segoe UI","Helvetica Neue",system-ui,sans-serif}
.atlas-scene .gd{fill:@grid}
.atlas-scene .t{fill:@top;stroke:@line;stroke-width:1.15;stroke-linejoin:round}
.atlas-scene .l{fill:@left;stroke:@line;stroke-width:1.15;stroke-linejoin:round}
.atlas-scene .r{fill:@right;stroke:@line;stroke-width:1.15;stroke-linejoin:round}
.atlas-scene .zn.t{fill:@slab;stroke:@line;stroke-width:1}
.atlas-scene .pd.t{fill:@pad-top;stroke:@road;stroke-width:1}.atlas-scene .pd.l{fill:@pad-left;stroke:@road;stroke-width:1}.atlas-scene .pd.r{fill:@pad-right;stroke:@road;stroke-width:1}
.atlas-scene .ac.t,.atlas-scene .ac.l,.atlas-scene .ac.r{fill:@top}
.atlas-scene .scr.l{fill:@top}
.atlas-scene .gl{fill:none;stroke:@line;stroke-width:1.5;stroke-linecap:round;stroke-linejoin:round}
.atlas-scene .gl path,.atlas-scene .gl circle,.atlas-scene .gl rect,.atlas-scene .gl ellipse{vector-effect:non-scaling-stroke}
.atlas-scene .gl .dot,.atlas-scene .gl .fillable{fill:@line}
.atlas-scene .cl{fill:@top;stroke:@line;stroke-width:1.3;stroke-linejoin:round}
.atlas-scene .stem{stroke:@line;stroke-width:1.1;stroke-dasharray:1.5 4;stroke-linecap:round;fill:none}
.atlas-scene .head.p{stroke-width:1.15}
.atlas-scene .road .band{fill:none;stroke:@road;stroke-width:5;stroke-linecap:round;stroke-linejoin:round}
.atlas-scene .road .core{fill:none;stroke:none}
.atlas-scene .road.k-async .band{stroke-width:3;stroke-dasharray:2 7}
.atlas-scene .road .head{fill:@road;stroke:@road;stroke-width:1.5;stroke-linejoin:round}
.atlas-scene .road .hit{fill:none;stroke:transparent;stroke-width:20}
.atlas-scene .roads.dense .road .band{stroke-width:3.2}
.atlas-scene .roads.dense .road.k-async .band{stroke-width:2.4}
.atlas-scene .roads.dense .road .hit{stroke-width:12}
.atlas-scene .pill{fill:@label;stroke:@grid;stroke-width:1}
.atlas-scene .ct{font-size:11.5px;font-weight:600;fill:@ink}
.atlas-scene .cs{font-size:10px;fill:@muted}
.atlas-scene .rt{font-size:10.2px;fill:@muted}
.atlas-scene .rt.halo{stroke:@paper;stroke-width:4;stroke-linejoin:round}
.atlas-scene .rlabel.quiet{display:none}
.atlas-scene .tab{fill:@label;stroke-width:1.4}
.atlas-scene .zt{font-size:12px;font-weight:600;fill:@ink}
.atlas-scene .lead{fill:none;stroke-width:1.4;stroke-dasharray:.5 5;stroke-linecap:round}
.atlas-scene .badge{fill:@select;stroke:@paper;stroke-width:2}
.atlas-scene .bn{font-size:11.5px;font-weight:700;fill:#fff}
.atlas-scene .road.on .band,.atlas-scene .road.on .head{stroke:@select}
.atlas-scene .road.on .head{fill:@select}
.atlas-scene .road.off{opacity:.3}
.atlas-scene .comp.on .pd.t{stroke:@select;stroke-width:2.2}
.atlas-scene .comp.dim,.atlas-scene .clabel.dim{opacity:.38}
.atlas-scene .comp.planned .body{opacity:.45}
.atlas-scene .comp.planned .t,.atlas-scene .comp.planned .l,.atlas-scene .comp.planned .r{stroke-dasharray:3 3}
"""
for _name in ACCENTS:
    SCENE_CSS += (f".atlas-scene .za-{_name} .zn.l,.atlas-scene .za-{_name} .zn.r{{fill:@{_name};stroke:@{_name}}}"
                  f".atlas-scene .ztab.za-{_name} .tab,.atlas-scene .ztab.za-{_name} .lead{{stroke:@{_name}}}"
                  f".atlas-scene .ztab.za-{_name} .gem{{fill:@{_name}}}"
                  f".atlas-scene .comp.za-{_name} .ac.t{{fill:@{_name}}}\n")


def css(theme: str | None = None) -> str:
    """Scene stylesheet. With a theme name colours are literal (for standalone SVG files);
    without one they are CSS variables so the page can switch themes."""
    if theme:
        tokens = THEMES[theme]
        return re.sub(r"@([a-z-]+)", lambda m: tokens[m.group(1)], SCENE_CSS)
    return re.sub(r"@([a-z-]+)", lambda m: f"var(--{m.group(1)})", SCENE_CSS)


def standalone_svg(scene: dict, theme: str = "light", title: str = "") -> str:
    x, y, w, h = scene["viewbox"]
    tokens = THEMES[theme]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" class="atlas-scene" viewBox="{x:.0f} {y:.0f} {w:.0f} {h:.0f}" width="{w:.0f}" height="{h:.0f}" role="img" '
            f'aria-label="{escape(title)}"><title>{escape(title)}</title><style>{css(theme)}</style>'
            f'<rect x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" fill="{tokens["paper"]}"/>{scene["inner"]}</svg>')
