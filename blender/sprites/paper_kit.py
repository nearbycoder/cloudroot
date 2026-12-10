"""Shared cut-paper builders used across the sprite modules.

Everything takes a Draw `d` and works in the caller's local units. Pieces are pasted with
d.add(shape, colour, lift=...); shapes come from d.cut / d.fac / d.leaf / d.rib / d.star.
Shape language: angular, faceted, pinked and stepped for the world; rounder for characters.
"""
import math
import random
from lib2d import (poly, rect, Shape, intersect, halfplane, jitter_poly, facet_pts, leaf_pts, ribbon_pts,
                   zig_pts, scallop_pts, star_pts, tx_pts, FLAT, TINY, DET, MID, OBJ)


def R(seed):
    return random.Random(seed)


# ------------------------------------------------------------------------------------
# rocks: silhouette + distinct flat facets (each its own sheet, creases catch the light)
# ------------------------------------------------------------------------------------
def facet_rock(d, sil, facets, base_col, lift=OBJ, amp=1.0):
    """sil: outline points. facets: [(pts, colour)] pasted flat on top (clipped to the silhouette)."""
    S = d.cut(sil, amp=amp, seg=34)
    d.add(S, base_col, lift=lift)
    for pts, col in facets:
        d.add(intersect(d.cut(pts, amp=amp * 0.7, seg=40), S), col, lift=FLAT)
    return S


def chip(d, cx, cy, r, col, rot=0.0, n=3, col2=None, lift=DET, stretch=1.0):
    """Angular ore chip: triangle / quad with a darker half facet."""
    pts = []
    rr = R(int(cx * 1000 + cy * 77 + r * 999))
    for k in range(n):
        a = math.radians(rot + 360.0 * k / n + rr.uniform(-14, 14))
        rad = r * rr.uniform(0.82, 1.12)
        pts.append((cx + rad * math.cos(a) * stretch, cy + rad * math.sin(a)))
    d.add(d.cut(pts, amp=0.3, seg=80), col, lift=lift)
    if col2:
        d.add(poly([pts[0], pts[1], (cx, cy)]) if n == 3 else poly([pts[0], pts[1], pts[2], (cx, cy)]), col2,
              lift=FLAT, edge=0.4)
    return pts


# ------------------------------------------------------------------------------------
# crystals: sharp shards with a lit left face and a dark right face
# ------------------------------------------------------------------------------------
def shard(d, x, y, w, h, ang, c_mid, c_dark, c_lite, lift=OBJ, tip=0.7, glow=None, slit=True):
    a = math.radians(ang)

    def T(px, py):
        return (x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a))
    full = [T(-w, 0), T(-w, h * tip), T(0, h), T(w, h * (tip - 0.04)), T(w, 0)]
    S = d.cut(full, amp=0.4, seg=60)
    d.add(S, c_mid, lift=lift, glow=glow)
    d.add(poly([T(0.08 * w, h * 0.98), T(w, h * (tip - 0.04)), T(w, 0), T(0.12 * w, 0)]), c_dark, lift=FLAT, edge=0.5)
    if slit:
        d.add(poly([T(-w * 0.7, h * 0.16), T(-w * 0.7, h * 0.64), T(-w * 0.28, h * 0.8), T(-w * 0.36, h * 0.2)]), c_lite,
              lift=FLAT, edge=0)
    return S


# ------------------------------------------------------------------------------------
# fire: pointed flame tongues, layered hot to cool
# ------------------------------------------------------------------------------------
def flame_pts(x, y, w, h, lean=0.0, k=3, seed=0):
    """Zig-zag flame: k tongues across the base, tallest in the middle."""
    rr = R(seed)
    pts = [(x - w, y)]
    for i in range(k):
        t0 = (i + 0.5) / k
        hh = h * (0.55 + 0.45 * math.sin(math.pi * t0)) * rr.uniform(0.85, 1.05)
        pts.append((x - w + 2 * w * t0 + lean * hh / h, y + hh))
        if i < k - 1:
            pts.append((x - w + 2 * w * (i + 1) / k, y + h * 0.36 * rr.uniform(0.7, 1.1)))
    pts.append((x + w, y))
    return pts


def fire(d, x, y, s=1.0, glow=None, lift=DET):
    d.add(d.cut(flame_pts(x, y, 0.28 * s, 0.46 * s, 0.0, 3, 1), amp=0.3, seg=80), "fire2", lift=lift, glow=glow)
    d.add(d.cut(flame_pts(x + 0.01 * s, y, 0.18 * s, 0.3 * s, 0.02 * s, 2, 2), amp=0.3, seg=80), "fire1", lift=TINY)
    d.add(d.cut(flame_pts(x + 0.01 * s, y, 0.08 * s, 0.14 * s, 0.0, 1, 3), amp=0.2, seg=80), "fire3", lift=TINY)


# ------------------------------------------------------------------------------------
# wood
# ------------------------------------------------------------------------------------
def log_end(d, x, y, r, bark="bark", face="plank3", ring="plank1", lift=DET):
    d.add(d.fac(x, y, r, r, n=9, amp=0.05), bark, lift=lift)
    d.add(d.fac(x - r * 0.08, y + r * 0.06, r * 0.74, r * 0.74, n=8, amp=0.05), face, lift=FLAT)
    d.add(d.fac(x - r * 0.08, y + r * 0.06, r * 0.36, r * 0.36, n=7, amp=0.06), ring, lift=FLAT, edge=0)


def plank(d, x0, y0, x1, y1, col="plank1", col2="plank2", lift=DET, grain=True, amp=0.8):
    """Cardboard plank: a rectangle with a darker lower strip (its thickness)."""
    S = d.cut([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], amp=amp, seg=40)
    d.add(S, col, lift=lift)
    th = (y1 - y0) * 0.28
    d.add(intersect(S, rect(x0 - 1, y0 - 1, x1 + 1, y0 + th)), col2, lift=FLAT, edge=0)
    return S


# ------------------------------------------------------------------------------------
# scalloped paper strips (clouds, puffs, cap edges)
# ------------------------------------------------------------------------------------
def scallop_strip(d, x0, x1, y, r, bottom, seed, var=(0.6, 1.5), ky=0.9, drop=0.7):
    """Scalloped strip with a flat bottom; the bumps sink toward both ends (rounded ends)."""
    top = scallop_pts(x0, x1, y, r, seed, ky, var)
    dh = (y - bottom) * drop
    w = x1 - x0
    top = [(x, yy - dh * (1 - math.sin(math.pi * min(1, max(0, (x - x0) / w)))) ** 1.6) for x, yy in top]
    pts = [(x0, bottom)] + top + [(x1, bottom)]
    return d.cut(pts, amp=0.5, seg=60)


def puff(d, cx, cy, rx, ry, bumps, seed, bump=0.22):
    """Closed scalloped puff: an ellipse whose rim is a ring of faceted bumps."""
    rr = R(seed)
    pts = []
    for i in range(bumps):
        a0 = 2 * math.pi * i / bumps
        a1 = 2 * math.pi * (i + 1) / bumps
        k = rr.uniform(0.85, 1.12)
        for j in range(5):
            t = j / 5
            a = a0 + (a1 - a0) * t
            bulge = 1.0 + bump * math.sin(math.pi * t) * k
            pts.append((cx + rx * bulge * math.cos(a), cy + ry * bulge * math.sin(a)))
    return poly(pts)


# ------------------------------------------------------------------------------------
# leaves
# ------------------------------------------------------------------------------------
def big_leaf(d, base, tip, w, col, rib_col, lift=OBJ, bend=0.0, glow=None):
    """Pointed paper leaf with a pale midrib slit."""
    d.add(d.leaf(base, tip, w, bend=bend, amp=0.7), col, lift=lift, glow=glow)
    m0 = (base[0] + (tip[0] - base[0]) * 0.12, base[1] + (tip[1] - base[1]) * 0.12)
    m1 = (base[0] + (tip[0] - base[0]) * 0.78, base[1] + (tip[1] - base[1]) * 0.78)
    d.add(d.leaf(m0, m1, max(0.018, w * 0.07), bend=bend * 0.5, amp=0.2), rib_col, lift=FLAT, edge=0)


def fan(cx, cy, w, h, n, inner=0.62, seed=0, jit=0.08):
    """Half-star fan (spiky clump) sitting on y=cy: alternating outer / inner radii."""
    rr = R(seed)
    pts = [(cx - w, cy)]
    for k in range(1, 2 * n):
        a = math.pi - math.pi * k / (2 * n)
        rad = (1.0 if k % 2 else inner) * rr.uniform(1 - jit, 1 + jit * 0.5)
        pts.append((cx + w * rad * math.cos(a), cy + h * rad * math.sin(a)))
    pts.append((cx + w, cy))
    return pts


def spiky(cx, w, h, n, seed=0, valley=0.55, lean=0.12, y=0.0, jit=0.12):
    """Clump with a zig-zag crown of n upward spikes following a dome profile (tips lean outward)."""
    rr = R(seed)
    pts = [(cx - w, y)]
    for i in range(2 * n + 1):
        t = i / (2 * n)
        u = -0.92 + 1.84 * t                       # -1..1 across the clump
        dome = math.sqrt(max(0.0, 1 - u * u)) ** 0.8
        x = cx + w * u
        if i % 2 == 1:   # tip
            hh = h * (0.35 + 0.65 * dome) * rr.uniform(1 - jit, 1 + jit * 0.4)
            pts.append((x + lean * w * u, y + hh))
        else:            # valley
            hh = h * (0.35 + 0.65 * dome) * valley * rr.uniform(1 - jit, 1 + jit)
            pts.append((x, y + hh * (0.5 if i in (0, 2 * n) else 1.0)))
    pts.append((cx + w, y))
    return pts


def berry(d, x, y, r, col="berry", lift=DET):
    d.add(d.fac(x, y, r, r, n=7, amp=0.06), col, lift=lift)
    d.add(d.fac(x - r * 0.35, y + r * 0.35, r * 0.28, r * 0.28, n=5), "white", lift=FLAT, edge=0)


def petal_flower(d, x, y, r, petal, centre="sun", n=5, rot=90.0, lift=DET, shape="star"):
    """Star or petal cut-out flower."""
    if shape == "star":
        d.add(d.star(x, y, r, r * 0.48, n, rot), petal, lift=lift)
    else:
        pts = []
        for k in range(n):
            a = math.radians(rot + 360.0 * k / n)
            a2 = math.radians(rot + 360.0 * (k + 0.5) / n)
            pts += [(x + r * 0.42 * math.cos(a2 - math.pi / n * 0.9), y + r * 0.42 * math.sin(a2 - math.pi / n * 0.9)),
                    (x + r * 0.95 * math.cos(a - 0.28), y + r * 0.95 * math.sin(a - 0.28)),
                    (x + r * math.cos(a), y + r * math.sin(a)),
                    (x + r * 0.95 * math.cos(a + 0.28), y + r * 0.95 * math.sin(a + 0.28))]
        d.add(d.cut(pts, amp=0.3, seg=80), petal, lift=lift)
    d.add(d.fac(x, y, r * 0.32, r * 0.32, n=7), centre, lift=TINY)


# ------------------------------------------------------------------------------------
# stepped / pinked edges
# ------------------------------------------------------------------------------------
def zig_band(x0, x1, y, h, n, depth, seed=0, down=True):
    """Horizontal band [x0,x1] x [y, y+h] whose lower edge is pinked (teeth pointing down)."""
    teeth = zig_pts((x1, y), (x0, y), n, depth, seed, 0.15)   # right->left: left side of dir is DOWN
    return [(x0, y + h), (x1, y + h)] + teeth


def ground_tuft(d, x, w, h, n, col, seed, lift=TINY):
    """Small pinking-shear grass strip standing on y=0."""
    rr = R(seed)
    pts = [(x - w, 0.0)]
    for i in range(n):
        t = (i + 0.5) / n
        pts.append((x - w + 2 * w * t, h * rr.uniform(0.7, 1.15)))
        pts.append((x - w + 2 * w * (i + 1) / n, h * 0.12))
    pts[-1] = (x + w, 0.0)
    d.add(d.cut(pts, amp=0.2, seg=80), col, lift=lift)
