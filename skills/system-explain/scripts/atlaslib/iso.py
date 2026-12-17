"""Isometric drawing primitives and the object library for the system map.

Everything here is plain geometry that returns SVG markup. Coordinates are in tiles on a
ground grid (x runs down-right on screen, y runs down-left, z is up). Faces carry CSS classes
(t = top, l = left-facing, r = right-facing) so one stylesheet themes every object.
"""
from __future__ import annotations

import math
from html import escape

TW, TH, ZU = 56.0, 28.0, 28.0  # tile width, tile height and one unit of height, in pixels
R2 = math.sqrt(2) / 2


def P(x: float, y: float, z: float = 0.0):
    """Project a grid point to the screen."""
    return ((x - y) * TW / 2, (x + y) * TH / 2 - z * ZU)


def unproject(sx: float, sy: float):
    """Screen point back to ground-plane grid coordinates (z = 0)."""
    a, b = sx / (TW / 2), sy / (TH / 2)
    return ((a + b) / 2, (b - a) / 2)


def pts(*points) -> str:
    return " ".join(f"{px:.1f},{py:.1f}" for px, py in points)


def poly(points, cls: str, extra: str = "") -> str:
    return f'<polygon class="{cls}" points="{pts(*points)}"{extra}/>'


def box(x, y, z, w, d, h, cls: str = "") -> str:
    """A cuboid with its three visible faces."""
    top = [P(x, y, z + h), P(x + w, y, z + h), P(x + w, y + d, z + h), P(x, y + d, z + h)]
    left = [P(x, y + d, z + h), P(x + w, y + d, z + h), P(x + w, y + d, z), P(x, y + d, z)]
    right = [P(x + w, y, z + h), P(x + w, y + d, z + h), P(x + w, y + d, z), P(x + w, y, z)]
    c = f" {cls}" if cls else ""
    return poly(left, "l" + c) + poly(right, "r" + c) + poly(top, "t" + c)


def cbox(cx, cy, z, w, d, h, cls: str = "") -> str:
    """A cuboid given by the centre of its footprint."""
    return box(cx - w / 2, cy - d / 2, z, w, d, h, cls)


def cylinder(cx, cy, z, r, h, cls: str = "") -> str:
    sx, top = P(cx, cy, z + h)
    _, bot = P(cx, cy, z)
    rx, ry = r * TW * R2, r * TH * R2
    c = f" {cls}" if cls else ""
    body = (f'<path class="l{c}" d="M{sx - rx:.1f},{top:.1f} V{bot:.1f} A{rx:.1f},{ry:.1f} 0 0 0 {sx + rx:.1f},{bot:.1f} '
            f'V{top:.1f} A{rx:.1f},{ry:.1f} 0 0 1 {sx - rx:.1f},{top:.1f}Z"/>')
    shade = (f'<path class="r{c}" d="M{sx:.1f},{top + ry:.1f} V{bot + ry:.1f} A{rx:.1f},{ry:.1f} 0 0 0 {sx + rx:.1f},{bot:.1f} '
             f'V{top:.1f} A{rx:.1f},{ry:.1f} 0 0 1 {sx:.1f},{top + ry:.1f}Z"/>')
    cap = f'<ellipse class="t{c}" cx="{sx:.1f}" cy="{top:.1f}" rx="{rx:.1f}" ry="{ry:.1f}"/>'
    return body + shade + cap


def on_face(face: str, x, y, z, w, d, h, inner: str) -> str:
    """Place flat artwork drawn in a 0..1 box onto one face of the cuboid at (x, y, z)."""
    if face == "l":
        ox, oy = P(x, y + d, z + h)
        m = (w * TW / 2, w * TH / 2, 0, h * ZU, ox, oy)
    elif face == "r":
        ox, oy = P(x + w, y + d, z + h)
        m = (d * TW / 2, -d * TH / 2, 0, h * ZU, ox, oy)
    else:
        ox, oy = P(x, y, z + h)
        m = (w * TW / 2, w * TH / 2, -d * TW / 2, d * TH / 2, ox, oy)
    return f'<g class="gl" transform="matrix({m[0]:.2f},{m[1]:.2f},{m[2]:.2f},{m[3]:.2f},{m[4]:.1f},{m[5]:.1f})">{inner}</g>'


# Flat symbols drawn in a 0..1 box. Strokes keep their width when placed on a face.
GLYPHS = {
    "rack": '<path d="M.18 .2H.82M.18 .36H.82M.18 .52H.82"/><circle class="dot" cx=".27" cy=".78" r=".05"/>',
    "gear": '<circle cx=".5" cy=".5" r=".17"/><path d="M.5 .2v.1M.5 .7v.1M.2 .5h.1M.7 .5h.1M.29 .29l.07 .07M.64 .64l.07 .07M.71 .29l-.07 .07M.36 .64l-.07 .07"/>',
    "bolt": '<path class="fillable" d="M.58 .14L.3 .56H.5L.42 .86L.72 .42H.52Z"/>',
    "lock": '<rect x=".3" y=".48" width=".4" height=".32" rx=".04"/><path d="M.37 .48V.38a.13 .13 0 0 1 .26 0V.48"/>',
    "key": '<circle cx=".34" cy=".5" r=".12"/><path d="M.46 .5H.8M.7 .5V.62M.8 .5V.6"/>',
    "envelope": '<rect x=".2" y=".3" width=".6" height=".42" rx=".03"/><path d="M.2 .33L.5 .56L.8 .33"/>',
    "card": '<rect x=".18" y=".3" width=".64" height=".42" rx=".05"/><path d="M.18 .44H.82M.26 .6H.42"/>',
    "clock": '<circle cx=".5" cy=".5" r=".28"/><path d="M.5 .34V.5L.62 .58"/>',
    "pulse": '<path d="M.14 .52H.34L.42 .3L.54 .72L.62 .46H.86"/>',
    "chip": '<rect x=".3" y=".3" width=".4" height=".4" rx=".03"/><path d="M.4 .2v.1M.5 .2v.1M.6 .2v.1M.4 .7v.1M.5 .7v.1M.6 .7v.1M.2 .4h.1M.2 .5h.1M.2 .6h.1M.7 .4h.1M.7 .5h.1M.7 .6h.1"/>',
    "sparkle": '<path class="fillable" d="M.5 .18L.57 .43L.82 .5L.57 .57L.5 .82L.43 .57L.18 .5L.43 .43Z"/>',
    "magnifier": '<circle cx=".45" cy=".45" r=".18"/><path d="M.58 .58L.78 .78"/>',
    "bricks": '<path d="M.06 .28H.94M.06 .52H.94M.06 .76H.94M.3 .06V.28M.68 .06V.28M.5 .28V.52M.2 .52V.76M.78 .52V.76M.4 .76V.94"/>',
    "slats": '<path d="M.26 .16V.9M.5 .16V.9M.74 .16V.9M.06 .16H.94"/>',
    "split": '<path d="M.18 .5H.44M.44 .5L.76 .28M.44 .5L.76 .72M.44 .5H.82"/>',
    "code": '<path d="M.4 .3L.24 .5L.4 .7M.6 .3L.76 .5L.6 .7"/>',
    "globe": '<circle cx=".5" cy=".5" r=".3"/><ellipse cx=".5" cy=".5" rx=".13" ry=".3"/><path d="M.2 .5H.8"/>',
    "doc": '<path d="M.3 .18H.6L.72 .3V.82H.3Z"/><path d="M.38 .46H.64M.38 .58H.64M.38 .7H.56"/>',
    "bell": '<path d="M.32 .66V.46a.18 .18 0 0 1 .36 0V.66Z"/><path d="M.26 .66H.74M.46 .76H.54"/>',
    "chart": '<path d="M.22 .8V.52M.4 .8V.36M.58 .8V.58M.76 .8V.26M.14 .8H.86"/>',
    "window": '<path d="M.06 .2H.94"/><circle class="dot" cx=".14" cy=".11" r=".03"/><circle class="dot" cx=".24" cy=".11" r=".03"/><path d="M.16 .4H.6M.16 .56H.8M.16 .72H.5"/>',
    "phone": '<path d="M.38 .1H.62"/><circle cx=".5" cy=".88" r=".05"/>',
    "msg": '<path d="M.2 .3H.8V.62H.46L.32 .76V.62H.2Z"/>',
    "shield": '<path d="M.5 .16L.76 .26V.5C.76 .68 .64 .8 .5 .86C.36 .8 .24 .68 .24 .5V.26Z"/>',
    "box": '<path d="M.2 .36L.5 .22L.8 .36V.68L.5 .82L.2 .68ZM.2 .36L.5 .5L.8 .36M.5 .5V.82"/>',
}


def glyph(name: str) -> str:
    return GLYPHS.get(name, "")


def cloud(cx, cy, z, scale: float = 1.0, inner: str = "") -> str:
    """A cloud floating above the pad: the sign for a service someone else runs."""
    sx, sy = P(cx, cy, z)
    s = scale
    stem = f'<path class="stem" d="M{sx:.1f},{sy + 18 * s:.1f} V{P(cx, cy, 0.14)[1]:.1f}"/>'
    shape = (f'<path class="cl" d="M{sx - 30 * s:.1f},{sy + 18 * s:.1f} a{15 * s:.1f},{15 * s:.1f} 0 0 1 {2 * s:.1f},{-29 * s:.1f} '
             f'a{20 * s:.1f},{20 * s:.1f} 0 0 1 {38 * s:.1f},{-6 * s:.1f} a{16 * s:.1f},{16 * s:.1f} 0 0 1 {20 * s:.1f},{35 * s:.1f}Z"/>')
    art = ""
    if inner:
        size = 34 * s
        art = f'<g class="gl" transform="matrix({size:.1f},0,0,{size:.1f},{sx - size / 2 - 1:.1f},{sy - size / 2 - 3 * s:.1f})">{inner}</g>'
    return stem + shape + art


def person(cx, cy, z, cls: str = "") -> str:
    """A simple standing figure."""
    body = cylinder(cx, cy, z, 0.3, 0.78, ("p " + cls).strip())
    hx, hy = P(cx, cy, z + 1.2)
    return body + f'<circle class="t p head {cls}" cx="{hx:.1f}" cy="{hy:.1f}" r="9.5"/>'


# ---------------------------------------------------------------- object library
# kind -> (shape, glyph, runs-outside-by-default)
KINDS = {
    "service": ("tower", "rack", False), "server": ("tower", "rack", False), "app": ("tower", "rack", False),
    "api": ("tower", "rack", False), "worker": ("cube", "gear", False), "job": ("cube", "gear", False),
    "function": ("cube", "code", False), "scheduler": ("cube", "clock", False),
    "database": ("drums", "", False), "cache": ("drum", "bolt", False), "queue": ("belt", "", False),
    "stream": ("belt", "", False), "storage": ("crate", "slats", False), "files": ("crate", "slats", False),
    "browser": ("screen", "window", False), "web": ("screen", "window", False), "mobile": ("phone", "phone", False),
    "user": ("person", "", False), "people": ("people", "", False), "device": ("cube", "chip", False),
    "gateway": ("wall", "bricks", False), "firewall": ("wall", "bricks", False),
    "loadbalancer": ("slab", "split", False), "search": ("cube", "magnifier", False),
    "analytics": ("cube", "chart", False), "auth": ("cube", "key", False), "secrets": ("cube", "lock", False),
    "ai": ("cube", "sparkle", False), "notification": ("cube", "bell", False), "docs": ("cube", "doc", False),
    "payment": ("cloud", "card", True), "email": ("cloud", "envelope", True), "sms": ("cloud", "msg", True),
    "monitoring": ("cloud", "pulse", True), "cdn": ("cloud", "globe", True), "dns": ("cloud", "globe", True),
    "external": ("cloud", "", True), "saas": ("cloud", "", True), "security": ("cube", "shield", False),
    "package": ("cube", "box", False), "generic": ("cube", "", False),
}
PAD = 1.2          # half-width of the pad every object stands on
HEIGHTS = {"tower": 1.75, "cube": 1.15, "drums": 1.6, "drum": 0.6, "belt": 0.8, "crate": 1.0, "screen": 1.55,
           "phone": 1.4, "person": 1.55, "people": 1.55, "wall": 1.3, "slab": 0.55, "cloud": 2.0}


def shape_of(kind: str, external=None):
    shape, gl, ext = KINDS.get(kind, KINDS["generic"])
    if external is True and shape in ("cube", "tower"):
        shape = "cloud"
    if external is False and shape == "cloud":
        shape = "cube"
    return shape, gl


def draw_object(kind: str, cx: float, cy: float, count: int = 1, external=None, glyph_name: str = "") -> str:
    """The body of a component, standing on z = pad top."""
    shape, gl = shape_of(kind, external)
    gl = glyph_name or gl
    z = 0.12
    g = glyph(gl)
    out = []
    if shape == "tower":
        w, h = 1.25, 1.75
        for k in range(min(max(count, 1), 3) - 1, -1, -1):
            ox, oy = cx - 0.42 * k, cy - 0.42 * k
            out.append(cbox(ox, oy, z, w, w, h))
            if k == 0:
                out.append(on_face("l", ox - w / 2, oy - w / 2, z, w, w, h, glyph("rack")))
                if g and gl != "rack":
                    out.append(on_face("r", ox - w / 2, oy - w / 2, z + h * 0.45, w, w, h * 0.55, g))
    elif shape == "cube":
        w, h = 1.3, 1.15
        out.append(cbox(cx, cy, z, w, w, h))
        if g:
            out.append(on_face("l", cx - w / 2, cy - w / 2, z, w, w, h, g))
    elif shape == "slab":
        w, h = 1.6, 0.5
        out.append(cbox(cx, cy, z, w, w, h))
        if g:
            out.append(on_face("t", cx - w / 2, cy - w / 2, z, w, w, h, g))
    elif shape == "drums":
        for k in range(3):
            out.append(cylinder(cx, cy, z + k * 0.52, 0.74, 0.42))
    elif shape == "drum":
        out.append(cylinder(cx, cy, z, 0.78, 0.55))
        if g:
            out.append(on_face("t", cx - 0.5, cy - 0.5, z, 1.0, 1.0, 0.55, g))
    elif shape == "belt":
        out.append(cbox(cx, cy, z, 2.0, 0.95, 0.3))
        for k in (-0.66, 0.0, 0.66):
            out.append(cbox(cx + k, cy, z + 0.3, 0.42, 0.5, 0.36, "ac"))
    elif shape == "crate":
        w, d, h = 1.6, 1.25, 0.95
        out.append(cbox(cx, cy, z, w, d, h))
        out.append(on_face("l", cx - w / 2, cy - d / 2, z, w, d, h, glyph("slats")))
        out.append(on_face("r", cx - w / 2, cy - d / 2, z, w, d, h, glyph("slats")))
    elif shape == "screen":
        out.append(cbox(cx, cy + 0.1, z, 0.9, 0.6, 0.08))
        out.append(cbox(cx, cy + 0.1, z + 0.08, 0.16, 0.16, 0.36))
        w, d, h = 1.7, 0.14, 1.05
        out.append(box(cx - w / 2, cy + 0.03, z + 0.44, w, d, h, "scr"))
        out.append(on_face("l", cx - w / 2, cy + 0.03, z + 0.44, w, d, h, g))
    elif shape == "phone":
        w, d, h = 0.78, 0.12, 1.3
        out.append(box(cx - w / 2, cy, z, w, d, h, "scr"))
        out.append(on_face("l", cx - w / 2, cy, z, w, d, h, g))
    elif shape == "person":
        out.append(person(cx, cy, z))
    elif shape == "people":
        out.append(person(cx - 0.42, cy - 0.3, z))
        out.append(person(cx + 0.36, cy - 0.1, z))
        out.append(person(cx - 0.05, cy + 0.42, z))
    elif shape == "wall":
        w, d, h = 1.9, 0.4, 1.25
        out.append(cbox(cx, cy, z, w, d, h))
        out.append(on_face("l", cx - w / 2, cy - d / 2, z, w, d, h, glyph("bricks")))
    elif shape == "cloud":
        out.append(cloud(cx, cy, 1.35, 1.0, g))
    return "".join(out)


def pad(cx: float, cy: float, round_pad: bool = False) -> str:
    """The base every object stands on; it is also the click and highlight target."""
    if round_pad:
        return cylinder(cx, cy, 0, PAD * 0.92, 0.12, "pd")
    return cbox(cx, cy, 0, PAD * 2, PAD * 2, 0.12, "pd")


def text(x: float, y: float, content: str, cls: str, anchor: str = "middle") -> str:
    return f'<text class="{cls}" x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}">{escape(content)}</text>'


def wrap(label: str, width: int = 18, lines: int = 2):
    """Break a label into at most `lines` lines of about `width` characters."""
    words, out, cur = label.split(), [], ""
    for word in words:
        if cur and len(cur) + 1 + len(word) > width and len(out) < lines - 1:
            out.append(cur)
            cur = word
        else:
            cur = (cur + " " + word).strip()
    out.append(cur)
    if len(out[-1]) > width + 6:
        out[-1] = out[-1][: width + 5].rstrip() + "…"
    return out
