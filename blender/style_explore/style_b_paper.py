"""Style B - "Cut-paper collage".

No dark outlines. Every object is a stack of paper pieces with slightly irregular, faceted
scissor-cut edges; each layer drops a small offset shadow onto whatever is under it (depth from
the painter's order), cut edges catch a sliver of light, every sheet has its own fibre grain.
Geometric, deliberately asymmetric silhouettes: stepped/tiered forms, zigzag (pinking-shear)
grass, scalloped clouds, faceted rocks and crystals.

Run: Blender -b --factory-startup -P style_b_paper.py
"""
import math
import os
import sys
import random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import core as C  # noqa: E402
from core import poly, rect, circle, ellipse, stroke, intersect  # noqa: E402
import lib2d as L  # noqa: E402

P = dict(
    sky="#8CCFE6", sky2="#B5E2EE",
    cloud="#FFFDF6", cloud2="#F1E6F4", cloud3="#DCCDEB",
    grass="#47A85A", grass2="#68BE5C", grass3="#2F8A4C", grass_deco="#2A7A44",
    path="#E2A967", path2="#C98A4E",
    clay="#D2693C", clay2="#A84C34", plum="#5E3A5A", plum2="#43294A",
    bark="#8C5A3A", bark2="#6B4029",
    leaf1="#2E7D4B", leaf2="#3F9B4F", leaf3="#7FC45E", leaf4="#B4DB6A",
    pine1="#16695F", pine2="#21886F", snow="#FFFFFF", snow2="#D8E7F2",
    rock1="#9D9CAB", rock2="#7C7A8E", rock3="#C5C4CF", rock4="#5E5C70",
    rust="#EE7B34", rust2="#C3542A",
    ice1="#7FD3F0", ice2="#46A9DC", ice3="#E3F7FF",
    brick1="#D9643C", brick2="#BB4E33", brick3="#E98557", stoneb="#CFC6B8", stoneb2="#ABA196",
    mouth="#3B2340", fire1="#FFB33B", fire2="#FF6B3D", fire3="#FFE36E",
    sprig="#FBEBC8", sprig2="#EDCF9E", sprout="#6CC24A", sprout2="#3F9B4F", eye="#3B2340", blush="#FF9AA6",
    wisp1="#C6F1F6", wisp2="#8FDDEA", wisp3="#FFFFFF",
    gold="#F7C23A", gold2="#E0962A", gold3="#FFE58A",
    berry="#E8404F", flower_a="#FF7E6B", flower_b="#FFD447", flower_c="#FFFFFF",
    frost="#EEF6FB", frost2="#D3E5F1", frostgrass="#BFD8EA",
)
DET, OBJ, ISL = 3.0, 6.0, 12.0     # drop-shadow offsets (final px) for details, objects, island


def rr(seed):
    return random.Random(seed)


def cut(pts, seed, amp=0.012, seg=0.16):
    """Scissor cut: polygon resampled into short straight snips with tiny angle changes."""
    return poly(C.jitter_poly(pts, amp, seed, seg))


def cutf(cx, cy, rx, ry, n, seed, amp=0.04, rot=0.0):
    return C.facet_ellipse(cx, cy, rx, ry, n, seed, amp, rot)


def leafp(base, tip, w, seed=0):
    """Pointed almond leaf with faceted (snipped) sides."""
    bx, by = base
    tx, ty = tip
    dx, dy = tx - bx, ty - by
    Ld = math.hypot(dx, dy)
    nx, ny = -dy / Ld, dx / Ld
    pts = [(bx, by)]
    for t, o in ((0.25, 0.8), (0.55, 1.0), (0.8, 0.6)):
        pts.append((bx + dx * t + nx * w * o / 2, by + dy * t + ny * w * o / 2))
    pts.append((tx, ty))
    for t, o in ((0.8, 0.6), (0.55, 1.0), (0.25, 0.8)):
        pts.append((bx + dx * t - nx * w * o / 2, by + dy * t - ny * w * o / 2))
    return cut(pts, seed, 0.006, 0.5)


def zig_strip(x0, x1, y, h, n, seed, amp=0.0):
    r = rr(seed)
    pts = [(x0, y)]
    for i in range(n):
        xa = x0 + (x1 - x0) * (i + 0.5) / n
        pts.append((xa, y + h * r.uniform(0.75, 1.15)))
        pts.append((x0 + (x1 - x0) * (i + 1) / n, y + h * 0.15))
    pts.append((x1, y))
    return poly(pts)


def scallop(x0, x1, y, r_, seed, bottom=None):
    """Scalloped (bumpy) top edge strip, flat bottom."""
    rnd = rr(seed)
    pts = [(x1, bottom if bottom is not None else y - r_ * 2)]
    pts.append((x0, bottom if bottom is not None else y - r_ * 2))
    x = x0
    while x < x1:
        rad = r_ * rnd.uniform(0.55, 1.7)
        n = 7
        for k in range(n + 1):
            a = math.pi - math.pi * k / n
            pts.append((min(x1, x + rad + rad * math.cos(a)), y + rad * 0.9 * math.sin(a)))
        x += 2 * rad
    return poly(pts)


def ground_shadow(S, w, x=0.08):
    S.begin("shadow")
    S.add(cutf(x, 0.0, w, w * 0.28, 9, int(w * 100)), P["grass3"], lift=0)


# ======================================================================================
# subjects
# ======================================================================================
def oak(S, seed=1):
    """Big-leaf paper tree: a crooked trunk carrying a lopsided fan of five huge cut leaves."""
    S.begin("oak")
    r = rr(seed)
    trunk = cut([(-0.2, 0.0), (-0.08, 0.1), (-0.12, 0.95), (0.06, 1.1), (0.12, 0.6), (0.24, 0.0)], seed)
    S.add(trunk, P["bark"], lift=OBJ)
    S.add(cut([(0.04, 0.0), (0.24, 0.0), (0.12, 0.6), (0.06, 0.75)], seed + 1), P["bark2"], lift=DET)
    # crown: a dense, lopsided bouquet of big pointed leaves, back (dark) to front (light)
    crown = [((-0.55, 1.0), (-0.98, 1.95), 0.62, P["leaf1"]), ((0.55, 0.98), (1.0, 1.8), 0.6, P["leaf1"]),
             ((-0.1, 1.1), (-0.3, 2.38), 0.8, P["leaf1"]), ((0.2, 1.1), (0.55, 2.3), 0.75, P["leaf1"]),
             ((-0.4, 1.02), (-0.72, 1.98), 0.58, P["leaf2"]), ((0.38, 1.0), (0.7, 1.95), 0.58, P["leaf2"]),
             ((0.02, 1.08), (0.12, 2.2), 0.66, P["leaf2"]),
             ((-0.22, 0.98), (-0.42, 1.7), 0.48, P["leaf3"]), ((0.26, 0.98), (0.46, 1.66), 0.44, P["leaf3"]),
             ((0.0, 1.0), (0.02, 1.5), 0.34, P["leaf4"])]
    for k, (base, tip, wd, col) in enumerate(crown):
        S.add(leafp(base, tip, wd, seed * 31 + k), col, lift=OBJ if k < 4 else DET)
        mid0 = (base[0] + (tip[0] - base[0]) * 0.12, base[1] + (tip[1] - base[1]) * 0.12)
        mid1 = (base[0] + (tip[0] - base[0]) * 0.75, base[1] + (tip[1] - base[1]) * 0.75)
        S.add(leafp(mid0, mid1, 0.03, seed + k), P["leaf3"] if col in (P["leaf1"], P["leaf2"]) else P["leaf2"], lift=0.0)


def pine(S):
    S.begin("pine")
    S.add(cut([(-0.08, 0.0), (0.1, 0.0), (0.08, 0.45), (-0.06, 0.45)], 5), P["bark"], lift=OBJ)
    tiers = [(0.3, 0.72, 0.8), (0.78, 0.6, 0.72), (1.22, 0.47, 0.64), (1.62, 0.34, 0.56), (1.98, 0.2, 0.42)]
    for i, (y, hw, h) in enumerate(tiers):
        x = 0.045 * i
        apex = (x + 0.03, y + h)
        # zigzag hem (pinking shears)
        hem = [(x - hw, y)]
        n = 5
        for k in range(1, n):
            hem.append((x - hw + 2 * hw * k / n, y + (0.09 if k % 2 else -0.04)))
        hem.append((x + hw, y))
        body = poly(hem[::-1] + [apex])
        body = poly([apex] + hem)
        S.add(body, P["pine1"], lift=OBJ)
        S.add(poly([apex, (x + hw, y), (x + 0.02, y + 0.05)]), P["pine2"], lift=DET) if i % 2 else \
            S.add(poly([apex, (x - hw, y), (x + 0.02, y + 0.05)]), P["pine2"], lift=DET)
        sy = y + h * 0.5
        sw = hw * 0.5
        S.add(poly([apex, (x - sw, sy), (x - sw * 0.4, sy + 0.05), (x, sy - 0.04), (x + sw * 0.5, sy + 0.04), (x + sw, sy - 0.02)]),
              P["snow"], lift=DET)


def boulder(S):
    S.begin("boulder")
    pts = [(-0.62, 0.0), (-0.66, 0.3), (-0.38, 0.66), (0.12, 0.74), (0.55, 0.48), (0.68, 0.12), (0.58, 0.0)]
    S.add(cut(pts, 21, 0.008), P["rock2"], lift=OBJ)
    S.add(cut([(-0.66, 0.3), (-0.38, 0.66), (0.12, 0.74), (0.0, 0.42), (-0.4, 0.3)], 22, 0.006), P["rock3"], lift=DET)
    S.add(cut([(0.0, 0.42), (0.12, 0.74), (0.55, 0.48), (0.3, 0.3)], 23, 0.006), P["rock1"], lift=DET)
    S.add(cut([(0.3, 0.3), (0.55, 0.48), (0.68, 0.12), (0.58, 0.0), (0.2, 0.0)], 24, 0.006), P["rock4"], lift=DET)


def iron(S):
    S.begin("iron")
    pts = [(-0.52, 0.0), (-0.58, 0.42), (-0.22, 0.86), (0.2, 0.8), (0.32, 0.58), (0.6, 0.4), (0.5, 0.0)]
    S.add(cut(pts, 31, 0.008), P["rock4"], lift=OBJ)
    S.add(cut([(-0.58, 0.42), (-0.22, 0.86), (0.2, 0.8), (-0.1, 0.5)], 32, 0.006), P["rock1"], lift=DET)
    S.add(cut([(-0.1, 0.5), (0.2, 0.8), (0.32, 0.58), (0.6, 0.4), (0.5, 0.0), (0.05, 0.0)], 33, 0.006), P["rock2"], lift=DET)
    for i, (cx, cy, s, rot) in enumerate([(-0.28, 0.55, 0.16, 15), (0.1, 0.62, 0.11, -25), (0.28, 0.24, 0.15, 40), (-0.22, 0.17, 0.11, 0)]):
        a = math.radians(rot)
        tri = [(cx + s * math.cos(a + k * 2.1), cy + s * math.sin(a + k * 2.1)) for k in range(3)]
        S.add(poly(tri), P["rust"], lift=DET)
        S.add(poly([tri[0], tri[1], (cx, cy)]), P["rust2"], lift=1.0)


def bush(S):
    S.begin("bush")
    # wide, low, asymmetric: overlapping zigzag-edged half-stars
    for i, (cx, w, h, col) in enumerate([(-0.25, 0.5, 0.55, P["leaf1"]), (0.22, 0.55, 0.45, P["leaf2"]), (-0.02, 0.4, 0.62, P["leaf3"])]):
        pts = [(cx - w, 0.0)]
        n = 7
        for k in range(1, n):
            a = math.pi - math.pi * k / n
            rad = (1.0 if k % 2 else 0.72)
            pts.append((cx + w * rad * math.cos(a), h * rad * math.sin(a)))
        pts.append((cx + w, 0.0))
        S.add(poly(pts), col, lift=OBJ if i == 0 else DET)
    for (bx, by) in [(-0.4, 0.28), (-0.12, 0.42), (0.18, 0.33), (0.4, 0.18), (0.02, 0.18), (-0.25, 0.12)]:
        S.add(cutf(bx, by, 0.07, 0.07, 8, int(bx * 100)), P["berry"], lift=DET)


def crystal(S):
    S.begin("crystal")
    S.add(cut([(-0.5, 0.0), (-0.42, 0.14), (0.0, 0.2), (0.4, 0.15), (0.52, 0.0)], 41), P["rock2"], lift=OBJ)
    shards = [(-0.3, 0.05, 0.15, 0.8, 18), (0.03, 0.08, 0.18, 1.25, -3), (0.33, 0.05, 0.14, 0.9, -24),
              (-0.1, 0.04, 0.1, 0.5, 35), (0.48, 0.0, 0.09, 0.45, -42)]
    for i, (x, y, w, h, ang) in enumerate(shards):
        a = math.radians(ang)

        def T(px, py):
            return (x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a))
        S.add(poly([T(-w, 0), T(-w, h * 0.7), T(0, h), T(w, h * 0.68), T(w, 0)]), P["ice1"], lift=OBJ)
        S.add(poly([T(0, h), T(w, h * 0.68), T(w, 0), T(0.0, 0)]), P["ice2"], lift=DET)
        S.add(poly([T(-w * 0.7, h * 0.2), T(-w * 0.7, h * 0.66), T(-w * 0.25, h * 0.82)]), P["ice3"], lift=1.0)


def kiln(S):
    S.begin("kiln")
    S.add(cut([(-0.98, 0.0), (-1.0, 0.2), (1.0, 0.22), (0.97, 0.0)], 51), P["stoneb2"], lift=OBJ)
    for i, x in enumerate((-0.98, -0.5, 0.0, 0.5)):
        S.add(cut([(x + 0.03, 0.03), (x + 0.03, 0.2), (x + 0.46, 0.21), (x + 0.46, 0.03)], 52 + i, 0.006), P["stoneb"], lift=1.0)
    # chimney
    S.add(cut([(0.3, 0.9), (0.33, 2.0), (0.62, 2.0), (0.64, 0.88)], 55), P["brick2"], lift=OBJ)
    for k in range(4):
        y = 1.15 + k * 0.22
        S.add(rect(0.33, y, 0.62, y + 0.1), P["brick1"], lift=1.0)
    S.add(cut([(0.26, 1.96), (0.27, 2.1), (0.68, 2.1), (0.68, 1.96)], 56), P["stoneb"], lift=DET)
    # stepped ziggurat dome: brick courses as paper strips, each narrower than the last
    courses = [(0.2, 0.88), (0.42, 0.84), (0.64, 0.76), (0.86, 0.64), (1.06, 0.5), (1.24, 0.34), (1.38, 0.18)]
    for k, (y, hw) in enumerate(courses):
        hgt = 0.24 if k < len(courses) - 1 else 0.14
        col = P["brick1"] if k % 2 == 0 else P["brick3"]
        S.add(cut([(-hw, y), (hw, y), (hw - 0.06, y + hgt), (-hw + 0.06, y + hgt)], 60 + k, 0.006, 0.3), col, lift=DET)
        S.add(cut([(hw * 0.35, y), (hw, y), (hw - 0.06, y + hgt), (hw * 0.35, y + hgt)], 70 + k, 0.006, 0.3), P["brick2"], lift=0.0)
    # pointed fire mouth + flames
    arch = [(-0.34, 0.22), (-0.34, 0.5), (0.0, 0.86), (0.34, 0.5), (0.34, 0.22)]
    S.add(poly([(x * 1.32, 0.2 + (y - 0.2) * 1.12) for x, y in arch]), P["stoneb"], lift=DET)
    S.add(poly(arch), P["mouth"], lift=0.0)
    S.add(poly([(-0.27, 0.22), (-0.22, 0.48), (-0.1, 0.36), (0.0, 0.68), (0.1, 0.38), (0.2, 0.5), (0.27, 0.22)]), P["fire2"], lift=DET)
    S.add(poly([(-0.16, 0.22), (-0.07, 0.42), (0.02, 0.32), (0.1, 0.48), (0.17, 0.22)]), P["fire1"], lift=DET)
    S.add(poly([(-0.06, 0.22), (0.01, 0.33), (0.07, 0.22)]), P["fire3"], lift=1.0)


def sprig(S):
    S.begin("sprig")
    for fx in (-0.18, 0.16):
        S.add(cutf(fx, 0.04, 0.1, 0.055, 8, int(fx * 100)), P["sprig2"], lift=OBJ)
    body = cutf(0.0, 0.37, 0.38, 0.35, 16, 81, 0.015)
    S.add(body, P["sprig"], lift=OBJ)
    S.add(intersect(body, L.halfplane(0.1, 0.22, 0.6, -0.8)), P["sprig2"], lift=0.0)
    S.add(cut([(-0.02, 0.68), (0.04, 0.68), (0.05, 0.88), (0.0, 0.88)], 82), P["sprout2"], lift=DET)
    S.add(leafp((0.02, 0.85), (0.4, 1.02), 0.2, 83), P["sprout"], lift=DET)
    S.add(leafp((0.0, 0.84), (-0.3, 0.98), 0.16, 84), P["sprout2"], lift=DET)
    for ex in (-0.12, 0.14):
        S.add(cutf(ex, 0.42, 0.05, 0.075, 8, int(ex * 100) + 5), P["eye"], lift=1.0)
        S.add(cutf(ex + 0.015, 0.45, 0.018, 0.018, 6, 3), "#FFFFFF", lift=0.0)
    S.add(poly([(-0.05, 0.3), (0.06, 0.3), (0.0, 0.25)]), P["eye"], lift=0.0)
    S.add(cutf(-0.24, 0.32, 0.06, 0.035, 7, 7), P["blush"], lift=0.0)
    S.add(cutf(0.26, 0.32, 0.06, 0.035, 7, 8), P["blush"], lift=0.0)


def wisp(S):
    S.begin("wisp")
    w = poly([(0.0, 0.25), (-0.26, 0.42), (-0.3, 0.7), (-0.16, 0.95), (-0.08, 1.22), (0.04, 0.98), (0.18, 1.1), (0.22, 0.86),
              (0.3, 0.62), (0.22, 0.38)])
    S.add(w, P["wisp2"], lift=OBJ)
    S.add(poly([(0.0, 0.32), (-0.2, 0.46), (-0.22, 0.7), (-0.1, 0.9), (0.02, 0.8), (0.16, 0.86), (0.2, 0.6), (0.14, 0.42)]), P["wisp1"], lift=DET)
    S.add(poly([(-0.14, 0.55), (-0.13, 0.75), (-0.06, 0.82), (-0.05, 0.6)]), P["wisp3"], lift=1.0)
    S.add(cutf(-0.07, 0.6, 0.035, 0.055, 6, 1), P["eye"], lift=0.0)
    S.add(cutf(0.09, 0.6, 0.035, 0.055, 6, 2), P["eye"], lift=0.0)
    for (sx, sy, sr) in [(-0.42, 1.1, 0.07), (0.38, 0.28, 0.06), (0.4, 1.2, 0.05)]:
        S.add(C.star(sx, sy, sr, sr * 0.35, 4, rot=90), P["wisp3"], lift=DET)


def glim(S):
    S.begin("glim")
    oct_ = [(0.22 * math.cos(math.radians(22.5 + 45 * i)), 0.18 + 0.18 * math.sin(math.radians(22.5 + 45 * i))) for i in range(8)]
    S.add(poly(oct_), P["gold2"], lift=DET)
    S.add(poly([(x * 0.78 - 0.015, 0.18 + (y - 0.18) * 0.78 + 0.01) for x, y in oct_]), P["gold"], lift=1.0)
    S.add(C.star(-0.015, 0.19, 0.1, 0.04, 4, rot=90), P["gold3"], lift=1.0)


def deco(S, kind, seed):
    r = rr(seed)
    if kind == "grass":
        S.begin("grass")
        S.add(zig_strip(-0.2, 0.2, 0.0, r.uniform(0.18, 0.26), 4, seed), P["grass_deco"], lift=1.0)
    elif kind == "flower":
        S.begin("flower")
        S.add(rect(0.0, 0.0, 0.025, 0.16), P["grass_deco"], lift=1.0)
        S.add(C.star(0.012, 0.2, 0.1, 0.05, 5, rot=90 + r.uniform(0, 36)), r.choice([P["flower_a"], P["flower_b"], P["flower_c"]]), lift=DET)
        S.add(cutf(0.012, 0.2, 0.03, 0.03, 6, seed), P["fire1"], lift=1.0)
    elif kind == "frost":
        S.begin("frostdeco")
        for (x, h, a) in [(-0.08, 0.2, 12), (0.04, 0.28, -6), (0.13, 0.15, -25)]:
            S.add(poly([(x - 0.035, 0.0), (x + h * math.sin(math.radians(-a)), h), (x + 0.035, 0.0)]), P["ice1"], lift=1.0)


SUBJECTS = {"tree_oak": oak, "tree_oak_small": lambda S: oak(S, 3), "pine_frost": pine, "rock_boulder": boulder,
            "rock_iron": iron, "bush_berry": bush, "crystal_frost": crystal, "kiln": kiln, "sprig": sprig,
            "wisp": wisp, "glim": glim}
SHADOW_W = {"tree_oak": 0.5, "tree_oak_small": 0.4, "pine_frost": 0.45, "rock_boulder": 0.6, "rock_iron": 0.55,
            "bush_berry": 0.65, "crystal_frost": 0.45, "kiln": 0.9, "sprig": 0.32, "wisp": 0.2, "glim": 0.18}


# ======================================================================================
# island + sky
# ======================================================================================
def island(S, I, frost=False, seed=0):
    x0, x1, y0, y1, ch, un = I["x0"], I["x1"], I["y0"], I["y1"], I["cliff"], I["under"]
    r = rr(seed)
    w = x1 - x0
    S.begin("island")
    # underside: stepped layers of paper, each narrower and darker
    layers = [(P["plum"], 1.0, 0.55), (P["plum2"], 0.72, 1.0)]
    for li, (col, wf, df) in enumerate(layers):
        pts = [(x1 - w * (1 - wf) / 2, y0 - ch + 0.05)]
        n = 7
        for i in range(1, n):
            t = i / n
            x = x1 - w * (1 - wf) / 2 - t * w * wf
            dep = un * df * (0.45 + 0.55 * math.sin(math.pi * t)) * r.uniform(0.8, 1.05)
            pts.append((x + r.uniform(-0.1, 0.1), y0 - ch - dep))
        pts.append((x0 + w * (1 - wf) / 2, y0 - ch + 0.05))
        S.add(cut(pts, seed + li, 0.02, 0.3), col, lift=ISL if li == 0 else DET)
    # cliff face: two torn strata strips
    S.add(cut([(x0 + 0.02, y0 - ch), (x1 - 0.02, y0 - ch), (x1, y0 + 0.05), (x0, y0 + 0.05)], seed + 3, 0.02, 0.3), P["clay2"], lift=ISL)
    band = [(x0 + 0.02, y0 - ch * 0.45)]
    for i in range(1, 12):
        band.append((x0 + w * i / 12, y0 - ch * 0.45 + r.uniform(-0.08, 0.08)))
    band.append((x1 - 0.02, y0 - ch * 0.5))
    S.add(poly([(x0, y0 + 0.05), (x1, y0 + 0.05)] + band[::-1]), P["clay"], lift=DET)
    # top sheet (chamfered) + pinking-shear grass hem over the cliff
    top_c = P["frost"] if frost else P["grass"]
    tp = [(x0 + 0.3, y0), (x1 - 0.3, y0), (x1, y0 + 0.3), (x1, y1 - 0.25), (x1 - 0.3, y1), (x0 + 0.25, y1), (x0, y1 - 0.3), (x0, y0 + 0.3)]
    hem = [(x0 + 0.25, y0 + 0.1)]
    nz = int(w / 0.25)
    for i in range(nz + 1):
        hem.append((x0 + 0.25 + (w - 0.5) * i / nz, y0 - (0.18 if i % 2 else 0.02)))
    hem.append((x1 - 0.25, y0 + 0.1))
    S.add(poly(hem), P["frost2"] if frost else P["grass3"], lift=DET)
    S.add(cut(tp, seed + 5, 0.015, 0.35), top_c, lift=DET)
    # torn lighter patches on the top (zig strips) -> texture that recedes
    for k in range(int(w * (y1 - y0) / 10)):
        px, py = r.uniform(x0 + 0.7, x1 - 1.4), r.uniform(y0 + 0.5, y1 - 0.6)
        S.add(cut([(px, py), (px + r.uniform(0.6, 1.2), py + r.uniform(-0.1, 0.1)), (px + 0.9, py + 0.3), (px + 0.2, py + 0.35)], seed + 40 + k, 0.03, 0.15),
              P["frostgrass"] if frost else P["grass2"], lift=0.0)
    if not frost:
        for i, (px0, py0, px1, py1) in enumerate((C.PATH_H, C.PATH_V)):
            pp = [(px0 + (0.1 if px0 > x0 else 0.04), py0), (px1 - (0.06 if px1 < x1 else 0.04), py0), (px1 - 0.03, py1 - (0.06 if i else 0)), (px0 + 0.03, py1 - (0.06 if i else 0))]
            S.add(cut(pp, seed + 50 + i, 0.025, 0.2), P["path"], lift=1.5)
        for k in range(14):
            px = r.uniform(C.PATH_H[0] + 0.3, C.PATH_H[2] - 0.3) if k % 2 else r.uniform(C.PATH_V[0] + 0.2, C.PATH_V[2] - 0.2)
            py = r.uniform(C.PATH_H[1] + 0.2, C.PATH_H[3] - 0.2) if k % 2 else r.uniform(C.PATH_V[1] + 0.3, C.PATH_V[3] - 0.3)
            S.add(cutf(px, py, r.uniform(0.05, 0.1), r.uniform(0.03, 0.05), 6, k), P["path2"], lift=1.0)


def cloudbank(S, x0, x1, y, r_, seed, cols, bottom):
    S.begin("cloud")
    for k, col in enumerate(cols):
        S.add(scallop(x0 - 0.5 * k, x1 + 0.3 * k, y - k * r_ * 0.9, r_ * (1 + 0.15 * k), seed + k, bottom), col, lift=OBJ)


def build():
    S = C.Scene()
    S.begin("sky")
    # sky sheet with a lighter torn band near the horizon
    S.add(rect(-14, -9, 14, 8), P["sky"], lift=0.0)
    S.add(cut([(-14, 8), (14, 8), (14, 5.2), (4, 5.9), (-6, 5.0), (-14, 5.6)], 3, 0.05, 0.5), P["sky2"], lift=DET)
    # floating cloud cut-outs
    for i, (x0, x1, y, rr_) in enumerate([(-11.8, -7.6, 3.3, 0.3), (8.0, 11.6, 4.7, 0.26), (-11.2, -8.8, -1.3, 0.22)]):
        S.begin("cloud")
        S.add(scallop(x0, x1, y, rr_, 100 + i, y - 0.2), P["cloud"], lift=OBJ)
        S.add(rect(x0 + 0.3, y - 0.2, x1 - 0.2, y - 0.05), P["cloud2"], lift=1.0)
    island(S, C.MAIN, False, 11)
    island(S, C.FROST, True, 12)
    for name, x, y, s, flip in C.place_iter():
        if name.startswith("deco_"):
            with S.at(x, y, 1.0, flip):
                deco(S, name[5:], int(x * 100 + y * 7))
            continue
        hover = 0.45 if name == "wisp" else 0.0
        with S.at(x, y, s):
            ground_shadow(S, SHADOW_W[name] * (0.7 if name == "wisp" else 1.0))
        with S.at(x, y + hover, s, flip):
            SUBJECTS[name](S)
    # cloud sea: three scalloped layers across the bottom
    cloudbank(S, -14, 14, -6.0, 0.42, 200, [P["cloud3"]], -9)
    cloudbank(S, -14, 14, -6.9, 0.5, 210, [P["cloud2"]], -9)
    cloudbank(S, -14, 14, -7.7, 0.55, 220, [P["cloud"]], -9)
    S.begin("cloud")
    S.add(scallop(5.6, 9.4, -3.9, 0.3, 300, -4.4), P["cloud"], lift=OBJ)
    return S


# ======================================================================================
# compositor
# ======================================================================================
def composite(S, lab):
    ss = C.SS
    h, w = lab.shape
    col = S.col_lut()[lab]
    D = lab
    lift = S.lut("lift", 0.0)[lab]
    # layered drop shadows: each lift level casts its own offset shadow (down-right)
    shadow = np.zeros((h, w), np.float32)
    for lv in sorted(set(float(a.get("lift", 0)) for _, a in S.pieces)):
        if lv <= 0:
            continue
        Dl = np.where(np.isclose(lift, lv), D, 0)
        off = lv * ss
        cast = (C.shift(Dl, int(off * 0.6), int(off * 0.8)) > D).astype(np.float32)
        cast = C.blur(cast, max(1.0, lv * ss * 0.45), 2)
        shadow = np.maximum(shadow, cast * (0.45 if lv >= ISL else 0.42))
    img = col * (1.0 - shadow[..., None] * (1 - C.hexc("#3A3560")[None, None, :]) * 1.2)
    # cut edges catch the light: thin bright sliver on the upper-left edges of every piece
    ul = C.shift(D, 1 * ss // 2 + 1, 1 * ss // 2 + 1)
    edge = (D > ul).astype(np.float32)
    img = img + (1 - img) * edge[..., None] * 0.22
    # per-sheet grain: fine fibres running in a per-piece direction + per-sheet tint jitter
    rnd = np.random.RandomState(5)
    jit = np.concatenate([[0.0], rnd.uniform(-0.035, 0.035, len(S.pieces))]).astype(np.float32)
    dirn = np.concatenate([[0], rnd.randint(0, 2, len(S.pieces))]).astype(np.int32)
    fib_h = C.vnoise(h, w, 10, 41, octaves=2, aniso=(0.25, 3.0))
    fib_v = C.vnoise(h, w, 10, 42, octaves=2, aniso=(3.0, 0.25))
    fine = C.vnoise(h, w, 2.2, 43)
    fib = np.where(dirn[lab] == 1, fib_v, fib_h)
    g = 1.0 + jit[lab] + (fib - 0.5) * 0.09 + (fine - 0.5) * 0.06
    flecks = C.white_noise(h, w, 44) > 0.9993
    img = img * g[..., None]
    img = np.where(C.dilate_dir(flecks, 1.0)[..., None] > 0.5, img * 0.85 + 0.15, img)
    return C.downsample(np.clip(img, 0, 1))


def main():
    S = build()
    lab = C.render_labels(S, "B")
    img = composite(S, lab)
    C.save_png(os.path.join(C.OUT_DIR, "style_B_paper.png"), img)


main()
