"""lib2d: flat 2D cartoon sprite toolkit for Blender.

Sprites are built from flat 2D shapes (polygons in the XY plane, painter's order by Z),
rendered with Cycles as a pure rasteriser: emission-only materials whose emission value is
the *sRGB* palette value itself, written to float EXR and read back with OpenImageIO. That
way every colour comes out as the exact hex and anti-aliased edges / translucent layers blend
in display (sRGB) space, exactly like a vector illustration tool.

Post-process (numpy, inside Blender): silhouette outline by soft disk dilation of the solid
alpha, 2x supersample box-downsample, tight trim, colour bleed under transparent pixels,
straight-alpha 8-bit PNG via OpenImageIO, manifest update.

Coordinate conventions
  * drawing units: world sprites use 1 unit = 1 tile at PPU=160; fixed-canvas sprites (items,
    UI, FX, app icon) use a canvas spanning [-0.5, 0.5]^2, i.e. 1 unit = canvas size.
  * +Y is up. Light comes from the upper left; shadows fall on the lower right.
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
from palette import PALETTE  # noqa: E402  (colour source of truth)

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
# drawing context
# =====================================================================================
LIGHT = (-0.55, 0.835)   # direction toward the light (upper left, mostly from above)


class Op:
    __slots__ = ("polys", "color", "alpha", "kind", "vcols")

    def __init__(self, polys, color, alpha, kind, vcols=None):
        self.polys, self.color, self.alpha, self.kind, self.vcols = polys, color, alpha, kind, vcols


class Draw:
    """Collects ops in painter's order. kinds: solid | line | aura | over | bg."""

    def __init__(self, spec):
        self.spec = spec
        self.ppu = spec["ppu"]
        self.ops = []
        self._m = [(1.0, 0.0, 0.0, 0.0, 1.0, 0.0)]   # affine (a, b, c, d, e, f): x' = a x + b y + c
        global RES
        RES = self.ppu * SS
        self.lw = spec["line_px"] / self.ppu         # inner line width (canvas units)
        self.name = spec["name"]
        self.rng = rng(self.name)

    # -- units / transforms --
    @property
    def s(self):
        a, b, c, dd, e, f = self._m[-1]
        return math.sqrt(abs(a * e - b * dd))

    def px(self, n):
        """n final pixels in local units."""
        return n / self.ppu / self.s

    @contextmanager
    def at(self, dx=0.0, dy=0.0, s=1.0, flip=False, rot=0.0, sy=None):
        """Local frame: translate(dx,dy) . rotate(rot deg) . scale(s, sy) . flipX."""
        a, b, c, dd, e, f = self._m[-1]
        cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        sx_ = -s if flip else s
        sy_ = s if sy is None else sy
        # local matrix L = [[cr*sx, -sr*sy, dx], [sr*sx, cr*sy, dy]]
        la, lb, lc = cr * sx_, -sr * sy_, dx
        ld, le, lf = sr * sx_, cr * sy_, dy
        self._m.append((a * la + b * ld, a * lb + b * le, a * lc + b * lf + c,
                        dd * la + e * ld, dd * lb + e * le, dd * lc + e * lf + f))
        global RES
        RES = self.ppu * SS * self.s
        try:
            yield self
        finally:
            self._m.pop()
            RES = self.ppu * SS * self.s

    def _txp(self, pts):
        a, b, c, dd, e, f = self._m[-1]
        return [(a * x + b * y + c, dd * x + e * y + f) for x, y in pts]

    def _tx(self, shape):
        if self._m[-1] == (1.0, 0.0, 0.0, 0.0, 1.0, 0.0):
            return shape
        return Shape([self._txp(p) for p in shape.polys])

    # -- basic ops --
    def _push(self, shape_c, c, a, kind, vcols=None):
        if shape_c.empty():
            return
        self.ops.append(Op(shape_c.polys, None if c is None else _hex(c), a, kind, vcols))

    def _bandc(self, sc, w, c, kind):
        global RES
        old = RES
        RES = self.ppu * SS
        polys = []
        for p in sc.polys:
            polys.extend(stroke(p, 2 * w, closed=True).polys)
        RES = old
        self._push(Shape(polys), c, 1.0, kind)

    def band(self, shape, w=None, c=OUTLINE, kind="line"):
        """Outline band around shape (drawn below it). w in canvas units."""
        self._bandc(self._tx(shape), self.lw if w is None else w, c, kind)

    def _lw(self, line):
        return self.lw * (line if (isinstance(line, (int, float)) and line is not True) else 1.0)

    def fill(self, shape, c, a=1.0, line=None, lc=OUTLINE, kind="solid"):
        sc = self._tx(shape)
        if line:
            self._bandc(sc, self._lw(line), lc, kind="line")
        self._push(sc, c, a, kind)

    def tone(self, shape, c, sh=None, hl=None, line=None, lc=OUTLINE, shc=None, hlc=None,
             kind="solid", ldir=None):
        """Three-tone flat shading: shadow rim lower-right, highlight rim upper-left.
        sh / hl are rim thicknesses in local units; the light direction is in canvas space."""
        x0, y0, x1, y1 = shape.bounds()
        size = min(x1 - x0, y1 - y0)
        sh = 0.16 * size if sh is None else sh
        hl = 0.45 * sh if hl is None else hl
        sh *= self.s
        hl *= self.s
        base = _hex(c)
        shc = shade(base) if shc is None else _hex(shc)
        hlc = light(base) if hlc is None else _hex(hlc)
        lx, ly = ldir or LIGHT
        L = math.hypot(lx, ly)
        lx, ly = lx / L, ly / L
        S = self._tx(shape)
        if line:
            self._bandc(S, self._lw(line), lc, kind="line")
        if sh > 0:
            self._push(S, shc, 1.0, kind)
            lit = S & S.moved(lx * sh, ly * sh)
        else:
            lit = S
        if hl > 0:
            self._push(lit, hlc, 1.0, kind)
            mid = lit & S.moved(-lx * hl, -ly * hl)
            self._push(mid, base, 1.0, kind)
        else:
            self._push(lit, base, 1.0, kind)
        return S

    def line(self, path, w=None, c=OUTLINE, w1=None, kind="line", closed=False, cap=True, wfun=None):
        """Stroke in local units (w defaults to the inner line width)."""
        w = self.px(self.spec["line_px"]) if w is None else w
        self._push(self._tx(stroke(path, w, w1, closed, cap, wfun)), c, 1.0, kind)

    def dot(self, x, y, r, c="white", a=1.0, kind="solid"):
        self._push(self._tx(circle(x, y, r)), c, a, kind)

    def glint(self, x, y, r, c="white", kind="over", rot=0.0, thin=0.3):
        self._push(self._tx(sparkle_shape(x, y, r, thin, rot)), c, 1.0, kind)

    def glow(self, cx, cy, r, c, a=0.5, ry=None, kind="aura", power=1.6, n_rings=14):
        """Radial alpha gradient disc (vertex colours)."""
        ry = r if ry is None else ry
        n = max(24, nseg(max(r, ry) * self.s) // 2)
        col = rgb(c)
        polys, vcols = [], []
        for k in range(n_rings):
            t0, t1 = k / n_rings, (k + 1) / n_rings
            a0 = a * (1 - t0) ** power
            a1 = a * (1 - t1) ** power
            for i in range(n):
                th0 = 2 * math.pi * i / n
                th1 = 2 * math.pi * (i + 1) / n
                if k == 0:
                    polys.append([(cx, cy), (cx + r * t1 * math.cos(th0), cy + ry * t1 * math.sin(th0)),
                                  (cx + r * t1 * math.cos(th1), cy + ry * t1 * math.sin(th1))])
                    vcols.append([(*col, a0), (*col, a1), (*col, a1)])
                else:
                    polys.append([(cx + r * t0 * math.cos(th0), cy + ry * t0 * math.sin(th0)),
                                  (cx + r * t1 * math.cos(th0), cy + ry * t1 * math.sin(th0)),
                                  (cx + r * t1 * math.cos(th1), cy + ry * t1 * math.sin(th1)),
                                  (cx + r * t0 * math.cos(th1), cy + ry * t0 * math.sin(th1))])
                    vcols.append([(*col, a0), (*col, a1), (*col, a1), (*col, a0)])
        self.ops.append(Op([self._txp(p) for p in polys], None, 1.0, kind, vcols))

    def vgrad(self, x0, y0, x1, y1, c_top, c_bot, kind="bg", steps=24):
        ct, cb = rgb(c_top), rgb(c_bot)
        polys, vcols = [], []
        for i in range(steps):
            ya = y0 + (y1 - y0) * i / steps
            yb = y0 + (y1 - y0) * (i + 1) / steps
            ta, tb = i / steps, (i + 1) / steps
            ca = tuple(cb[j] + (ct[j] - cb[j]) * ta for j in range(3))
            cbb = tuple(cb[j] + (ct[j] - cb[j]) * tb for j in range(3))
            polys.append([(x0, ya), (x1, ya), (x1, yb), (x0, yb)])
            vcols.append([(*ca, 1.0), (*ca, 1.0), (*cbb, 1.0), (*cbb, 1.0)])
        self.ops.append(Op([self._txp(p) for p in polys], None, 1.0, kind, vcols))

    def spec_dots(self, x, y, r, c="white"):
        """Standard glossy specular: big dot + small dot."""
        self.dot(x, y, r, c)
        self.dot(x + r * 1.5, y - r * 1.2, r * 0.45, c)


# =====================================================================================
# sprite registry
# =====================================================================================
SPRITES = {}
ORDER = []

KINDS = {
    #          ppu   outline line  fixed canvas(px)
    "world":  (PPU,  6,      3,    None),
    "deco":   (PPU,  4,      2,    None),
    "soft":   (PPU,  0,      3,    None),     # clouds: no outline
    "icon":   (256,  10,     5,    256),
    "fx":     (128,  0,      3,    128),
    "app":    (1024, 34,     14,   1024),
}


def sprite(name, cat, kind="world", pivot="base", outline=None, ocol=OUTLINE, line=None,
           canvas=None, group=None, out=None):
    """Register a sprite builder fn(d: Draw).

    pivot: 'base' -> drawing origin (0,0) is the ground contact point
           'center' -> [0.5,0.5] of the final canvas
           'top' -> canvas top edge is y=0 and x-centred on 0, pivot [0.5,1.0]
    canvas: explicit (x0,y0,x1,y1) in drawing units for world sprites (no trim)
    group: sprites sharing a group share one trimmed canvas (e.g. body + blink)
    """
    ppu, ol, lp, fixed = KINDS[kind]

    def deco(fn):
        SPRITES[name] = dict(name=name, fn=fn, cat=cat, kind=kind, ppu=ppu,
                             outline=ol if outline is None else outline, ocol=ocol,
                             line_px=lp if line is None else line, fixed=fixed, pivot=pivot,
                             canvas=canvas, group=group, out=out)
        ORDER.append(name)
        return fn
    return deco


# =====================================================================================
# Blender scene / render
# =====================================================================================
_MATS = {}


def _setup_scene():
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    cy.device = "CPU"
    cy.samples = 24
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
    try:
        sc.render.filter_size = 1.0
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


def _mat(color, alpha):
    key = (color, round(alpha, 4))
    m = _MATS.get(key)
    if m is not None and m.name in bpy.data.materials:
        return m
    m = bpy.data.materials.new("m_%s_%d" % (color.lstrip("#"), int(alpha * 1000)))
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    c = rgb(color)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = (*c, 1.0)
    em.inputs[1].default_value = 1.0
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if alpha < 0.9999:
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mx = nt.nodes.new("ShaderNodeMixShader")
        mx.inputs[0].default_value = alpha
        nt.links.new(tr.outputs[0], mx.inputs[1])
        nt.links.new(em.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs[0])
    else:
        nt.links.new(em.outputs[0], out.inputs[0])
    _MATS[key] = m
    return m


def _vcol_mat():
    key = ("__vcol__", 1.0)
    m = _MATS.get(key)
    if m is not None and m.name in bpy.data.materials:
        return m
    m = bpy.data.materials.new("m_vcol")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "Col"
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[1].default_value = 1.0
    nt.links.new(at.outputs["Color"], em.inputs[0])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(at.outputs["Alpha"], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(mx.outputs[0], out.inputs[0])
    _MATS[key] = m
    return m


def _clear_scene():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for me in list(bpy.data.meshes):
        bpy.data.meshes.remove(me)
    for cam in list(bpy.data.cameras):
        bpy.data.cameras.remove(cam)


def _build_objects(ops):
    sc = bpy.context.scene
    objs = {k: [] for k in ("solid", "line", "aura", "over", "bg")}
    for i, op in enumerate(ops):
        z = i * 0.0015
        verts, faces = [], []
        for p in op.polys:
            b = len(verts)
            verts.extend((x, y, z) for x, y in p)
            faces.append(list(range(b, b + len(p))))
        me = bpy.data.meshes.new("op%d" % i)
        me.from_pydata(verts, [], faces)
        if op.vcols is not None:
            ca = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
            flat = []
            for vc in op.vcols:
                for c in vc:
                    flat.extend(c)
            ca.data.foreach_set("color", flat)
            me.materials.append(_vcol_mat())
        else:
            me.materials.append(_mat(op.color, op.alpha))
        ob = bpy.data.objects.new("op%d" % i, me)
        sc.collection.objects.link(ob)
        objs[op.kind].append(ob)
    return objs


def _ops_bounds(ops):
    xs0, ys0, xs1, ys1 = [], [], [], []
    for op in ops:
        for p in op.polys:
            b = _bbox(p)
            xs0.append(b[0]); ys0.append(b[1]); xs1.append(b[2]); ys1.append(b[3])
    return min(xs0), min(ys0), max(xs1), max(ys1)


def _render_pass(sc, objs_all, visible, W, H, tag, opaque=False):
    vis = set(id(o) for o in visible)
    for o in objs_all:
        o.hide_render = id(o) not in vis
    path = os.path.join(BUILD_DIR, "_pass_%s.exr" % tag)
    sc.render.filepath = path
    saved = []
    if opaque:   # coverage mask: every visible object rendered as opaque white
        wm = _mat("#FFFFFF", 1.0)
        for o in visible:
            saved.append((o, o.data.materials[0]))
            o.data.materials[0] = wm
    bpy.ops.render.render(write_still=True)
    for o, m in saved:
        o.data.materials[0] = m
    inp = oiio.ImageInput.open(path)
    px = np.array(inp.read_image("float"), dtype=np.float32)
    inp.close()
    if px.shape[2] == 3:
        px = np.concatenate([px, np.ones(px.shape[:2] + (1,), np.float32)], 2)
    return px[:, :, :4]


def dilate(a, R):
    """Soft disk dilation of a float alpha mask, radius R (pixels). Large radii are split
    into several passes (disk + disk = disk) to keep the offset count small."""
    if R <= 0:
        return a.copy()
    if R > 14:
        k = int(math.ceil(R / 12.0))
        out = a
        for _ in range(k):
            out = _dilate1(out, R / k)
        return out
    return _dilate1(a, R)


def _dilate1(a, R):
    Ri = int(math.ceil(R + 0.5))
    H, W = a.shape
    pad = np.zeros((H + 2 * Ri, W + 2 * Ri), np.float32)
    pad[Ri:Ri + H, Ri:Ri + W] = a
    out = a.copy()
    for dy in range(-Ri, Ri + 1):
        for dx in range(-Ri, Ri + 1):
            if dx == 0 and dy == 0:
                continue
            w = R + 0.5 - math.hypot(dx, dy)
            if w <= 0:
                continue
            sl = pad[Ri + dy:Ri + dy + H, Ri + dx:Ri + dx + W]
            if w >= 1:
                np.maximum(out, sl, out=out)
            else:
                np.maximum(out, sl * w, out=out)
    return out


def over(top, bot):
    """Premultiplied alpha 'over'."""
    return top + bot * (1.0 - top[..., 3:4])


def downsample(img, f):
    if f == 1:
        return img
    H, W, C = img.shape
    return img.reshape(H // f, f, W // f, f, C).mean(axis=(1, 3))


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
    """img: HxWx4 premultiplied float (display space). Writes straight-alpha RGBA8."""
    a = np.clip(img_premult[..., 3], 0, 1)
    a8 = np.round(a * 255.0)
    rgbs = img_premult[..., :3] / np.maximum(a, 1e-6)[..., None]
    rgbs = np.clip(rgbs, 0, 1)
    a = a8 / 255.0
    rgbs = _bleed(rgbs, a)
    if bleed_col is not None:
        rem = a <= 0
        # pixels never reached by the bleed: use a constant
        far = rem & (rgbs.sum(-1) == 0)
        rgbs[far] = rgb(bleed_col)
    out = np.dstack([np.round(rgbs * 255.0), a8]).astype(np.uint8)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    spec = oiio.ImageSpec(out.shape[1], out.shape[0], 4, "uint8")
    spec.attribute("oiio:UnassociatedAlpha", 1)
    o = oiio.ImageOutput.create(path)
    o.open(path, spec)
    o.write_image(out)
    o.close()


def write_png_opaque(path, img):
    out = np.round(np.clip(img[..., :3], 0, 1) * 255.0).astype(np.uint8)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    spec = oiio.ImageSpec(out.shape[1], out.shape[0], 3, "uint8")
    o = oiio.ImageOutput.create(path)
    o.open(path, spec)
    o.write_image(out)
    o.close()


def render_sprite(spec):
    """Run the builder and render. Returns dict(img=final-res premult, X0, Y0 (final px of
    the image's bottom-left corner in drawing space), spec)."""
    _clear_scene()
    sc = _setup_scene()
    d = Draw(spec)
    spec["fn"](d)
    ops = d.ops
    if not ops:
        raise RuntimeError("sprite %s drew nothing" % spec["name"])
    ppu = spec["ppu"]
    olpx = spec["outline"]
    if spec["fixed"]:
        Wf = Hf = spec["fixed"]
        X0 = -Wf // 2
        Y0 = -Hf // 2
    elif spec["canvas"]:
        cx0, cy0, cx1, cy1 = spec["canvas"]
        X0, Y0 = int(math.floor(cx0 * ppu)), int(math.floor(cy0 * ppu))
        Wf, Hf = int(math.ceil(cx1 * ppu)) - X0, int(math.ceil(cy1 * ppu)) - Y0
    else:
        bx0, by0, bx1, by1 = _ops_bounds(ops)
        m = olpx + PAD + 3
        X0 = int(math.floor(bx0 * ppu)) - m
        Y0 = int(math.floor(by0 * ppu)) - m
        Wf = int(math.ceil(bx1 * ppu)) + m - X0
        Hf = int(math.ceil(by1 * ppu)) + m - Y0
        if spec["pivot"] == "top":   # crop exactly at y=0, x symmetric about 0
            half = max(-X0, X0 + Wf)
            X0, Wf = -half, 2 * half
            Hf = -Y0
    W, H = Wf * SS, Hf * SS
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

    objs = _build_objects(ops)
    every = [o for k in objs for o in objs[k]]
    have = {k: bool(v) for k, v in objs.items()}

    full = _render_pass(sc, every, objs["solid"] + objs["line"], W, H, "full") \
        if (have["solid"] or have["line"]) else np.zeros((H, W, 4), np.float32)
    translucent = any(op.kind == "solid" and (op.alpha < 0.9999 or op.vcols is not None) for op in ops)
    fa = full[..., 3]
    if translucent:
        sil = _render_pass(sc, every, objs["solid"], W, H, "sil", opaque=True)[..., 3]
        mfull = _render_pass(sc, every, objs["solid"] + objs["line"], W, H, "mfull", opaque=True)[..., 3] \
            if have["line"] else sil
        balpha = fa * sil / np.maximum(mfull, 1e-6)
    else:
        sil = _render_pass(sc, every, objs["solid"], W, H, "sil")[..., 3] if have["line"] else fa
        balpha = sil
    straight = full[..., :3] / np.maximum(fa, 1e-6)[..., None]
    body = np.dstack([straight * balpha[..., None], balpha])
    if olpx > 0:
        oa = dilate(sil, olpx * SS) * (1.0 - sil)     # outline ring outside the silhouette
        oc = np.array(rgb(spec["ocol"]), np.float32)
        ol = np.dstack([oc[None, None, :] * oa[..., None], oa])
        img = body + ol
    else:
        img = body
    if have["over"]:
        img = over(_render_pass(sc, every, objs["over"], W, H, "over"), img)
    if have["aura"]:
        img = over(img, _render_pass(sc, every, objs["aura"], W, H, "aura"))
    if have["bg"]:
        img = over(img, _render_pass(sc, every, objs["bg"], W, H, "bg"))
    img = downsample(img, SS)
    return dict(img=img, X0=X0, Y0=Y0, spec=spec)


def alpha_bbox(img, thr=0.5 / 255):
    a = img[..., 3]
    ys, xs = np.nonzero(a > thr)
    if len(xs) == 0:
        return 0, 0, img.shape[1], img.shape[0]
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1   # x0, ytop0, x1, ytop1


def finalize(results, manifest):
    """Crop (shared box for a group), write PNGs and manifest entries."""
    # union crop in drawing-pixel space: x in [X0, X0+W), y measured upward
    boxes = []
    for r in results:
        img, spec = r["img"], r["spec"]
        H, W = img.shape[:2]
        if spec["fixed"] or spec["canvas"] or spec["pivot"] == "top":
            if spec["pivot"] == "top":
                x0, yt0, x1, yt1 = alpha_bbox(img)
                # keep symmetric about x=0 and the top edge at y=0
                cxp = -r["X0"]
                half = max(cxp - x0, x1 - cxp) + PAD
                bx0 = -half
                bx1 = half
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
        # source rect in image coords (rows from top)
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
        write_png(path, canvas, bleed_col=spec["ocol"] if spec["outline"] > 0 else "white")
        piv = spec["pivot"]
        if piv == "center" or spec["fixed"]:
            pv = [0.5, 0.5]
        elif piv == "top":
            pv = [0.5, 1.0]
        else:
            px_, py_ = (0.0, 0.0) if piv == "base" else piv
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
    m = {"ppu": PPU, "sprites": {k: m["sprites"][k] for k in sorted(m["sprites"])}}
    os.makedirs(os.path.dirname(MANIFEST), exist_ok=True)
    with open(MANIFEST, "w") as f:
        json.dump(m, f, indent=1)
        f.write("\n")
