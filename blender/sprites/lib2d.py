"""lib2d: cut-paper collage sprite toolkit for Blender.

Every sprite is a stack of flat paper pieces (polygons in the XY plane, painter's order).
Pipeline per sprite:
  1. The builder fn(d) pastes pieces with d.add(shape, colour, lift=...). Shapes are scissor-cut:
     straight snips with slightly irregular, faceted edges (d.cut / d.fac / d.leaf / d.rib ...).
  2. render_labels() rasterises all pieces in ONE Cycles pass (emission-only, 1 spp, pixel-centre
     sampling) at ss x the final resolution; each piece's emission encodes its index, giving an
     exact integer label map.
  3. composite() (numpy) turns labels into paper: per-piece tint jitter, layered offset shadows
     (each piece's lift casts a soft shadow down-right onto the sheets below it), a thin light
     sliver on every upper-left cut edge, soft light halos for glowing pieces, ss x box
     downsample for anti-aliasing and an outer soft drop shadow (#3A3560) baked into the canvas.
     No outlines and no paper grain (the game overlays a world-space grain).
  4. Tight trim, colour bleed under transparent pixels, straight-alpha 8-bit PNG, manifest.

Coordinate conventions
  * drawing units: world sprites use 1 unit = 1 tile at PPU=160; fixed-canvas sprites (items,
    UI, FX, app icon) use a canvas spanning [-0.5, 0.5]^2, i.e. 1 unit = canvas size.
  * +Y is up. Light comes from the upper left; shadows fall to the lower right.
"""
import bpy
import math
import os
import sys
import json
import time
import zlib
import random
from contextlib import contextmanager

import numpy as np
import OpenImageIO as oiio
from mathutils.geometry import tessellate_polygon

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER_DIR = os.path.dirname(HERE)
ROOT = os.path.dirname(BLENDER_DIR)
if BLENDER_DIR not in sys.path:
    sys.path.insert(0, BLENDER_DIR)
from palette import PALETTE, PAPER  # noqa: E402  (colour source of truth)

OUT_DIR = os.path.join(ROOT, "game", "Assets", "Resources", "Sprites")
MANIFEST = os.path.join(ROOT, "game", "Assets", "Art", "sprite_manifest.json")
BUILD_DIR = os.path.join(BLENDER_DIR, "_build", "sprites2d")
APP_ICON = os.path.join(ROOT, "game", "Assets", "Art", "AppIcon.png")

PPU = 160          # world sprites: pixels per unit
SS = 2             # supersample factor
PAD = 4            # transparent padding around trimmed sprites (final px)
OUTLINE = "#2E2340"

# 2D-only colours that are not material keys in palette.py
EXTRA = {
    "outline": OUTLINE,
    "white": "#FFFFFF",
    "cloud_mid": "#D9E2F5",
    "cloud_low": "#C3CCEB",
    "mouth": "#7A2E45",
    "tongue": "#FF7C8C",
    "sky_top": "#5FB8F2",
    "sky_bottom": "#BDEBFF",
    "glow_warm": "#FFD27A",
    "ink": "#2E2340",
}


# =====================================================================================
# colour
# =====================================================================================
def _hex(c):
    """palette key | EXTRA key | '#RRGGBB' -> '#RRGGBB'."""
    if isinstance(c, (tuple, list)):
        return "#%02X%02X%02X" % tuple(int(round(max(0, min(1, v)) * 255)) for v in c[:3])
    if c.startswith("#"):
        return c.upper()
    if c in PAPER:
        return PAPER[c].upper()
    if c in PALETTE:
        return PALETTE[c][0].upper()
    if c in EXTRA:
        return EXTRA[c].upper()
    raise KeyError("unknown colour %r" % c)


def rgb(c):
    h = _hex(c).lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _enc(c):
    c = max(0.0, min(1.0, c))
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def _oklab(c):
    r, g, b = (_lin(v) for v in rgb(c))
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = (math.copysign(abs(v) ** (1 / 3), v) for v in (l, m, s))
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def _from_oklab(L, a, b):
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    r = 4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
    g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
    bb = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
    return _hex(tuple(_enc(v) for v in (r, g, bb)))


def _shift(c, dL, hue_to, max_rot, chroma_add, chroma_mul=1.0):
    L, a, b = _oklab(c)
    C = math.hypot(a, b)
    h = math.degrees(math.atan2(b, a))
    if C > 0.02:
        d = (hue_to - h + 180.0) % 360.0 - 180.0
        h += max(-max_rot, min(max_rot, d))
    C = C * chroma_mul
    a, b = C * math.cos(math.radians(h)), C * math.sin(math.radians(h))
    a += chroma_add * math.cos(math.radians(hue_to))
    b += chroma_add * math.sin(math.radians(hue_to))
    return _from_oklab(max(0.0, min(1.0, L + dL)), a, b)


def shade(c, k=1.0):
    """Shadow tone: darker, hue-shifted toward blue/purple."""
    return _shift(c, -0.09 * k, 290.0, 6.0 * k, 0.010 * k, 1.0 - 0.02 * k)


def light(c, k=1.0):
    """Highlight tone: lighter, warmer."""
    return _shift(c, 0.07 * k, 95.0, 5.0 * k, 0.006 * k, 1.0 - 0.05 * k)


def mix(c1, c2, t):
    a, b = rgb(c1), rgb(c2)
    return _hex(tuple(a[i] + (b[i] - a[i]) * t for i in range(3)))


# =====================================================================================
# geometry
# =====================================================================================
RES = PPU * SS      # render pixels per drawing unit (updated per sprite / transform)
TOL = 0.12          # max chord error in render pixels


def nseg(r, sweep=2 * math.pi):
    rp = max(abs(r) * RES, 1e-6)
    if rp < 1.0:
        return max(4, int(8 * sweep / (2 * math.pi)))
    th = 2 * math.acos(max(-1.0, 1.0 - TOL / rp))
    return max(4, int(math.ceil(sweep / th)))


def _area(p):
    s = 0.0
    n = len(p)
    for i in range(n):
        x0, y0 = p[i]
        x1, y1 = p[(i + 1) % n]
        s += x0 * y1 - x1 * y0
    return 0.5 * s


def _clean(p):
    out = []
    for q in p:
        if not out or abs(q[0] - out[-1][0]) > 1e-9 or abs(q[1] - out[-1][1]) > 1e-9:
            out.append((float(q[0]), float(q[1])))
    while len(out) > 1 and abs(out[0][0] - out[-1][0]) < 1e-9 and abs(out[0][1] - out[-1][1]) < 1e-9:
        out.pop()
    return out


def _is_convex(p):
    n = len(p)
    if n < 4:
        return True
    sign = 0
    for i in range(n):
        ax, ay = p[i]
        bx, by = p[(i + 1) % n]
        cx, cy = p[(i + 2) % n]
        cr = (bx - ax) * (cy - by) - (by - ay) * (cx - bx)
        if abs(cr) < 1e-12:
            continue
        s = 1 if cr > 0 else -1
        if sign == 0:
            sign = s
        elif s != sign:
            return False
    return True


def _triangulate(p):
    tris = tessellate_polygon([[(x, y, 0.0) for x, y in p]])
    return [[p[i] for i in t] for t in tris]


def _bbox(p):
    xs = [q[0] for q in p]
    ys = [q[1] for q in p]
    return min(xs), min(ys), max(xs), max(ys)


def _clip_convex(subject, clip):
    """Sutherland-Hodgman: subject (convex or not) clipped by convex CCW polygon."""
    out = subject
    n = len(clip)
    for i in range(n):
        if not out:
            break
        ax, ay = clip[i]
        bx, by = clip[(i + 1) % n]
        ex, ey = bx - ax, by - ay
        inp = out
        out = []
        m = len(inp)
        for j in range(m):
            px, py = inp[j]
            qx, qy = inp[(j + 1) % m]
            sp = ex * (py - ay) - ey * (px - ax)
            sq = ex * (qy - ay) - ey * (qx - ax)
            if sp >= 0:
                out.append((px, py))
                if sq < 0:
                    t = sp / (sp - sq)
                    out.append((px + (qx - px) * t, py + (qy - py) * t))
            elif sq >= 0:
                t = sp / (sp - sq)
                out.append((px + (qx - px) * t, py + (qy - py) * t))
    return out


class Shape:
    """A union of simple polygons (CCW). Overlaps are fine (same colour)."""

    def __init__(self, polys=()):
        self.polys = []
        for p in polys:
            p = _clean(p)
            if len(p) < 3:
                continue
            a = _area(p)
            if abs(a) < 1e-12:
                continue
            if a < 0:
                p = p[::-1]
            self.polys.append(p)
        self._parts = None

    # -- combination --
    def __or__(self, o):
        return Shape(self.polys + o.polys)

    def __and__(self, o):
        return intersect(self, o)

    def convex_parts(self):
        if self._parts is None:
            parts = []
            for p in self.polys:
                if _is_convex(p):
                    parts.append(p)
                else:
                    parts.extend(_triangulate(p))
            self._parts = parts
        return self._parts

    # -- transforms --
    def map(self, f):
        return Shape([[f(x, y) for x, y in p] for p in self.polys])

    def moved(self, dx, dy):
        return self.map(lambda x, y: (x + dx, y + dy))

    def scaled(self, sx, sy=None, ox=0.0, oy=0.0):
        sy = sx if sy is None else sy
        return self.map(lambda x, y: (ox + (x - ox) * sx, oy + (y - oy) * sy))

    def rotated(self, deg, ox=0.0, oy=0.0):
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        return self.map(lambda x, y: (ox + (x - ox) * c - (y - oy) * s, oy + (x - ox) * s + (y - oy) * c))

    def flipped(self, ox=0.0):
        return self.map(lambda x, y: (2 * ox - x, y))

    def sheared(self, kx, oy=0.0):
        return self.map(lambda x, y: (x + kx * (y - oy), y))

    def bounds(self):
        bb = [_bbox(p) for p in self.polys]
        if not bb:
            return (0, 0, 0, 0)
        return (min(b[0] for b in bb), min(b[1] for b in bb), max(b[2] for b in bb), max(b[3] for b in bb))

    def center(self):
        x0, y0, x1, y1 = self.bounds()
        return (0.5 * (x0 + x1), 0.5 * (y0 + y1))

    def empty(self):
        return not self.polys


def intersect(A, B):
    res = []
    bparts = [(q, _bbox(q)) for q in B.convex_parts()]
    for p in A.convex_parts():
        pb = _bbox(p)
        for q, qb in bparts:
            if pb[0] > qb[2] or qb[0] > pb[2] or pb[1] > qb[3] or qb[1] > pb[3]:
                continue
            r = _clip_convex(p, q)
            if len(r) >= 3 and abs(_area(r)) > 1e-10:
                res.append(r)
    return Shape(res)


def outline_of(shape, cx, cy, n=None):
    """Single boundary polygon of a union that is star-shaped about (cx, cy) (ray casting).
    Use it for translucent fills, where overlapping pieces would double-blend."""
    polys = shape.polys
    x0, y0, x1, y1 = shape.bounds()
    R = max(abs(x0 - cx), abs(x1 - cx), abs(y0 - cy), abs(y1 - cy)) * 1.5
    n = n or max(256, nseg(R) * 3)
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        ux, uy = math.cos(a), math.sin(a)
        best = 0.0
        for p in polys:
            m = len(p)
            for j in range(m):
                ax, ay = p[j]
                bx, by = p[(j + 1) % m]
                ex, ey = bx - ax, by - ay
                den = ux * ey - uy * ex
                if abs(den) < 1e-12:
                    continue
                wx, wy = ax - cx, ay - cy
                t = (wx * ey - wy * ex) / den
                u = (wx * uy - wy * ux) / den
                if t > best and -1e-9 <= u <= 1 + 1e-9:
                    best = t
        pts.append((cx + ux * best, cy + uy * best))
    return Shape([pts])


def union(*shapes):
    polys = []
    for s in shapes:
        polys.extend(s.polys)
    return Shape(polys)


# -- primitives ---------------------------------------------------------------------
def poly(pts):
    return Shape([pts])


def rect(x0, y0, x1, y1):
    return Shape([[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]])


def ellipse(cx, cy, rx, ry=None, rot=0.0):
    ry = rx if ry is None else ry
    n = nseg(max(rx, ry))
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        x, y = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + x * c - y * s, cy + x * s + y * c))
    return Shape([pts])


def circle(cx, cy, r):
    return ellipse(cx, cy, r, r)


def egg(cx, cy, rx, ry_top, ry_bot, rot=0.0, p=2.0):
    """Ellipse with different top / bottom radii; p>2 squares it off (superellipse)."""
    n = nseg(max(rx, ry_top, ry_bot))
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        ca, sa = math.cos(a), math.sin(a)
        e = 2.0 / p
        x = rx * math.copysign(abs(ca) ** e, ca)
        y = (ry_top if sa > 0 else ry_bot) * math.copysign(abs(sa) ** e, sa)
        pts.append((cx + x * c - y * s, cy + x * s + y * c))
    return Shape([pts])


def radial(cx, cy, fr, n=None, rot=0.0):
    """Closed shape r = fr(theta) (theta radians)."""
    if n is None:
        n = nseg(max(fr(2 * math.pi * k / 16) for k in range(16)))
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n + math.radians(rot)
        r = fr(a)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return Shape([pts])


def arc_pts(cx, cy, r, a0, a1, ry=None, n=None):
    """Points along an arc, degrees a0 -> a1 (either direction)."""
    ry = r if ry is None else ry
    sweep = math.radians(a1 - a0)
    if n is None:
        n = max(2, nseg(max(r, ry), abs(sweep)))
    return [(cx + r * math.cos(math.radians(a0) + sweep * i / n),
             cy + ry * math.sin(math.radians(a0) + sweep * i / n)) for i in range(n + 1)]


def sector(cx, cy, r, a0, a1, ry=None):
    return Shape([[(cx, cy)] + arc_pts(cx, cy, r, a0, a1, ry)])


def ring(cx, cy, ro, ri, a0=0.0, a1=360.0, ry_scale=1.0):
    """Annulus (or annular arc) as convex quads."""
    n = nseg(ro, math.radians(abs(a1 - a0)))
    polys = []
    for i in range(n):
        t0 = math.radians(a0 + (a1 - a0) * i / n)
        t1 = math.radians(a0 + (a1 - a0) * (i + 1) / n)
        polys.append([(cx + ri * math.cos(t0), cy + ri * ry_scale * math.sin(t0)),
                      (cx + ro * math.cos(t0), cy + ro * ry_scale * math.sin(t0)),
                      (cx + ro * math.cos(t1), cy + ro * ry_scale * math.sin(t1)),
                      (cx + ri * math.cos(t1), cy + ri * ry_scale * math.sin(t1))])
    return Shape(polys)


def roundpoly(pts, r):
    """Polygon with filleted corners. r: scalar or per-vertex list."""
    pts = _clean(pts)
    if _area(pts) < 0:
        pts = pts[::-1]
        if isinstance(r, (list, tuple)):
            r = list(r)[::-1]
    n = len(pts)
    rs = r if isinstance(r, (list, tuple)) else [r] * n
    out = []
    for i in range(n):
        ax, ay = pts[i - 1]
        bx, by = pts[i]
        cx, cy = pts[(i + 1) % n]
        rr = rs[i]
        v1 = (ax - bx, ay - by)
        v2 = (cx - bx, cy - by)
        l1, l2 = math.hypot(*v1), math.hypot(*v2)
        if rr <= 0 or l1 < 1e-9 or l2 < 1e-9:
            out.append((bx, by))
            continue
        u1 = (v1[0] / l1, v1[1] / l1)
        u2 = (v2[0] / l2, v2[1] / l2)
        cosang = max(-1.0, min(1.0, u1[0] * u2[0] + u1[1] * u2[1]))
        ang = math.acos(cosang)
        if ang < 1e-3 or abs(ang - math.pi) < 1e-3:
            out.append((bx, by))
            continue
        t = rr / math.tan(ang / 2)
        tmax = 0.5 * min(l1, l2)
        if t > tmax:
            t = tmax
            rr = t * math.tan(ang / 2)
        p1 = (bx + u1[0] * t, by + u1[1] * t)
        p2 = (bx + u2[0] * t, by + u2[1] * t)
        bis = (u1[0] + u2[0], u1[1] + u2[1])
        bl = math.hypot(*bis)
        bis = (bis[0] / bl, bis[1] / bl)
        dc = rr / math.sin(ang / 2)
        ccx, ccy = bx + bis[0] * dc, by + bis[1] * dc
        a1 = math.atan2(p1[1] - ccy, p1[0] - ccx)
        a2 = math.atan2(p2[1] - ccy, p2[0] - ccx)
        d = a2 - a1
        while d > math.pi:
            d -= 2 * math.pi
        while d < -math.pi:
            d += 2 * math.pi
        k = max(2, nseg(rr, abs(d)))
        for j in range(k + 1):
            a = a1 + d * j / k
            out.append((ccx + rr * math.cos(a), ccy + rr * math.sin(a)))
    return Shape([out])


def rrect(x0, y0, x1, y1, r):
    """Rounded rectangle; r scalar or (bl, br, tr, tl)."""
    rs = list(r) if isinstance(r, (list, tuple)) else [r] * 4
    return roundpoly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], rs)


def catmull(pts, closed=True, alpha=0.5, density=1.0):
    """Centripetal Catmull-Rom through pts -> sampled point list."""
    P = [tuple(p) for p in pts]
    n = len(P)
    if closed:
        segs = [(P[i - 1], P[i], P[(i + 1) % n], P[(i + 2) % n]) for i in range(n)]
    else:
        ext = [(2 * P[0][0] - P[1][0], 2 * P[0][1] - P[1][1])] + P + \
              [(2 * P[-1][0] - P[-2][0], 2 * P[-1][1] - P[-2][1])]
        segs = [(ext[i], ext[i + 1], ext[i + 2], ext[i + 3]) for i in range(n - 1)]
    out = []
    for (p0, p1, p2, p3) in segs:
        def tj(ti, a, b):
            return ti + max(1e-6, math.hypot(b[0] - a[0], b[1] - a[1])) ** alpha
        t0 = 0.0
        t1 = tj(t0, p0, p1)
        t2 = tj(t1, p1, p2)
        t3 = tj(t2, p2, p3)
        L = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        k = max(3, int(L * RES / 4.0 * density))
        for j in range(k):
            t = t1 + (t2 - t1) * j / k

            def lerp(a, b, ta, tb):
                if tb - ta < 1e-9:
                    return a
                return ((tb - t) / (tb - ta) * a[0] + (t - ta) / (tb - ta) * b[0],
                        (tb - t) / (tb - ta) * a[1] + (t - ta) / (tb - ta) * b[1])
            A1 = lerp(p0, p1, t0, t1)
            A2 = lerp(p1, p2, t1, t2)
            A3 = lerp(p2, p3, t2, t3)
            B1 = lerp(A1, A2, t0, t2)
            B2 = lerp(A2, A3, t1, t3)
            out.append(lerp(B1, B2, t1, t2))
    if not closed:
        out.append(P[-1])
    return out


def blob(pts, alpha=0.5):
    return Shape([catmull(pts, True, alpha)])


def bez(p0, p1, p2, p3=None, n=None):
    """Quadratic (3 pts) or cubic (4 pts) bezier -> points."""
    if p3 is None:
        c = [p0, p1, p2]
    else:
        c = [p0, p1, p2, p3]
    L = sum(math.hypot(c[i + 1][0] - c[i][0], c[i + 1][1] - c[i][1]) for i in range(len(c) - 1))
    if n is None:
        n = max(6, int(L * RES / 3.0))
    out = []
    for i in range(n + 1):
        t = i / n
        if p3 is None:
            x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
            y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        else:
            x = (1 - t) ** 3 * p0[0] + 3 * (1 - t) ** 2 * t * p1[0] + 3 * (1 - t) * t * t * p2[0] + t ** 3 * p3[0]
            y = (1 - t) ** 3 * p0[1] + 3 * (1 - t) ** 2 * t * p1[1] + 3 * (1 - t) * t * t * p2[1] + t ** 3 * p3[1]
        out.append((x, y))
    return out


def smooth(pts, closed=False):
    """Catmull-Rom path through pts (open by default) for strokes."""
    return catmull(pts, closed)


def stroke(path, w, w1=None, closed=False, cap=True, wfun=None):
    """Thick polyline as union of convex pieces. w = full width (start), w1 = end width."""
    pts = _clean(path)
    n = len(pts)
    if n == 0:
        return Shape()
    if n == 1:
        return circle(pts[0][0], pts[0][1], w / 2)
    w1 = w if w1 is None else w1
    cum = [0.0]
    for i in range(1, n):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    tot = max(cum[-1], 1e-9)
    if wfun is not None:
        rad = [0.5 * wfun(c / tot) for c in cum]
    else:
        rad = [0.5 * (w + (w1 - w) * c / tot) for c in cum]
    polys = []
    segs = n if closed else n - 1
    normals = []
    for i in range(segs):
        a, b = pts[i], pts[(i + 1) % n]
        ra, rb = rad[i], rad[(i + 1) % n]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        if L < 1e-9:
            normals.append(None)
            continue
        nx, ny = -dy / L, dx / L
        normals.append((nx, ny))
        polys.append([(a[0] + nx * ra, a[1] + ny * ra), (a[0] - nx * ra, a[1] - ny * ra),
                      (b[0] - nx * rb, b[1] - ny * rb), (b[0] + nx * rb, b[1] + ny * rb)])
    joins = range(n) if closed else range(1, n - 1)
    for i in joins:
        nin = normals[i - 1] if i - 1 >= 0 else normals[-1]
        nout = normals[i] if i < len(normals) else None
        if nin is None or nout is None:
            continue
        r = rad[i]
        cr = max(-1.0, min(1.0, nin[0] * nout[0] + nin[1] * nout[1]))
        turn = math.acos(cr)
        if r * RES * turn < 0.25:
            continue
        p = pts[i]
        if turn > 0.35:
            polys.extend(circle(p[0], p[1], r).polys)
        else:
            polys.append([p, (p[0] + nin[0] * r, p[1] + nin[1] * r), (p[0] + nout[0] * r, p[1] + nout[1] * r)])
            polys.append([p, (p[0] - nin[0] * r, p[1] - nin[1] * r), (p[0] - nout[0] * r, p[1] - nout[1] * r)])
    if cap and not closed:
        for i in (0, n - 1):
            if rad[i] * RES > 0.4:
                polys.extend(circle(pts[i][0], pts[i][1], rad[i]).polys)
    return Shape(polys)


def leaf(base, tip, width, bend=0.0, fat=0.5, tip_round=0.0):
    """Leaf / petal from base to tip. bend >0 curves toward the left of the base->tip axis."""
    bx, by = base
    tx, ty = tip
    dx, dy = tx - bx, ty - by
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    hw = width * 0.5 / 0.75  # bezier bulge ~0.75 of control offset

    def P(s, o):
        return (bx + ux * s * L + nx * o, by + uy * s * L + ny * o)
    bnd = bend * L
    t1, t2 = fat * 0.65, 0.35 + fat * 0.6
    left = bez(P(0, 0), P(t1, hw + bnd * 0.6), P(t2, hw * 0.9 + bnd), P(1, tip_round * hw))
    right = bez(P(1, -tip_round * hw), P(t2, -hw * 0.9 + bnd), P(t1, -hw + bnd * 0.6), P(0, 0))
    return Shape([left + right])


def leaf_mid(base, tip, width, bend=0.0, fat=0.5, t0=0.08, t1=0.78):
    """Centre line points of a leaf() for a midrib stroke."""
    bx, by = base
    tx, ty = tip
    dx, dy = tx - bx, ty - by
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    bnd = bend * L
    out = []
    for i in range(17):
        s = t0 + (t1 - t0) * i / 16
        o = bnd * 0.75 * 4 * s * (1 - s) * 0.9
        out.append((bx + ux * s * L + nx * o, by + uy * s * L + ny * o))
    return out


def star(cx, cy, ro, ri, n=5, rot=90.0, r=0.0, ri_r=None):
    pts = []
    for i in range(2 * n):
        a = math.radians(rot + 180.0 * i / n)
        rr = ro if i % 2 == 0 else ri
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    if r <= 0 and not ri_r:
        return poly(pts)
    rs = [r if i % 2 == 0 else (ri_r if ri_r is not None else r * 0.5) for i in range(2 * n)]
    return roundpoly(pts, rs)


def sparkle_shape(cx, cy, r, thin=0.28, rot=0.0, ry=None):
    """4-point sparkle with concave sides."""
    ry = r if ry is None else ry
    pts = []
    k = nseg(r * 0.5, math.pi / 2) + 2
    for q in range(4):
        a0 = math.radians(rot + 90 * q)
        a1 = math.radians(rot + 90 * (q + 1))
        p0 = (math.cos(a0) * (r if q % 2 == 0 else ry), math.sin(a0) * (r if q % 2 == 0 else ry))
        p1 = (math.cos(a1) * (ry if q % 2 == 0 else r), math.sin(a1) * (ry if q % 2 == 0 else r))
        am = 0.5 * (a0 + a1)
        c = (math.cos(am) * r * thin, math.sin(am) * r * thin)
        for i in range(k):
            t = i / k
            x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * c[0] + t * t * p1[0]
            y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * c[1] + t * t * p1[1]
            pts.append((cx + x, cy + y))
    return Shape([pts])


def halfplane(px, py, nx, ny, size=50.0):
    """Big convex quad covering the side of the line through (px,py) that normal (nx,ny) points to."""
    L = math.hypot(nx, ny)
    nx, ny = nx / L, ny / L
    tx, ty = -ny, nx
    return Shape([[(px + tx * size, py + ty * size), (px - tx * size, py - ty * size),
                   (px - tx * size + nx * size, py - ty * size + ny * size),
                   (px + tx * size + nx * size, py + ty * size + ny * size)]])


def above(y):
    return rect(-50, y, 50, 50)


def below(y):
    return rect(-50, -50, 50, y)


def leftof(x):
    return rect(-50, -50, x, 50)


def rightof(x):
    return rect(x, -50, 50, 50)


def rng(name, salt=0):
    return random.Random(zlib.crc32(("%s:%d" % (name, salt)).encode()))



# =====================================================================================
# cut-paper shape helpers (all return point lists or Shapes in drawing units)
# =====================================================================================
def jitter_poly(pts, amp, seed, seg=None, closed=True):
    """Resample a polygon into straight snips of length ~`seg` and jitter the new vertices
    perpendicular to the edge by up to `amp` -> hand-cut, slightly faceted scissor edge.
    Original corners are kept exactly (they are the design)."""
    r = random.Random(seed)
    out = []
    n = len(pts)
    m = n if closed else n - 1
    for i in range(m):
        ax, ay = pts[i]
        bx, by = pts[(i + 1) % n]
        Ld = math.hypot(bx - ax, by - ay)
        k = max(1, int(round(Ld / seg))) if seg else 1
        nx, ny = (-(by - ay) / Ld, (bx - ax) / Ld) if Ld > 1e-9 else (0.0, 0.0)
        for j in range(k):
            t = j / k
            if j:
                t += r.uniform(-0.22, 0.22) / k
            o = 0.0 if j == 0 else r.uniform(-amp, amp)
            out.append((ax + (bx - ax) * t + nx * o, ay + (by - ay) * t + ny * o))
    if not closed:
        out.append(pts[-1])
    return out


def facet_pts(cx, cy, rx, ry, n, seed=0, amp=0.0, rot=0.0):
    """Low-vertex-count ellipse: scissor-snipped round shape (never a perfect circle)."""
    r = random.Random(seed)
    pts = []
    for i in range(n):
        a = 2 * math.pi * (i + r.uniform(-0.16, 0.16)) / n + math.radians(rot)
        k = 1 + r.uniform(-amp, amp)
        pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    return pts


def leaf_pts(base, tip, w, bend=0.0, prof=((0.22, 0.78), (0.52, 1.0), (0.8, 0.62))):
    """Pointed almond leaf base->tip with straight snipped sides. bend > 0 bows it to the left."""
    bx, by = base
    tx, ty = tip
    dx, dy = tx - bx, ty - by
    Ld = math.hypot(dx, dy)
    nx, ny = -dy / Ld, dx / Ld
    left, right = [], []
    for t, o in prof:
        bo = bend * Ld * 4 * t * (1 - t)
        left.append((bx + dx * t + nx * (w * o / 2 + bo), by + dy * t + ny * (w * o / 2 + bo)))
        right.append((bx + dx * t - nx * (w * o / 2 - bo), by + dy * t - ny * (w * o / 2 - bo)))
    return [(bx, by)] + right + [(tx, ty)] + left[::-1]


def ribbon_pts(path, w0, w1=None, tip=False):
    """Tapered band along a polyline as ONE polygon (flat ends; tip=True closes the far end to a point)."""
    w1 = w0 if w1 is None else w1
    n = len(path)
    cum = [0.0]
    for i in range(1, n):
        cum.append(cum[-1] + math.hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]))
    tot = max(cum[-1], 1e-9)
    L, R = [], []
    for i in range(n):
        if i == 0:
            dx, dy = path[1][0] - path[0][0], path[1][1] - path[0][1]
        elif i == n - 1:
            dx, dy = path[-1][0] - path[-2][0], path[-1][1] - path[-2][1]
        else:
            dx, dy = path[i + 1][0] - path[i - 1][0], path[i + 1][1] - path[i - 1][1]
        l = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / l, dx / l
        r = 0.5 * (w0 + (w1 - w0) * cum[i] / tot)
        x, y = path[i]
        if tip and i == n - 1:
            L.append((x, y))
            continue
        L.append((x + nx * r, y + ny * r))
        R.append((x - nx * r, y - ny * r))
    return L + R[::-1]


def zig_pts(p0, p1, n, depth, seed=0, jit=0.25, start_in=True):
    """Pinking-shear edge from p0 to p1 with n teeth poking out to the LEFT of the direction."""
    r = random.Random(seed)
    (ax, ay), (bx, by) = p0, p1
    dx, dy = bx - ax, by - ay
    Ld = math.hypot(dx, dy)
    nx, ny = -dy / Ld, dx / Ld
    out = [p0]
    for i in range(n):
        t = (i + 0.5 + r.uniform(-jit, jit) * 0.5) / n
        h = depth * r.uniform(1 - jit, 1 + jit * 0.5)
        out.append((ax + dx * t + nx * h, ay + dy * t + ny * h))
        if i < n - 1:
            t2 = (i + 1) / n
            out.append((ax + dx * t2, ay + dy * t2))
    out.append(p1)
    return out


def scallop_pts(x0, x1, y, r, seed=0, ky=0.9, var=(0.6, 1.5), n=6):
    """Bumpy (scalloped) top edge from x0 to x1 at height y, faceted arcs, left->right.
    Bump radii are rescaled so the bumps exactly fill [x0, x1]."""
    rnd = random.Random(seed)
    rads = []
    while 2 * sum(rads) < (x1 - x0):
        rads.append(r * rnd.uniform(*var))
    k = (x1 - x0) / (2 * sum(rads))
    rads = [q * k for q in rads]
    pts = []
    x = x0
    for rad in rads:
        for j in range(n + 1):
            if pts and j == 0:
                continue
            a = math.pi - math.pi * j / n
            h = rad * ky * math.sin(a) * (rnd.uniform(0.92, 1.05) if 0 < j < n else 1.0)
            pts.append((x + rad + rad * math.cos(a), y + h))
        x += 2 * rad
    return pts


def star_pts(cx, cy, ro, ri, n=5, rot=90.0):
    pts = []
    for i in range(2 * n):
        a = math.radians(rot + 180.0 * i / n)
        rr = ro if i % 2 == 0 else ri
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def tx_pts(pts, dx=0.0, dy=0.0, rot=0.0, sx=1.0, sy=None):
    sy = sx if sy is None else sy
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return [(dx + (x * sx) * c - (y * sy) * s, dy + (x * sx) * s + (y * sy) * c) for x, y in pts]


# =====================================================================================
# drawing context
# =====================================================================================
LIGHT = (-0.55, 0.835)   # direction toward the light (upper left)
SHADOW = "#3A3560"       # paper drop-shadow colour
SHDIR = (0.8, 0.6)       # shadows fall right / down (image x right, y down)

# piece lifts: how far (final px at PPU 160) a sheet stands above the sheets under it
FLAT, TINY, DET, MID, OBJ = 0.0, 1.2, 2.5, 4.0, 6.0


class Draw:
    """Collects paper pieces in painter's order (later = on top). Every piece is a flat sheet
    with a lift (offset shadow it casts on the sheets below), tint jitter and a lit cut edge."""

    def __init__(self, spec):
        self.spec = spec
        self.ppu = spec["ppu"]
        self.ss = spec["ss"]
        self.lk = spec["lift_k"]
        self.pieces = []          # (Shape in canvas units, attrs)
        self.auras = []           # radial glows
        self._m = [(1.0, 0.0, 0.0, 0.0, 1.0, 0.0)]
        global RES
        RES = self.ppu * self.ss
        self.name = spec["name"]
        key = spec["group"] or self.name
        self.rng = rng(key)
        self._sbase = zlib.crc32(key.encode()) & 0xFFFF
        self._k = 0

    # -- units / transforms --------------------------------------------------------
    @property
    def s(self):
        a, b, c, dd, e, f = self._m[-1]
        return math.sqrt(abs(a * e - b * dd))

    def px(self, n):
        """n final pixels in local units."""
        return n / self.ppu / self.s

    def seed(self):
        self._k += 1
        return self._sbase * 1000 + self._k

    @contextmanager
    def at(self, dx=0.0, dy=0.0, s=1.0, flip=False, rot=0.0, sy=None):
        """Local frame: translate(dx,dy) . rotate(rot deg) . scale(s, sy) . flipX."""
        a, b, c, dd, e, f = self._m[-1]
        cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        sx_ = -s if flip else s
        sy_ = s if sy is None else sy
        la, lb, lc = cr * sx_, -sr * sy_, dx
        ld, le, lf = sr * sx_, cr * sy_, dy
        self._m.append((a * la + b * ld, a * lb + b * le, a * lc + b * lf + c,
                        dd * la + e * ld, dd * lb + e * le, dd * lc + e * lf + f))
        global RES
        RES = self.ppu * self.ss * self.s
        try:
            yield self
        finally:
            self._m.pop()
            RES = self.ppu * self.ss * self.s

    def _txp(self, pts):
        a, b, c, dd, e, f = self._m[-1]
        return [(a * x + b * y + c, dd * x + e * y + f) for x, y in pts]

    def _tx(self, shape):
        if self._m[-1] == (1.0, 0.0, 0.0, 0.0, 1.0, 0.0):
            return shape
        return Shape([self._txp(p) for p in shape.polys])

    # -- pieces -----------------------------------------------------------------------
    def add(self, shape, col, lift=DET, edge=1.0, jit=1.0, a=1.0, recv=1.0, glow=None):
        """Paste a paper piece. lift: shadow offset (px @PPU160) onto what is under it.
        glow=(colour, radius_local_units, alpha) adds a soft light halo around the piece."""
        if shape is None:
            return None
        if isinstance(shape, (list, tuple)):
            shape = poly(shape)
        S = self._tx(shape)
        if S.empty():
            return None
        sc = max(0.35, min(1.0, self.s))
        at = dict(col=_hex(col), lift=lift * self.lk * sc, edge=edge, jit=jit, a=a, recv=recv)
        if glow:
            gc, gr, ga = glow
            at["glow"] = (_hex(gc), gr * self.s, ga)
        self.pieces.append((S, at))
        return len(self.pieces) - 1

    def cut(self, pts, amp=1.3, seg=26, seed=None):
        """Scissor-cut polygon: amp / seg in final px."""
        return poly(jitter_poly(pts, self.px(amp), self.seed() if seed is None else seed, self.px(seg)))

    def fac(self, cx, cy, rx, ry=None, n=None, amp=0.03, rot=0.0, seed=None):
        """Snipped round piece (a polygon with visible facets)."""
        ry = rx if ry is None else ry
        if n is None:
            per = 2 * math.pi * math.sqrt((rx * rx + ry * ry) / 2) * self.ppu * self.s
            n = max(7, min(26, int(per / 15)))
        return poly(facet_pts(cx, cy, rx, ry, n, self.seed() if seed is None else seed, amp, rot))

    def leaf(self, base, tip, w, bend=0.0, amp=0.6, prof=None):
        pts = leaf_pts(base, tip, w, bend) if prof is None else leaf_pts(base, tip, w, bend, prof)
        return poly(jitter_poly(pts, self.px(amp), self.seed(), self.px(30)))

    def rib(self, path, w0, w1=None, tip=False, amp=0.8):
        return poly(jitter_poly(ribbon_pts(path, w0, w1, tip), self.px(amp), self.seed(), self.px(30)))

    def star(self, cx, cy, ro, ri, n=5, rot=90.0, amp=0.5):
        return poly(jitter_poly(star_pts(cx, cy, ro, ri, n, rot), self.px(amp), self.seed(), None))

    def glow(self, cx, cy, r, c, a=0.5, ry=None, kind="aura", power=1.6, **_):
        (x, y), = self._txp([(cx, cy)])
        self.auras.append(dict(x=x, y=y, r=r * self.s, ry=(r if ry is None else ry) * self.s, col=_hex(c), a=a,
                               power=power, kind=kind))

    # -- compatibility with the old flat-vector API (unconverted modules still build) ---
    def fill(self, shape, c, a=1.0, line=None, lc=None, kind="solid"):
        self.add(shape, c, lift=FLAT if kind != "line" else 0.0, a=a)

    def tone(self, shape, c, *args, **kw):
        self.add(shape, c, lift=TINY)
        return self._tx(shape)

    def line(self, path, w=None, c="ink", w1=None, kind="line", closed=False, cap=True, wfun=None):
        w = self.px(3) if w is None else w
        self.add(stroke(path, w, w1, closed, cap, wfun), c, lift=FLAT)

    def band(self, *a, **k):
        pass

    def dot(self, x, y, r, c="white", a=1.0, kind="solid"):
        self.add(circle(x, y, r), c, lift=FLAT, a=a)

    def glint(self, x, y, r, c="white", kind="over", rot=0.0, thin=0.3):
        self.add(sparkle_shape(x, y, r, thin, rot), c, lift=FLAT)

    def vgrad(self, x0, y0, x1, y1, c_top, c_bot, kind="bg", steps=24):
        self.add(rect(x0, y0, x1, y1), mix(c_top, c_bot, 0.5), lift=FLAT, edge=0, jit=0)

    def spec_dots(self, x, y, r, c="white"):
        self.dot(x, y, r, c)


# =====================================================================================
# sprite registry
# =====================================================================================
SPRITES = {}
ORDER = []

# osh: outer drop shadow (offset px, blur px, alpha) at the sprite's own PPU
KINDS = {
    "world": dict(ppu=PPU, ss=4, fixed=None, lift_k=1.0, osh=(10.5, 3.6, 0.38), sliver=1.1),
    "deco":  dict(ppu=PPU, ss=4, fixed=None, lift_k=0.55, osh=(3.0, 2.0, 0.12), sliver=0.8),
    "soft":  dict(ppu=PPU, ss=3, fixed=None, lift_k=1.4, osh=None, sliver=1.2),
    "icon":  dict(ppu=256, ss=3, fixed=256, lift_k=1.9, osh=(8.0, 3.6, 0.36), sliver=1.6),
    "fx":    dict(ppu=128, ss=4, fixed=128, lift_k=1.2, osh=None, sliver=1.2),
    "app":   dict(ppu=1024, ss=2, fixed=1024, lift_k=4.0, osh=None, sliver=3.0),
}


def sprite(name, cat, kind="world", pivot="base", canvas=None, group=None, out=None, osh="kind", ss=None,
           **_legacy):
    """Register a sprite builder fn(d: Draw).

    pivot: 'base' -> drawing origin (0,0) is the ground contact point
           'center' -> [0.5,0.5] of the final canvas
           'top' -> canvas top edge is y=0 and x-centred on 0, pivot [0.5,1.0]
    canvas: explicit (x0,y0,x1,y1) in drawing units for world sprites (no trim)
    group: sprites sharing a group share one trimmed canvas (e.g. body + blink)
    osh: 'kind' (default for the kind) | None (no outer shadow) | float (alpha scale) | (off, blur, alpha)
    """
    k = KINDS[kind]
    if osh == "kind":
        o = k["osh"]
    elif osh is None:
        o = None
    elif isinstance(osh, (int, float)):
        o = (k["osh"][0], k["osh"][1], k["osh"][2] * osh) if k["osh"] else None
    else:
        o = tuple(osh)

    def deco(fn):
        SPRITES[name] = dict(name=name, fn=fn, cat=cat, kind=kind, ppu=k["ppu"], ss=ss or k["ss"], fixed=k["fixed"],
                             lift_k=k["lift_k"], osh=o, sliver=k["sliver"], pivot=pivot, canvas=canvas, group=group,
                             out=out)
        if name not in ORDER:
            ORDER.append(name)
        return fn
    return deco


# =====================================================================================
# Blender: label rasteriser (one Cycles pass, piece index encoded in emission)
# =====================================================================================
_MATS = {}


def _setup_scene(samples=24):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    cy.device = "CPU"
    cy.samples = samples
    cy.use_adaptive_sampling = False
    cy.use_denoising = False
    cy.seed = 7
    cy.max_bounces = 0
    cy.transparent_max_bounces = 256
    for attr, val in (("pixel_filter_type", "BOX"), ("filter_width", 1.0)):
        try:
            setattr(cy, attr, val)
        except Exception:
            pass
    sc.render.film_transparent = True
    sc.render.resolution_percentage = 100
    sc.render.dither_intensity = 0.0
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.render.image_settings.file_format = "OPEN_EXR"
    sc.render.image_settings.color_depth = "32"
    sc.render.image_settings.color_mode = "RGBA"
    if sc.world is None:
        sc.world = bpy.data.worlds.new("W")
    sc.world.color = (0, 0, 0)
    return sc


def _mat(color, alpha=1.0):
    """Flat emission material (used by the contact sheet labels)."""
    key = (color, round(alpha, 4))
    m = _MATS.get(key)
    if m is not None and m.name in bpy.data.materials:
        return m
    m = bpy.data.materials.new("m_%s_%d" % (color.lstrip("#"), int(alpha * 1000)))
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = (*rgb(color), 1.0)
    em.inputs[1].default_value = 1.0
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs[0])
    _MATS[key] = m
    return m


def _label_mat():
    m = _MATS.get("__label__")
    if m is not None and m.name in bpy.data.materials:
        return m
    m = bpy.data.materials.new("m_label")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "Col"
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[1].default_value = 1.0
    nt.links.new(at.outputs["Color"], em.inputs[0])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs[0])
    _MATS["__label__"] = m
    return m


def _clear_scene():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for me in list(bpy.data.meshes):
        bpy.data.meshes.remove(me)
    for cam in list(bpy.data.cameras):
        bpy.data.cameras.remove(cam)


def render_labels(pieces, X0, Y0, Wf, Hf, ppu, ss, tag="sprite"):
    """Rasterise pieces at ss x the final resolution -> int32 label map (rows top->bottom);
    0 = empty, i+1 = piece i. Sampling is at pixel centres, so labels are exact."""
    _clear_scene()
    sc = _setup_scene(1)
    cy = sc.cycles
    cy.transparent_max_bounces = 0
    try:
        cy.pixel_filter_type = "BOX"
        cy.filter_width = 0.01
    except Exception:
        pass
    verts, faces, cols = [], [], []
    for i, (S, _) in enumerate(pieces):
        z = i * 0.001
        lab = i + 1
        c = (float(lab % 256) / 255.0, float((lab // 256) % 256) / 255.0, float(lab // 65536) / 255.0, 1.0)
        for p in S.convex_parts():
            b = len(verts)
            verts.extend((x, y, z) for x, y in p)
            faces.append(list(range(b, b + len(p))))
            cols.append((c, len(p)))
    me = bpy.data.meshes.new("pieces")
    me.from_pydata(verts, [], faces)
    ca = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    flat = []
    for c, n in cols:
        flat.extend(c * n)
    ca.data.foreach_set("color", flat)
    me.materials.append(_label_mat())
    ob = bpy.data.objects.new("pieces", me)
    sc.collection.objects.link(ob)
    W, H = Wf * ss, Hf * ss
    sc.render.resolution_x = W
    sc.render.resolution_y = H
    cam = bpy.data.cameras.new("cam")
    cam.type = "ORTHO"
    cam.ortho_scale = max(Wf, Hf) / ppu
    cam.sensor_fit = "AUTO"
    cam.clip_start = 0.1
    cam.clip_end = 500.0
    co = bpy.data.objects.new("cam", cam)
    co.location = ((X0 + Wf / 2) / ppu, (Y0 + Hf / 2) / ppu, 100.0)
    sc.collection.objects.link(co)
    sc.camera = co
    os.makedirs(BUILD_DIR, exist_ok=True)
    path = os.path.join(BUILD_DIR, "_labels_%s.exr" % tag)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    inp = oiio.ImageInput.open(path)
    px = np.array(inp.read_image("float"), dtype=np.float32)
    inp.close()
    a = px[..., 3] > 0.5
    lab = (np.round(px[..., 0] * 255).astype(np.int32) + 256 * np.round(px[..., 1] * 255).astype(np.int32)
           + 65536 * np.round(px[..., 2] * 255).astype(np.int32))
    lab[~a] = 0
    return lab


# =====================================================================================
# numpy image helpers
# =====================================================================================
def shift(a, dy, dx, fill=0):
    """out[r, c] = a[r - dy, c - dx] (content moves down by dy rows, right by dx cols)."""
    dy, dx = int(round(dy)), int(round(dx))
    out = np.full_like(a, fill)
    h, w = a.shape[:2]
    ys0, ys1 = max(0, dy), min(h, h + dy)
    xs0, xs1 = max(0, dx), min(w, w + dx)
    if ys1 > ys0 and xs1 > xs0:
        out[ys0:ys1, xs0:xs1] = a[ys0 - dy:ys1 - dy, xs0 - dx:xs1 - dx]
    return out


def box_blur(a, r, axis=None):
    """Box blur radius r (pixels), separable via cumulative sums, zero outside."""
    r = int(r)
    if r <= 0:
        return a
    out = a.astype(np.float32)
    for ax in ((0, 1) if axis is None else (axis,)):
        pad = [(r + 1, r) if i == ax else (0, 0) for i in range(out.ndim)]
        c = np.cumsum(np.pad(out, pad, mode="constant"), axis=ax, dtype=np.float64)
        n = out.shape[ax]
        hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=ax)
        lo = np.take(c, np.arange(0, n), axis=ax)
        out = ((hi - lo) / (2 * r + 1)).astype(np.float32)
    return out


def blur(a, r, passes=3):
    """~Gaussian blur with sigma ~ r/sqrt(3)*... (repeated box)."""
    if r <= 0.3:
        return a.astype(np.float32)
    rr = max(1, int(round(r / math.sqrt(passes))))
    for _ in range(passes):
        a = box_blur(a, rr)
    return a


def over(top, bot):
    """Premultiplied alpha 'over'."""
    return top + bot * (1.0 - top[..., 3:4])


def downsample(img, f):
    if f == 1:
        return img
    H, W = img.shape[:2]
    if img.ndim == 2:
        return img.reshape(H // f, f, W // f, f).mean(axis=(1, 3))
    return img.reshape(H // f, f, W // f, f, img.shape[2]).mean(axis=(1, 3))


# =====================================================================================
# paper compositor
# =====================================================================================
SH_STRENGTH = 0.42      # interior layer shadows
SLIVER = 0.24           # cut-edge highlight strength


def composite(d, lab, spec, X0, Y0, Wf, Hf, lab_under=None):
    """Label map -> premultiplied RGBA at final resolution (Hf x Wf)."""
    ss = spec["ss"]
    pieces = d.pieces
    n = len(pieces)
    R = random.Random(zlib.crc32(("jit:" + (spec["group"] or spec["name"])).encode()))
    cols = np.zeros((n + 1, 3), np.float32)
    lifts = np.zeros(n + 1, np.int32)
    edges = np.zeros(n + 1, np.float32)
    alphas = np.zeros(n + 1, np.float32)
    recvs = np.zeros(n + 1, np.float32)
    for i, (_, at) in enumerate(pieces):
        c = np.array(rgb(at["col"]), np.float32)
        j = at["jit"]
        g = 1.0 + R.uniform(-0.04, 0.04) * j
        tint = np.array([R.uniform(-0.014, 0.014) for _ in range(3)], np.float32) * j
        cols[i + 1] = np.clip(c * g + tint, 0, 1)
        lifts[i + 1] = int(round(at["lift"] * ss))
        edges[i + 1] = at["edge"]
        alphas[i + 1] = at["a"]
        recvs[i + 1] = at["recv"]
    D = lab
    img = cols[D]
    # layered shadows: every lift level casts an offset, softened shadow onto lower sheets
    Lmap = lifts[D]
    shadow = np.zeros(D.shape, np.float32)
    paper = D > 0
    for off in sorted(set(int(v) for v in lifts[1:] if v > 0)):
        Dl = np.where(Lmap == off, D, 0)
        if not Dl.any():
            continue
        cast = (shift(Dl, off * SHDIR[1], off * SHDIR[0]) > D) & paper
        if not cast.any():
            continue
        cast = blur(cast.astype(np.float32), max(1.0, off * 0.5), 2)
        np.maximum(shadow, cast * SH_STRENGTH, out=shadow)
    shadow *= recvs[D]
    shc = np.array(rgb(SHADOW), np.float32)
    shf = 1.0 - shadow[..., None] * (1.0 - shc)[None, None, :] * 1.2
    img = img * shf
    # cut edges catch the light: thin bright sliver on the upper-left edge of every piece
    w = max(1, int(round(spec["sliver"] * ss)))
    ul = shift(D, w, w)
    edge = ((D > ul) & paper).astype(np.float32) * edges[D]
    img = img + (1.0 - img) * edge[..., None] * SLIVER
    alpha = alphas[D]
    if lab_under is not None:
        tr = (alpha < 1.0) & (lab_under > 0)
        if tr.any():
            a3 = alpha[..., None]
            mixed = cols[lab_under] * shf * (1.0 - a3) + img * a3
            img = np.where(tr[..., None], mixed, img)
            alpha = np.where(tr, 1.0, alpha).astype(np.float32)
    body = np.dstack([img * alpha[..., None], alpha]).astype(np.float32)
    body = downsample(body, ss)
    out = body
    # soft light halos (behind the paper, over the drop shadow) and 'over' glows
    under = np.zeros_like(body)
    top = np.zeros_like(body)
    ys = (Y0 + Hf - 0.5 - np.arange(Hf, dtype=np.float32)) / spec["ppu"]
    xs = (X0 + 0.5 + np.arange(Wf, dtype=np.float32)) / spec["ppu"]
    gx, gy = np.meshgrid(xs, ys)
    for g in d.auras:
        dd = np.sqrt(((gx - g["x"]) / max(g["r"], 1e-6)) ** 2 + ((gy - g["y"]) / max(g["ry"], 1e-6)) ** 2)
        ga = g["a"] * np.clip(1.0 - dd, 0, 1) ** g["power"]
        layer = np.dstack([np.array(rgb(g["col"]), np.float32)[None, None, :] * ga[..., None], ga])
        if g["kind"] == "over":
            top = over(layer, top)
        else:
            under = over(layer, under)
    groups = {}
    for i, (_, at) in enumerate(pieces):
        if at.get("glow"):
            groups.setdefault(at["glow"], []).append(i + 1)
    for (gc, gr, ga), ids in groups.items():
        m = downsample(np.isin(D, ids).astype(np.float32), ss)
        rpx = gr * spec["ppu"]
        gm = np.clip(blur(m, rpx * 0.55, 3) * 1.7, 0, 1) * ga
        layer = np.dstack([np.array(rgb(gc), np.float32)[None, None, :] * gm[..., None], gm])
        under = over(layer, under)
    if spec["osh"]:
        off, br, sa = spec["osh"]
        A = shift(out[..., 3], off * SHDIR[1], off * SHDIR[0])
        sh = blur(A, br, 3) * sa
        shl = np.dstack([shc[None, None, :] * sh[..., None], sh])
        under = over(under, shl)
    out = over(out, under)
    if d.auras and any(g["kind"] == "over" for g in d.auras):
        out = over(top, out)
    return out


def _pieces_bounds(d):
    xs0, ys0, xs1, ys1 = [], [], [], []
    for S, at in d.pieces:
        b = S.bounds()
        g = at.get("glow")
        m = g[1] * 1.2 if g else 0.0
        xs0.append(b[0] - m); ys0.append(b[1] - m); xs1.append(b[2] + m); ys1.append(b[3] + m)
    for g in d.auras:
        xs0.append(g["x"] - g["r"]); xs1.append(g["x"] + g["r"])
        ys0.append(g["y"] - g["ry"]); ys1.append(g["y"] + g["ry"])
    return min(xs0), min(ys0), max(xs1), max(ys1)


def render_sprite(spec):
    """Run the builder, rasterise and composite. Returns dict(img=final-res premult, X0, Y0, spec)."""
    d = Draw(spec)
    spec["fn"](d)
    if not d.pieces:
        raise RuntimeError("sprite %s drew nothing" % spec["name"])
    ppu = spec["ppu"]
    if spec["fixed"]:
        Wf = Hf = spec["fixed"]
        X0 = -Wf // 2
        Y0 = -Hf // 2
    elif spec["canvas"]:
        cx0, cy0, cx1, cy1 = spec["canvas"]
        X0, Y0 = int(math.floor(cx0 * ppu)), int(math.floor(cy0 * ppu))
        Wf, Hf = int(math.ceil(cx1 * ppu)) - X0, int(math.ceil(cy1 * ppu)) - Y0
    else:
        bx0, by0, bx1, by1 = _pieces_bounds(d)
        o = spec["osh"]
        m = PAD + 3 + (int(math.ceil(o[0] + o[1] * 2.2)) if o else 0)
        X0 = int(math.floor(bx0 * ppu)) - m
        Y0 = int(math.floor(by0 * ppu)) - m
        Wf = int(math.ceil(bx1 * ppu)) + m - X0
        Hf = int(math.ceil(by1 * ppu)) + m - Y0
        if spec["pivot"] == "top":   # crop exactly at y=0, x symmetric about 0
            half = max(-X0, X0 + Wf)
            X0, Wf = -half, 2 * half
            Hf = -Y0
    lab = render_labels(d.pieces, X0, Y0, Wf, Hf, ppu, spec["ss"], spec["name"])
    # translucent pieces (a < 1) tint the paper under them: label the opaque sheets separately
    lab_under = None
    keep = [i for i, (_, at) in enumerate(d.pieces) if at["a"] >= 1.0]
    if 0 < len(keep) < len(d.pieces):
        lu = render_labels([d.pieces[i] for i in keep], X0, Y0, Wf, Hf, ppu, spec["ss"], spec["name"] + "_u")
        remap = np.zeros(len(keep) + 1, np.int32)
        remap[1:] = np.array(keep, np.int32) + 1
        lab_under = remap[lu]
    img = composite(d, lab, spec, X0, Y0, Wf, Hf, lab_under)
    return dict(img=img, X0=X0, Y0=Y0, spec=spec)


# =====================================================================================
# output
# =====================================================================================
def _bleed(rgbs, a, iters=6):
    known = a > 0
    col = rgbs * known[..., None]
    w = known.astype(np.float32)
    for _ in range(iters):
        if known.all():
            break
        cs = np.zeros_like(col)
        ws = np.zeros_like(w)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                cs += np.roll(np.roll(col * w[..., None], dy, 0), dx, 1)
                ws += np.roll(np.roll(w, dy, 0), dx, 1)
        new = (~known) & (ws > 0)
        col[new] = cs[new] / ws[new][:, None]
        w[new] = 1.0
        known = known | new
    return col


def write_png(path, img_premult, bleed_col=None):
    """img: HxWx4 premultiplied float (display space). Writes straight-alpha RGBA8 whose
    transparent pixels carry the neighbouring edge colour (no dark fringes when filtered)."""
    a = np.clip(img_premult[..., 3], 0, 1)
    a8 = np.round(a * 255.0)
    rgbs = img_premult[..., :3] / np.maximum(a, 1e-6)[..., None]
    rgbs = np.clip(rgbs, 0, 1)
    a = a8 / 255.0
    rgbs = _bleed(rgbs, a)
    if bleed_col is not None:
        far = (a <= 0) & (rgbs.sum(-1) == 0)
        rgbs[far] = rgb(bleed_col)
    out = np.dstack([np.round(rgbs * 255.0), a8]).astype(np.uint8)
    _atomic_write(path, out, 4, unassoc=True)


def write_png_opaque(path, img):
    out = np.round(np.clip(img[..., :3], 0, 1) * 255.0).astype(np.uint8)
    _atomic_write(path, out, 3)


def _atomic_write(path, out, nch, unassoc=False):
    """Write via a dot-prefixed temp file (Unity ignores it) and rename into place."""
    d = os.path.dirname(path)
    os.makedirs(d, exist_ok=True)
    tmp = os.path.join(d, "." + os.path.basename(path)[:-4] + ".tmp.png")
    spec = oiio.ImageSpec(out.shape[1], out.shape[0], nch, "uint8")
    if unassoc:
        spec.attribute("oiio:UnassociatedAlpha", 1)
    o = oiio.ImageOutput.create(tmp)
    o.open(tmp, spec)
    o.write_image(np.ascontiguousarray(out))
    o.close()
    os.replace(tmp, path)


def alpha_bbox(img, thr=0.5 / 255):
    a = img[..., 3]
    ys, xs = np.nonzero(a > thr)
    if len(xs) == 0:
        return 0, 0, img.shape[1], img.shape[0]
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1   # x0, ytop0, x1, ytop1


def finalize(results, manifest):
    """Crop (shared box for a group), write PNGs and manifest entries."""
    boxes = []
    for r in results:
        img, spec = r["img"], r["spec"]
        H, W = img.shape[:2]
        if spec["fixed"] or spec["canvas"] or spec["pivot"] == "top":
            if spec["pivot"] == "top":
                x0, yt0, x1, yt1 = alpha_bbox(img)
                cxp = -r["X0"]
                half = max(cxp - x0, x1 - cxp) + PAD
                bx0, bx1 = -half, half
                by1 = r["Y0"] + H                      # top (== 0)
                by0 = r["Y0"] + (H - yt1) - PAD
            else:
                bx0, by0, bx1, by1 = r["X0"], r["Y0"], r["X0"] + W, r["Y0"] + H
        else:
            x0, yt0, x1, yt1 = alpha_bbox(img)
            bx0 = r["X0"] + x0 - PAD
            bx1 = r["X0"] + x1 + PAD
            by0 = r["Y0"] + (H - yt1) - PAD
            by1 = r["Y0"] + (H - yt0) + PAD
        boxes.append((bx0, by0, bx1, by1))
    if len(results) > 1:
        u = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
        boxes = [u] * len(results)
    written = []
    for r, (bx0, by0, bx1, by1) in zip(results, boxes):
        img, spec = r["img"], r["spec"]
        H, W = img.shape[:2]
        cw, ch = int(bx1 - bx0), int(by1 - by0)
        canvas = np.zeros((ch, cw, 4), np.float32)
        sx0 = int(bx0 - r["X0"])
        sy0 = int((r["Y0"] + H) - by1)
        ix0, iy0 = max(0, sx0), max(0, sy0)
        ix1, iy1 = min(W, sx0 + cw), min(H, sy0 + ch)
        if ix1 > ix0 and iy1 > iy0:
            canvas[iy0 - sy0:iy1 - sy0, ix0 - sx0:ix1 - sx0] = img[iy0:iy1, ix0:ix1]
        name = spec["name"]
        if spec["kind"] == "app":
            write_png_opaque(spec["out"] or APP_ICON, canvas)
            written.append(name)
            continue
        path = spec["out"] or os.path.join(OUT_DIR, name + ".png")
        write_png(path, canvas, bleed_col=SHADOW if spec["osh"] else "#FFFFFF")
        piv = spec["pivot"]
        if spec["fixed"]:
            pv = [0.5, 0.5]
        elif piv == "top":
            pv = [0.5, 1.0]
        else:   # 'base' and 'center' both pivot on the drawing origin (the canvas carries a shadow)
            px_, py_ = (0.0, 0.0) if piv in ("base", "center") else piv
            pv = [(px_ * spec["ppu"] - bx0) / cw, (py_ * spec["ppu"] - by0) / ch]
        manifest["sprites"][name] = {"w": cw, "h": ch, "pivot": [round(float(pv[0]), 5), round(float(pv[1]), 5)],
                                     "ppu": spec["ppu"]}
        written.append(name)
    return written


def load_manifest():
    if os.path.exists(MANIFEST):
        with open(MANIFEST) as f:
            m = json.load(f)
        m.setdefault("sprites", {})
        m["ppu"] = PPU
        return m
    return {"ppu": PPU, "sprites": {}}


def save_manifest(m):
    """Atomic write (Unity may import while the build runs)."""
    m = {"ppu": PPU, "sprites": {k: m["sprites"][k] for k in sorted(m["sprites"])}}
    os.makedirs(os.path.dirname(MANIFEST), exist_ok=True)
    tmp = os.path.join(os.path.dirname(MANIFEST), ".sprite_manifest.tmp")
    with open(tmp, "w") as f:
        json.dump(m, f, indent=1)
        f.write("\n")
    os.replace(tmp, MANIFEST)
