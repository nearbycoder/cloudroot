"""Style A - "Ink & woodcut storybook".

Brush-ink outlines whose weight follows the light (heavy lower-right, thin and broken upper-left),
chiselled angular silhouettes, flat fills with ONE shadow tone that is hatched / cross-hatched
in ink, woodcut gouges (cream cuts) in the darkest masses, engraved line sky, paper grain.
Palette: indigo ink, cream paper, sage/olive greens, sienna earth + a vermilion accent.

Run: Blender -b --factory-startup -P style_a_ink.py
"""
import math
import os
import sys
import random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import core as C  # noqa: E402
from core import poly, rect, circle, ellipse, stroke, union, tri, jpoly, intersect  # noqa: E402
import lib2d as L  # noqa: E402

INK = "#1F1A2E"
P = dict(
    paper="#F3E6C8", paper_sh="#D8C49A",
    sky="#A9CFC6", sky_hi="#D7E6CF",
    grass="#9DB857", grass_sh="#6E9448", grass_dk="#3F6A3C",
    path="#DDB27A", path_sh="#B9884F",
    soil="#A85F38", soil_sh="#7A3D2A", under="#4B2B30",
    stone="#BDB4A1", stone_sh="#857C6B", stone_dk="#5E574C",
    rust="#D0743E", rust_sh="#9C4A2A",
    bark="#6E4630", bark_sh="#43291F",
    leaf="#4F8F4A", leaf_sh="#2F6040", leaf_hi="#7DB15A",
    pine="#2E6B62", pine_sh="#1F4A4A", snow="#F7F1E3", snow_sh="#B7CCD2",
    ice="#9ED7E6", ice_sh="#5A9CBE", ice_hi="#F4FBF8",
    brick="#C4673F", brick_sh="#8C3F2B", mortar="#E6C9A0",
    fire="#F4B43A", accent="#E0452B",
    sprig="#F6E6C2", sprig_sh="#DDBE8E", sprout="#86C152", sprout_sh="#4F8F4A", blush="#EE8A6A",
    wisp="#D4F1EE", wisp_sh="#8FCFD2",
    gold="#E9B53B", gold_sh="#B07A23",
    frost="#E8F0EE", frost_sh="#B6CCD3", frost_path="#C8D8DA",
)


def rr(seed):
    return random.Random(seed)


def jag_clump(cx, cy, rx, ry, n, seed, jag=0.22, flat=None):
    """Angular foliage mass: alternating radii (points), optionally a flat underside."""
    r = rr(seed)
    pts = []
    for i in range(n):
        a = 2 * math.pi * (i + r.uniform(-0.2, 0.2)) / n + 0.3
        k = (1.0 if i % 2 == 0 else 1.0 - jag) * r.uniform(0.9, 1.08)
        x, y = cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)
        if flat is not None:
            y = max(y, flat + r.uniform(-0.03, 0.03))
        pts.append((x, y))
    return poly(pts)


def shadow_cut(shape, cx, cy, off=0.0, n=(0.62, -0.78)):
    """Lower-right part of a shape (side facing away from the upper-left light)."""
    return intersect(shape, L.halfplane(cx + n[0] * off, cy + n[1] * off, n[0], n[1]))


def ground_shadow(S, w, h=None, x=0.0, y=0.0):
    h = h or w * 0.32
    pts = [(x - w, y), (x - w * 0.6, y - h), (x + w * 0.7, y - h), (x + w * 1.1, y - h * 0.1),
           (x + w * 0.65, y + h * 0.8), (x - w * 0.55, y + h * 0.75)]
    S.begin("shadow", ol=0)
    S.add(poly(pts), P["grass_sh"], hatch=1)


# ======================================================================================
# subjects (local coords: base at (0,0), 1 unit = 1 tile)
# ======================================================================================
def oak(S, seed=1):
    S.begin("oak", ol=4.0)
    # trunk: crooked, flared roots, a forked branch
    trunk = poly([(-0.24, 0.0), (-0.1, 0.12), (-0.11, 0.62), (-0.2, 0.95), (-0.05, 1.05), (0.05, 0.8),
                  (0.12, 1.1), (0.22, 1.02), (0.1, 0.6), (0.12, 0.14), (0.3, 0.0), (0.05, 0.05)])
    S.add(trunk, P["bark"], grp="trunk")
    S.add(shadow_cut(trunk, 0.02, 0.5, 0.0, (1, 0)), P["bark_sh"], grp="trunk", hatch=2)
    S.add(stroke([(-0.02, 0.15), (0.0, 0.45), (-0.04, 0.7)], 0.025, 0.008), INK, grp="trunk")
    # canopy: three lopsided, flat-bottomed angular masses
    clumps = [(-0.5, 1.42, 0.64, 0.5, 19, 0.98), (0.44, 1.36, 0.6, 0.46, 17, 1.0), (-0.08, 1.95, 0.7, 0.55, 21, None)]
    for i, (cx, cy, rx, ry, n, flat) in enumerate(clumps):
        c = jag_clump(cx, cy, rx, ry, n, seed * 10 + i, 0.16, flat)
        S.add(c, P["leaf"], grp="c%d" % i)
        S.add(shadow_cut(c, cx, cy, 0.05), P["leaf_sh"], grp="c%d" % i, hatch=1)
        # upper-left highlight chip
        hi = intersect(c, L.halfplane(cx - 0.62 * 0.25, cy + 0.78 * 0.25, -0.62, 0.78))
        S.add(hi, P["leaf_hi"], grp="c%d" % i)
        # leaf ticks
        r = rr(seed * 99 + i)
        for k in range(3):
            px, py = cx + r.uniform(-0.55, 0.25) * rx, cy + r.uniform(-0.1, 0.45) * ry
            S.add(stroke([(px - 0.16, py + 0.02), (px - 0.08, py - 0.06), (px + 0.02, py - 0.07), (px + 0.1, py - 0.01)], 0.008, 0.035),
                  INK, grp="c%d" % i)


def pine(S):
    S.begin("pine", ol=4.0)
    trunk = poly([(-0.1, 0.0), (0.12, 0.0), (0.07, 0.5), (-0.06, 0.5)])
    S.add(trunk, P["bark"])
    S.add(shadow_cut(trunk, 0.0, 0.2, 0, (1, 0)), P["bark_sh"], hatch=2)
    tiers = [(0.32, 0.8, 0.78), (0.82, 0.66, 0.66), (1.3, 0.52, 0.6), (1.75, 0.38, 0.55), (2.15, 0.22, 0.45)]
    lean = 0.06
    for i, (y, hw, h) in enumerate(tiers):
        x = lean * i
        top = (x + 0.02, y + h)
        pts = [(x - hw, y), (x - hw * 0.55, y + 0.1), (x - hw * 0.3, y - 0.02), (x, y + 0.08),
               (x + hw * 0.35, y - 0.04), (x + hw * 0.62, y + 0.08), (x + hw, y - 0.03), top]
        t = poly(pts)
        S.add(t, P["pine"], grp="t%d" % i)
        S.add(intersect(t, L.halfplane(x + 0.05, y, 1.0, -0.12)), P["pine_sh"], grp="t%d" % i, hatch=2)
        # snow cap: jagged drip on the upper part
        sy = y + h * 0.45
        sw = hw * 0.55
        snow = poly([top, (x - sw, sy), (x - sw * 0.6, sy - 0.07), (x - sw * 0.2, sy + 0.02), (x + sw * 0.2, sy - 0.09),
                     (x + sw * 0.55, sy + 0.0), (x + sw, sy - 0.04)])
        S.add(snow, P["snow"], grp="t%d" % i)
        S.add(intersect(snow, L.halfplane(x + 0.04, y, 1.0, -0.2)), P["snow_sh"], grp="t%d" % i, hatch=1)


def boulder(S):
    S.begin("boulder", ol=4.0)
    body = poly([(-0.62, 0.0), (-0.68, 0.28), (-0.42, 0.62), (0.08, 0.72), (0.5, 0.5), (0.66, 0.16), (0.55, 0.0)])
    S.add(body, P["stone"], grp="b")
    top = poly([(-0.68, 0.28), (-0.42, 0.62), (0.08, 0.72), (0.5, 0.5), (0.1, 0.42), (-0.3, 0.4)])
    S.add(top, "#D3CBB8", grp="top")
    right = poly([(0.1, 0.42), (0.5, 0.5), (0.66, 0.16), (0.55, 0.0), (0.12, 0.0)])
    S.add(right, P["stone_sh"], grp="r", hatch=1)
    S.add(stroke([(-0.35, 0.18), (-0.2, 0.3), (-0.22, 0.38)], 0.03, 0.008), INK, grp="b")
    S.add(stroke([(0.3, 0.12), (0.4, 0.3)], 0.028, 0.008), INK, grp="r")


def iron(S):
    S.begin("iron", ol=4.0)
    body = poly([(-0.55, 0.0), (-0.6, 0.35), (-0.3, 0.78), (0.18, 0.86), (0.36, 0.6), (0.6, 0.42), (0.52, 0.0)])
    S.add(body, P["stone_sh"], grp="b")
    top = poly([(-0.6, 0.35), (-0.3, 0.78), (0.18, 0.86), (0.36, 0.6), (-0.05, 0.5), (-0.35, 0.36)])
    S.add(top, P["stone"], grp="top")
    side = poly([(-0.05, 0.5), (0.36, 0.6), (0.6, 0.42), (0.52, 0.0), (0.0, 0.0)])
    S.add(side, P["stone_dk"], grp="side", hatch=2)
    # rust ore chunks: angular shards
    for (cx, cy, s, rot) in [(-0.3, 0.55, 0.14, 10), (0.08, 0.68, 0.1, -20), (0.25, 0.25, 0.13, 30), (-0.25, 0.18, 0.1, 0)]:
        sh = poly([(cx - s, cy - s * 0.4), (cx - s * 0.2, cy + s * 0.8), (cx + s, cy + s * 0.2), (cx + s * 0.3, cy - s * 0.7)])
        S.add(sh, P["rust"], grp="ore%.2f" % cx)
        S.add(intersect(sh, L.halfplane(cx, cy, 0.7, -0.7)), P["rust_sh"], grp="ore%.2f" % cx)


def bush(S):
    S.begin("bush", ol=3.5)
    c = jag_clump(0.0, 0.32, 0.72, 0.38, 15, 7, 0.28, 0.02)
    S.add(c, P["leaf"], grp="b")
    S.add(shadow_cut(c, 0.0, 0.3, 0.02), P["leaf_sh"], grp="b", hatch=1)
    S.add(intersect(c, L.halfplane(-0.2, 0.45, -0.5, 0.86)), P["leaf_hi"], grp="b")
    for (bx, by) in [(-0.38, 0.38), (-0.12, 0.52), (0.2, 0.42), (0.42, 0.24), (-0.05, 0.22), (0.3, 0.58)]:
        S.add(L.facet_ellipse(bx, by, 0.075, 0.075, 7) if hasattr(L, "facet_ellipse") else C.facet_ellipse(bx, by, 0.075, 0.075, 7), P["accent"], grp="berry%.2f" % bx)
        S.add(circle(bx - 0.025, by + 0.025, 0.018), P["paper"], grp="berry%.2f" % bx)


def crystal(S):
    S.begin("crystal", ol=4.0)
    rock = poly([(-0.55, 0.0), (-0.48, 0.16), (-0.1, 0.22), (0.3, 0.2), (0.55, 0.08), (0.5, 0.0)])
    shards = [(-0.32, 0.05, 0.14, 0.75, 14), (0.02, 0.08, 0.17, 1.2, -4), (0.33, 0.04, 0.13, 0.85, -22),
              (-0.12, 0.05, 0.1, 0.55, 30), (0.5, 0.0, 0.08, 0.42, -40)]
    for i, (x, y, w, h, ang) in enumerate(shards):
        pts = [(-w, 0), (-w, h * 0.72), (0, h), (w, h * 0.7), (w, 0)]
        a = math.radians(ang)
        pts = [(x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a)) for px, py in pts]
        S.add(poly(pts), P["ice"], grp="s%d" % i)
        right = [pts[2], pts[3], pts[4], (x + 0.0 * math.cos(a), y)]
        right = [pts[2], pts[3], pts[4], ((pts[0][0] + pts[4][0]) / 2, (pts[0][1] + pts[4][1]) / 2)]
        S.add(poly(right), P["ice_sh"], grp="s%d" % i, hatch=1)
        S.add(stroke([((pts[0][0] * 0.7 + pts[1][0] * 0.3), (pts[0][1] * 0.7 + pts[1][1] * 0.3)),
                      ((pts[1][0] * 0.5 + pts[2][0] * 0.5) * 0.9 + pts[0][0] * 0.1, (pts[1][1] * 0.5 + pts[2][1] * 0.5) * 0.9 + pts[0][1] * 0.1)],
                     0.03, 0.012), P["ice_hi"], grp="s%d" % i)
    S.add(rock, P["stone_sh"], grp="rock", hatch=1)


def kiln(S):
    S.begin("kiln", ol=4.5)
    # stone plinth
    base = poly([(-0.95, 0.0), (-1.0, 0.2), (0.98, 0.22), (0.95, 0.0)])
    S.add(base, P["stone"], grp="base")
    S.add(rect(0.4, 0.0, 0.98, 0.22), P["stone_sh"], grp="base", hatch=1)
    for x in (-0.55, -0.05, 0.45):
        S.add(stroke([(x, 0.02), (x + 0.02, 0.2)], 0.025, 0.012), INK, grp="base")
    # chimney (leaning) behind the dome's shoulder
    ch = poly([(0.28, 1.0), (0.3, 1.95), (0.58, 1.98), (0.62, 0.95)])
    S.add(ch, P["brick"], grp="ch")
    S.add(poly([(0.45, 0.97), (0.46, 1.97), (0.58, 1.98), (0.62, 0.95)]), P["brick_sh"], grp="ch", hatch=2)
    S.add(poly([(0.24, 1.92), (0.25, 2.06), (0.66, 2.08), (0.66, 1.93)]), P["stone"], grp="cap")
    for y in (1.2, 1.45, 1.7):
        S.add(stroke([(0.3, y), (0.6, y + 0.01)], 0.02), INK, grp="ch")
    # faceted beehive dome (polygonal, slightly pointed)
    dome_pts = [(-0.85, 0.2), (-0.82, 0.62), (-0.66, 1.0), (-0.4, 1.28), (-0.06, 1.45), (0.12, 1.47),
                (0.44, 1.3), (0.7, 0.98), (0.84, 0.6), (0.86, 0.2)]
    dome = poly(dome_pts)
    S.add(dome, P["brick"], grp="dome")
    S.add(intersect(dome, L.halfplane(0.22, 0.8, 0.85, -0.25)), P["brick_sh"], grp="dome", hatch=1)
    # brick courses: faceted rings of ink with staggered joints
    r = rr(4)
    for k, y in enumerate([0.42, 0.66, 0.9, 1.12, 1.3]):
        hw = 0.86 * math.sqrt(max(0.0, 1 - ((y - 0.2) / 1.32) ** 2)) * 1.02
        S.add(stroke([(-hw, y - 0.02), (-hw * 0.4, y + 0.02), (hw * 0.4, y + 0.02), (hw, y - 0.03)], 0.026, 0.014), INK, grp="dome")
        for j in range(5):
            x = -hw + (j + 0.5 + (k % 2) * 0.5) * (2 * hw / 5.5)
            S.add(stroke([(x, y + 0.02), (x + 0.01, y + 0.2)], 0.022, 0.01), INK, grp="dome")
    # pointed-arch fire mouth with a stone rim
    arch = [(-0.34, 0.2), (-0.34, 0.52), (-0.16, 0.8), (0.0, 0.88), (0.16, 0.8), (0.34, 0.52), (0.34, 0.2)]
    S.add(poly([(x * 1.3, y * 1.07 - 0.02) for x, y in arch]), P["stone"], grp="rim")
    S.add(poly(arch), INK, grp="mouth")
    S.add(poly([(-0.26, 0.22), (-0.2, 0.45), (-0.08, 0.38), (0.0, 0.68), (0.1, 0.4), (0.2, 0.52), (0.26, 0.22)]), P["accent"], grp="fire")
    S.add(poly([(-0.14, 0.22), (-0.06, 0.4), (0.02, 0.34), (0.08, 0.5), (0.15, 0.22)]), P["fire"], grp="fire2")


def sprig(S):
    S.begin("sprig", ol=3.5)
    # feet
    for fx in (-0.18, 0.16):
        S.add(poly([(fx - 0.1, 0.0), (fx - 0.09, 0.07), (fx + 0.1, 0.07), (fx + 0.11, 0.0)]), P["sprig_sh"], grp="f%.1f" % fx)
    body = C.egg(0.0, 0.36, 0.38, 0.36, 0.3, p=2.2)
    S.add(body, P["sprig"], grp="body")
    S.add(intersect(body, L.halfplane(0.12, 0.25, 0.75, -0.66)), P["sprig_sh"], grp="body", hatch=1)
    # stem + two leaves (pointed, the head-leaf)
    S.add(stroke([(0.0, 0.7), (0.02, 0.86)], 0.05, 0.035), P["sprout_sh"], grp="stem")
    lf1 = poly([(0.02, 0.84), (0.16, 1.0), (0.38, 1.03), (0.3, 0.9)])
    lf2 = poly([(0.0, 0.84), (-0.12, 0.96), (-0.3, 0.95), (-0.22, 0.86)])
    S.add(lf1, P["sprout"], grp="lf1")
    S.add(poly([(0.02, 0.84), (0.3, 0.9), (0.38, 1.03)]), P["sprout_sh"], grp="lf1")
    S.add(lf2, P["sprout"], grp="lf2")
    # face
    for ex in (-0.12, 0.14):
        S.add(ellipse(ex, 0.42, 0.045, 0.07), INK, grp="body")
        S.add(circle(ex + 0.015, 0.45, 0.016), "#FFFFFF", grp="body")
    S.add(stroke([(-0.04, 0.3), (0.01, 0.27), (0.06, 0.3)], 0.025, 0.02), INK, grp="body")
    S.add(ellipse(-0.24, 0.33, 0.06, 0.03), P["blush"], grp="body")
    S.add(ellipse(0.26, 0.33, 0.06, 0.03), P["blush"], grp="body")


def wisp(S):
    S.begin("wisp", ol=3.0)
    pts = [(0.0, 0.25), (-0.26, 0.45), (-0.28, 0.72), (-0.14, 0.95), (-0.02, 1.2), (0.06, 1.0), (0.2, 1.08),
           (0.22, 0.86), (0.28, 0.62), (0.2, 0.38)]
    w = poly(C.catmull(pts, True))
    S.add(w, P["wisp"], grp="w")
    S.add(intersect(w, L.halfplane(0.06, 0.55, 0.8, -0.6)), P["wisp_sh"], grp="w", hatch=1)
    S.add(ellipse(-0.08, 0.62, 0.035, 0.055), INK, grp="w")
    S.add(ellipse(0.09, 0.62, 0.035, 0.055), INK, grp="w")
    for (sx, sy, sr) in [(-0.4, 1.1, 0.05), (0.36, 0.25, 0.04), (0.42, 1.2, 0.035)]:
        S.add(C.sparkle_shape(sx, sy, sr * 1.6, 0.2), P["paper"], grp="sp%.1f" % sx)


def glim(S):
    S.begin("glim", ol=3.0)
    hexa = [(0.22 * math.cos(math.radians(30 + 60 * i)), 0.17 + 0.17 * math.sin(math.radians(30 + 60 * i))) for i in range(6)]
    S.add(poly([(x + 0.03, y - 0.03) for x, y in hexa]), P["gold_sh"], grp="edge")
    S.add(poly(hexa), P["gold"], grp="face")
    S.add(C.star(0.0, 0.17, 0.11, 0.045, 4, rot=90), P["paper"], grp="face")


def deco(S, kind, seed):
    r = rr(seed)
    if kind == "grass":
        S.begin("grass", ol=0)
        for i in range(4):
            x = -0.12 + i * 0.08 + r.uniform(-0.02, 0.02)
            h = r.uniform(0.18, 0.3)
            S.add(stroke([(x, 0.0), (x + (i - 1.5) * 0.04, h * 0.6), (x + (i - 1.5) * 0.08, h)], 0.045, 0.004), P["grass_dk"])
    elif kind == "flower":
        S.begin("flower", ol=2.0)
        S.add(stroke([(0.0, 0.0), (0.02, 0.18)], 0.03, 0.02), P["grass_dk"])
        S.add(C.star(0.02, 0.22, 0.09, 0.04, 5, rot=90 + r.uniform(0, 30)), r.choice([P["accent"], P["paper"], P["fire"]]))
        S.add(circle(0.02, 0.22, 0.025), INK)
    elif kind == "frost":
        S.begin("frostdeco", ol=1.6)
        for (x, h, a) in [(-0.08, 0.22, 12), (0.04, 0.3, -6), (0.13, 0.16, -25)]:
            S.add(poly([(x - 0.035, 0.0), (x + h * math.sin(math.radians(-a)), h), (x + 0.035, 0.0)]), P["ice"])


SUBJECTS = {"tree_oak": oak, "tree_oak_small": lambda S: oak(S, 3), "pine_frost": pine, "rock_boulder": boulder,
            "rock_iron": iron, "bush_berry": bush, "crystal_frost": crystal, "kiln": kiln, "sprig": sprig,
            "wisp": wisp, "glim": glim}
SHADOW_W = {"tree_oak": 0.55, "tree_oak_small": 0.45, "pine_frost": 0.5, "rock_boulder": 0.62, "rock_iron": 0.58,
            "bush_berry": 0.7, "crystal_frost": 0.5, "kiln": 0.95, "sprig": 0.36, "wisp": 0.26, "glim": 0.2}


# ======================================================================================
# island
# ======================================================================================
def island(S, I, frost=False, seed=0):
    x0, x1, y0, y1, ch, un = I["x0"], I["x1"], I["y0"], I["y1"], I["cliff"], I["under"]
    r = rr(seed)
    top_c = P["frost"] if frost else P["grass"]
    S.begin("island", ol=5.0)
    # underside: jagged inverted crag
    cx = (x0 + x1) / 2
    w = x1 - x0
    upts = [(x1 - 0.05, y0 - ch + 0.05)]
    n = 9
    for i in range(1, n):
        t = i / n
        x = x1 - t * w
        depth = un * (0.35 + 0.65 * math.sin(math.pi * t) ** 0.8) * r.uniform(0.75, 1.1)
        upts.append((x + r.uniform(-0.15, 0.15), y0 - ch - depth))
        upts.append((x - w / n * 0.5, y0 - ch - depth * r.uniform(0.45, 0.7)))
    upts.append((x0 + 0.05, y0 - ch + 0.05))
    und = poly(upts)
    S.add(und, P["under"], grp="under")
    # woodcut gouges in the underside (cream cuts following the taper)
    for k in range(int(w * 2.2)):
        gx = x0 + 0.3 + (w - 0.6) * (k + 0.5) / int(w * 2.2)
        tt = (gx - x0) / w
        dep = un * (0.3 + 0.55 * math.sin(math.pi * tt) ** 0.8)
        L0 = r.uniform(0.35, 0.9) * dep
        S.add(stroke([(gx, y0 - ch - 0.12), (gx + (cx - gx) * 0.08, y0 - ch - L0)], 0.05, 0.004), P["paper_sh"], grp="under")
    # cliff face: angular soil band with strata
    face = poly([(x0, y0 + 0.02), (x1, y0 + 0.02), (x1 - 0.02, y0 - ch), (x0 + 0.02, y0 - ch)])
    face = poly(C.jitter_poly([(x0 + 0.02, y0 - ch), (x1 - 0.02, y0 - ch), (x1, y0 + 0.02), (x0, y0 + 0.02)], 0.06, seed + 3, 0.35))
    S.add(face, P["soil"], grp="face")
    for k, yy in enumerate([y0 - ch * 0.42, y0 - ch * 0.75]):
        band = []
        xs = np.linspace(x0, x1, 14)
        for i, x in enumerate(xs):
            band.append((x, yy + r.uniform(-0.06, 0.06)))
        th = 0.12 + 0.04 * k
        S.add(poly(band + [(x, y - th) for x, y in band[::-1]]), P["soil_sh"], grp="face", hatch=1)
    # vertical hatch strokes on the face (chisel marks)
    for k in range(int(w * 3)):
        gx = x0 + 0.15 + (w - 0.3) * (k + r.random() * 0.5) / int(w * 3)
        S.add(stroke([(gx, y0 - 0.18), (gx + 0.02, y0 - 0.18 - r.uniform(0.2, 0.45))], 0.028, 0.006), INK, grp="face")
    # hanging roots
    for k in range(5):
        gx = x0 + w * (0.12 + 0.19 * k + r.uniform(-0.04, 0.04))
        pts = [(gx, y0 - ch), (gx + 0.08, y0 - ch - 0.35), (gx - 0.05, y0 - ch - 0.7 - r.random() * 0.4)]
        S.add(stroke(C.catmull(pts, False), 0.06, 0.008), INK, grp="under")
    # top surface: chamfered, chiselled rectangle
    tp = [(x0 + 0.35, y0), (x1 - 0.3, y0), (x1, y0 + 0.4), (x1, y1 - 0.3), (x1 - 0.4, y1), (x0 + 0.3, y1), (x0, y1 - 0.45), (x0, y0 + 0.3)]
    top = poly(C.jitter_poly(tp, 0.05, seed + 5, 0.4))
    S.add(top, top_c, grp="top")
    # angular tonal patches so the top is not one flat sheet
    for k in range(int(w * (y1 - y0) / 6)):
        px, py = r.uniform(x0 + 0.8, x1 - 0.8), r.uniform(y0 + 0.6, y1 - 0.6)
        S.add(C.facet_ellipse(px, py, r.uniform(0.5, 1.0), r.uniform(0.25, 0.45), 7, k, 0.2),
              "#E1EBE6" if frost else "#93AE50", grp="top")
    # grass lip overhanging the cliff: zigzag fringe
    fr = [(x0 + 0.3, y0 + 0.06)]
    nz = int(w / 0.22)
    for i in range(nz + 1):
        x = x0 + 0.3 + (w - 0.6) * i / nz
        fr.append((x, y0 - (0.16 if i % 2 else 0.04) - r.uniform(0, 0.06)))
    fr.append((x1 - 0.25, y0 + 0.06))
    S.add(poly(fr), P["frost_sh"] if frost else P["grass_sh"], grp="top")
    if not frost:
        # dirt paths (chiselled bands with stipple)
        for (px0, py0, px1, py1) in (C.PATH_H, C.PATH_V):
            pp = [(px0 + (0.08 if px0 > x0 else 0.02), py0), (px1 - (0.05 if px1 < x1 else 0.02), py0), (px1 - 0.03, py1), (px0 + 0.03, py1)]
            S.add(poly(C.jitter_poly(pp, 0.05, int(px0 * 10), 0.3)), P["path"], grp="path")
        S.add(rect(C.PATH_H[0] + 0.02, C.PATH_H[1], C.PATH_H[2] - 0.02, C.PATH_H[1] + 0.18), P["path_sh"], grp="path")
        for k in range(70):
            if k % 2:
                px, py = r.uniform(C.PATH_H[0] + 0.2, C.PATH_H[2] - 0.2), r.uniform(C.PATH_H[1] + 0.1, C.PATH_H[3] - 0.1)
            else:
                px, py = r.uniform(C.PATH_V[0] + 0.1, C.PATH_V[2] - 0.1), r.uniform(C.PATH_V[1] + 0.1, C.PATH_V[3] - 0.15)
            S.add(circle(px, py, r.uniform(0.012, 0.025)), P["path_sh"] if k % 3 else INK, grp="path")
    # sparse grass ticks on the top (recede)
    for k in range(int(w * (y1 - y0) * 1.6)):
        px, py = r.uniform(x0 + 0.3, x1 - 0.3), r.uniform(y0 + 0.25, y1 - 0.25)
        if not frost and ((C.PATH_H[0] <= px <= C.PATH_H[2] and C.PATH_H[1] - 0.1 <= py <= C.PATH_H[3] + 0.1) or
                          (C.PATH_V[0] - 0.1 <= px <= C.PATH_V[2] + 0.1 and C.PATH_V[1] <= py <= C.PATH_V[3])):
            continue
        S.add(stroke([(px - 0.06, py + 0.05), (px, py), (px + 0.03, py + 0.07)], 0.022, 0.006),
              P["frost_sh"] if frost else P["grass_sh"], grp="top")


def cloud(S, cx, cy, w, h, seed, front=False):
    """Woodcut / ukiyo-e mist band: stacked flat bars with stepped, squared-off ends."""
    r = rr(seed)
    S.begin("cloud", ol=3.0 if front else 2.4)
    rows = 3
    bh = h / rows
    for k in range(rows):
        ww = w * (1.0 - 0.22 * k) * r.uniform(0.85, 1.0)
        ox = r.uniform(-0.25, 0.25) * w * 0.3
        y = cy + k * bh * 0.82
        x0, x1 = cx + ox - ww / 2, cx + ox + ww / 2
        q = bh * 0.5
        bar = poly([(x0 + q, y), (x1 - q * 0.6, y), (x1, y + q), (x1 - q * 0.6, y + bh), (x0 + q, y + bh), (x0, y + q)])
        S.add(bar, P["paper"], grp="b%d" % k)
        S.add(rect(x0 + q * 0.3, y, x1 - q * 0.3, y + bh * 0.3), P["paper_sh"], grp="b%d" % k, hatch=1)
        # engraved swirl lines along the bar
        S.add(stroke([(x0 + q * 1.4, y + bh * 0.62), (x1 - q * 2.2, y + bh * 0.62)], 0.03, 0.006), P["paper_sh"], grp="b%d" % k)


def build():
    S = C.Scene()
    # back clouds
    cloud(S, -9.6, 3.2, 4.2, 0.9, 1)
    cloud(S, 9.4, 4.6, 3.4, 0.75, 2)
    cloud(S, -10.5, -1.6, 2.6, 0.6, 3)
    island(S, C.MAIN, False, 11)
    island(S, C.FROST, True, 12)
    r = rr(5)
    for name, x, y, s, flip in C.place_iter():
        if name.startswith("deco_"):
            with S.at(x, y, 1.0, flip):
                deco(S, name[5:], int(x * 100 + y * 7))
            continue
        hover = 0.45 if name == "wisp" else 0.0
        with S.at(x, y, s):
            ground_shadow(S, SHADOW_W[name] * (0.7 if name == "wisp" else 1.0), x=0.08)
        with S.at(x, y + hover, s, flip):
            SUBJECTS[name](S)
    # front cloud sea
    for i, (cx, cy, w, h) in enumerate([(-11.0, -7.6, 5.5, 1.2), (-5.8, -7.9, 5.0, 1.0), (-1.0, -8.2, 5.4, 1.1),
                                        (4.2, -7.8, 5.2, 1.25), (9.4, -8.0, 5.8, 1.1), (7.2, -4.3, 3.0, 0.7)]):
        cloud(S, cx, cy, w, h, 20 + i, True)
    return S


# ======================================================================================
# compositor
# ======================================================================================
def composite(S, lab):
    ss = C.SS
    h, w = lab.shape
    col = S.col_lut()[lab]
    gx, gy = C.grid()
    # engraved sky: graded teal + horizontal wavy engraving lines, denser toward the top
    t = np.clip((gy - (-8.0)) / 15.0, 0, 1)[..., None]
    sky = C.hexc(P["sky_hi"]) * (1 - t) + C.hexc(P["sky"]) * t
    wav = C.vnoise(h, w, 160, 3)
    per = 9.0 * ss / 2
    rows = np.arange(h, dtype=np.float32)[:, None] + 7 * ss * (wav - 0.5)
    duty = np.clip(0.05 + 0.32 * t[..., 0] ** 1.5, 0, 1)
    sky_line = (np.mod(rows, per) / per) < duty
    sky = np.where(sky_line[..., None], sky * 0.82 + C.hexc("#3E6E78") * 0.18, sky)
    bg = lab == 0
    img = np.where(bg[..., None], sky, col)

    # hatching on shadow-tone pieces
    hatch = S.lut("hatch", 0, np.int32)[lab]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    n1 = C.vnoise(h, w, 50, 7)
    per = 7.0 * ss / 2 * 1.4
    u = (xx + yy) / per + 0.35 * n1
    v = (xx - yy) / per + 0.35 * n1
    taper = C.vnoise(h, w, 30, 9)
    h1 = (np.mod(u, 1.0) < (0.22 + 0.22 * taper)) & (hatch >= 1)
    h2 = (np.mod(v, 1.0) < (0.2 + 0.2 * taper)) & (hatch >= 2)
    ink = C.hexc(INK)
    hm = (h1 | h2)
    img = np.where(hm[..., None], img * 0.25 + ink * 0.75, img)

    # interior lines between groups of the same object
    obj = S.lut("obj", -1, np.int32)[lab]
    gid = {}
    glut = [0]
    for _, a in S.pieces:
        k = (a["obj"], a.get("grp", "body"))
        glut.append(gid.setdefault(k, len(gid) + 1))
    G = np.array(glut, np.int32)[lab]
    edge = np.zeros((h, w), bool)
    for dy, dx in ((1, 0), (0, 1), (1, 1)):
        Gs = C.shift(G, dy, dx)
        Os = C.shift(obj, dy, dx)
        edge |= (G != Gs) & (obj == Os) & (obj >= 0)
    edge_f = C.dilate_dir(edge, 1.0 * ss / 2)
    brk = C.vnoise(h, w, 22, 13)
    edge_f = (edge_f > 0.5) & (brk > 0.18)
    img = np.where(edge_f[..., None], ink, img)

    # object outlines: brush ink, heavy toward lower-right, thin & broken toward the light
    ol = S.obj_lut if False else None
    olw = np.array([o.get("ol", 0) for o in S.objs], np.float32)
    brk2 = C.vnoise(h, w, 18, 21)
    for oi, o in enumerate(S.objs):
        wpx = olw[oi]
        if wpx <= 0:
            continue
        m = obj == oi
        ys, xs = np.nonzero(m)
        if len(xs) == 0:
            continue
        pad = int(wpx * ss * 2 + 6)
        r0, r1 = max(0, ys.min() - pad), min(h, ys.max() + pad + 1)
        c0, c1 = max(0, xs.min() - pad), min(w, xs.max() + pad + 1)
        mc = m[r0:r1, c0:c1]
        below = obj[r0:r1, c0:c1] < oi
        thin_r = 0.6 * ss
        hv = wpx * ss * 1.25
        thin = C.dilate_dir(mc, thin_r) > 0.5
        heavy = C.dilate_dir(C.shift(mc.astype(np.float32), int(hv * 0.3), int(hv * 0.3)), thin_r * 1.2, (hv * 0.7, hv * 0.7)) > 0.5
        ring_h = heavy & below & ~mc
        ring_t = thin & below & ~mc & ~heavy
        ring_t &= brk2[r0:r1, c0:c1] > 0.4
        ring = ring_h | ring_t
        sub = img[r0:r1, c0:c1]
        sub[ring] = ink
    # paper grain + faint fibres over everything
    g1 = C.vnoise(h, w, 3, 31)
    g2 = C.vnoise(h, w, 14, 32, aniso=(0.3, 2.5))
    img = img * (0.95 + 0.05 * g1[..., None]) * (0.97 + 0.03 * g2[..., None])
    return C.downsample(img)


def main():
    S = build()
    lab = C.render_labels(S, "A")
    img = composite(S, lab)
    C.save_png(os.path.join(C.OUT_DIR, "style_A_ink.png"), img)


main()
