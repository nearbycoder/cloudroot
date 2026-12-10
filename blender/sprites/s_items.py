"""Items in cut paper: 256x256 icons (also world drops). Canvas spans [-0.5, 0.5]; items fill ~80%.

Icons are bolder than the world art (bigger pieces, fewer details, stronger value steps) so they
read at 40-64 px. Glowing items: item_glim, item_frost_crystal (faint), item_glowcap,
item_ember_core, item_gloom, item_star_shard.
"""
import math
from lib2d import (sprite, poly, rect, intersect, halfplane, above, below, leftof, rightof, ribbon_pts, zig_pts,
                   FLAT, TINY, DET, MID, OBJ)
import paper_kit as K
from s_nodes import mushroom


def item(name):
    return sprite(name, "items", kind="icon")


def facet_lump(d, sil, base, lit, dark, lit_pts=None, dark_pts=None, lift=OBJ, amp=0.8):
    """Silhouette sheet + a lit upper-left facet + a dark right facet (all clipped)."""
    S = d.cut(sil, amp=amp, seg=30)
    d.add(S, base, lift=lift)
    if lit_pts:
        d.add(intersect(d.cut(lit_pts, amp=amp * 0.6, seg=40), S), lit, lift=FLAT)
    if dark_pts:
        d.add(intersect(d.cut(dark_pts, amp=amp * 0.6, seg=40), S), dark, lift=FLAT)
    return S


def sparkle(d, x, y, r, col="white", lift=TINY):
    d.add(d.star(x, y, r, r * 0.26, 4, 90.0, amp=0.1), col, lift=lift)


ROCK_SIL = [(-0.4, -0.3), (-0.42, 0.0), (-0.22, 0.26), (0.06, 0.32), (0.32, 0.18), (0.42, -0.08), (0.36, -0.3)]
ROCK_LIT = [(-0.44, 0.0), (-0.22, 0.28), (0.07, 0.34), (-0.02, 0.04), (-0.3, -0.06)]
ROCK_DARK = [(0.12, -0.02), (0.33, 0.2), (0.44, -0.08), (0.37, -0.34), (0.06, -0.34)]


# ------------------------------------------------------------------------------------
# raw materials
# ------------------------------------------------------------------------------------
@item("item_wood")
def item_wood(d):
    with d.at(0.0, -0.03, 1.0, rot=16):
        body = d.cut([(-0.3, -0.155), (0.34, -0.155), (0.4, -0.09), (0.41, 0.08), (0.35, 0.155), (-0.3, 0.155)],
                     amp=0.8, seg=40)
        d.add(body, "bark", lift=OBJ)
        d.add(intersect(body, below(-0.045)), "bark2", lift=FLAT, edge=0)
        d.add(d.cut([(-0.12, 0.05), (0.26, 0.04), (0.24, 0.075), (-0.1, 0.085)], amp=0.2), "bark3", lift=FLAT, edge=0)
        d.add(d.rib([(0.1, 0.13), (0.13, 0.21), (0.18, 0.27)], 0.05, 0.035), "bark", lift=DET)
        K.big_leaf(d, (0.17, 0.26), (0.36, 0.34), 0.15, "leaf2", "leaf3", lift=DET, bend=-0.05)
        d.add(d.fac(-0.3, 0.0, 0.1, 0.155, n=10, amp=0.03), "bark2", lift=DET)
        d.add(d.fac(-0.305, 0.004, 0.078, 0.128, n=9, amp=0.03), "plank3", lift=FLAT)
        d.add(d.fac(-0.305, 0.004, 0.044, 0.074, n=8, amp=0.04), "plank1", lift=FLAT, edge=0)
        d.add(d.fac(-0.305, 0.004, 0.016, 0.026, n=6), "plank3", lift=FLAT, edge=0)


@item("item_glim")
def item_glim(d):
    oct_ = [(0.38 * math.cos(math.radians(22.5 + 45 * i)), 0.38 * math.sin(math.radians(22.5 + 45 * i))) for i in range(8)]
    d.add(d.cut(oct_, amp=0.4, seg=200), "glim4", lift=OBJ, glow=("glim1", 0.1, 0.45))
    inner = [(x * 0.8 - 0.02, y * 0.8 + 0.02) for x, y in oct_]
    d.add(d.cut(inner, amp=0.3, seg=200), "glim2", lift=TINY)
    d.add(poly([inner[3], inner[4], inner[5], (-0.02, 0.02)]), "glim1", lift=FLAT, edge=0)
    d.add(poly([inner[1], inner[2], inner[3], (-0.02, 0.02)]), "glim3", lift=FLAT, edge=0)
    d.add(d.star(-0.02, 0.02, 0.2, 0.075, 4, 90.0, amp=0.2), "glim3", lift=DET)
    d.add(d.star(-0.02, 0.02, 0.08, 0.03, 4, 45.0, amp=0.1), "white", lift=FLAT, edge=0)


@item("item_stone")
def item_stone(d):
    facet_lump(d, ROCK_SIL, "rock2", "rock3", "rock4", ROCK_LIT, ROCK_DARK)
    d.add(d.cut([(-0.2, -0.12), (-0.08, -0.2), (-0.12, -0.26)], amp=0.2), "rock4", lift=FLAT, edge=0)
    d.add(poly([(-0.18, 0.18), (-0.06, 0.23), (-0.12, 0.14)]), "white", lift=FLAT, edge=0, a=0.7)


@item("item_coal")
def item_coal(d):
    for i, (cx, cy, r, rot) in enumerate(((-0.16, -0.1, 0.24, 15), (0.16, -0.16, 0.21, -10), (0.04, 0.16, 0.21, 40))):
        pts = [(cx + r * math.cos(math.radians(rot + a)) * k, cy + r * math.sin(math.radians(rot + a)) * k)
               for a, k in ((0, 1.0), (70, 0.82), (130, 1.05), (200, 0.86), (260, 1.0), (315, 0.8))]
        S = d.cut(pts, amp=0.5, seg=40)
        d.add(S, "coal", lift=OBJ if i < 2 else DET)
        d.add(intersect(poly([pts[1], pts[2], pts[3], (cx, cy)]), S), "coal2", lift=FLAT, edge=0.5)
        d.add(intersect(poly([pts[2], pts[3], (cx - r * 0.2, cy + r * 0.1)]), S), "coal3", lift=FLAT, edge=0)
    sparkle(d, -0.24, 0.06, 0.06)
    sparkle(d, 0.22, 0.32, 0.045)


@item("item_fiber")
def item_fiber(d):
    cols = ["leaf1", "leaf2", "leaf3", "leaf2", "leaf1", "leaf3", "leaf4"]
    tips = [(-0.36, 0.3), (-0.24, 0.4), (-0.08, 0.44), (0.08, 0.43), (0.22, 0.38), (0.34, 0.3), (0.0, 0.32)]
    for (tx, ty), c in zip(tips, cols):
        d.add(d.leaf((tx * 0.12, -0.38), (tx, ty), 0.12, bend=-tx * 0.15, amp=0.4), c, lift=DET)
    for (tx, ty), c in (((-0.18, -0.42), "leaf2"), ((0.18, -0.42), "leaf1")):
        d.add(d.leaf((0.0, -0.08), (tx, ty), 0.1, amp=0.3), c, lift=DET)
    band = d.cut([(-0.13, -0.17), (0.13, -0.17), (0.14, -0.04), (-0.14, -0.04)], amp=0.4)
    d.add(band, "rope", lift=MID)
    for x in (-0.07, 0.0, 0.07):
        d.add(poly([(x - 0.012, -0.16), (x + 0.004, -0.16), (x + 0.018, -0.05), (x + 0.002, -0.05)]), "rope2",
              lift=FLAT, edge=0)
    d.add(d.rib([(0.11, -0.12), (0.22, -0.16), (0.26, -0.28)], 0.032, 0.022), "rope", lift=DET)


@item("item_berry")
def item_berry(d):
    d.add(d.rib([(0.0, 0.12), (0.03, 0.26), (0.1, 0.34)], 0.04, 0.03), "bark", lift=DET)
    K.big_leaf(d, (0.06, 0.28), (0.36, 0.38), 0.17, "leaf2", "leaf3", lift=DET, bend=-0.06)
    for (x, y, r) in ((-0.16, -0.02, 0.19), (0.16, 0.0, 0.18), (0.0, -0.24, 0.19)):
        B = d.fac(x, y, r, r, n=9, amp=0.04)
        d.add(B, "berry", lift=OBJ)
        d.add(intersect(B, halfplane(x + r * 0.15, y - r * 0.1, 0.75, -0.66)), "berry2", lift=FLAT, edge=0)
        d.add(d.fac(x - r * 0.38, y + r * 0.36, r * 0.22, r * 0.16, n=6, rot=35), "white", lift=FLAT, edge=0)
    for (x, y) in ((-0.16, 0.15), (0.16, 0.16)):
        d.add(d.star(x, y, 0.05, 0.02, 5, 90.0, amp=0.1), "leaf1", lift=TINY)


@item("item_petal")
def item_petal(d):
    K.big_leaf(d, (0.12, -0.34), (0.34, 0.22), 0.3, "pink", "pink2", lift=DET, bend=-0.06)
    d.add(d.leaf((-0.04, -0.4), (-0.14, 0.38), 0.44, bend=0.08, amp=0.6), "pink2", lift=OBJ)
    d.add(d.leaf((-0.03, -0.36), (-0.13, 0.32), 0.34, bend=0.08, amp=0.5), "pink", lift=FLAT)
    d.add(d.leaf((-0.05, -0.3), (-0.12, 0.2), 0.05, bend=0.04, amp=0.2), "pink2", lift=FLAT, edge=0)
    d.add(d.leaf((-0.2, -0.04), (-0.22, 0.2), 0.06, amp=0.2), "white", lift=FLAT, edge=0, a=0.8)


def ore_rock(d):
    return facet_lump(d, ROCK_SIL, "rock2", "rock3", "rock4", ROCK_LIT, ROCK_DARK)


@item("item_iron_ore")
def item_iron_ore(d):
    ore_rock(d)
    for (cx, cy, s, rot) in ((-0.18, 0.08, 0.13, 20), (0.12, -0.12, 0.14, -30), (0.18, 0.16, 0.09, 60),
                             (-0.22, -0.18, 0.09, 0), (0.0, 0.0, 0.07, 100)):
        K.chip(d, cx, cy, s, "rust", rot, 3, "rust2", lift=DET)
    sparkle(d, -0.34, 0.26, 0.06)


@item("item_gold_ore")
def item_gold_ore(d):
    ore_rock(d)
    for (cx, cy, s, rot, n) in ((-0.16, -0.12, 0.13, 10, 4), (0.14, -0.08, 0.12, -20, 3), (-0.06, 0.14, 0.11, 35, 4),
                                (0.22, 0.14, 0.08, 5, 3)):
        K.chip(d, cx, cy, s, "gold", rot, n, "gold2", lift=DET)
    sparkle(d, -0.32, 0.24, 0.07, "gold3")
    sparkle(d, 0.32, 0.3, 0.05)


@item("item_sand")
def item_sand(d):
    sil = [(-0.44, -0.32), (-0.36, -0.16), (-0.2, 0.06), (-0.1, 0.14), (0.0, 0.26), (0.12, 0.16), (0.22, 0.1),
           (0.36, -0.12), (0.44, -0.32)]
    S = d.cut(sil, amp=0.6, seg=36)
    d.add(S, "sand1", lift=OBJ)
    d.add(intersect(S, poly([(0.0, 0.3), (0.5, -0.36), (0.04, -0.36)])), "sand2", lift=FLAT, edge=0)
    d.add(intersect(S, poly([(0.0, 0.3), (-0.5, -0.2), (-0.3, -0.04)])), "sand3", lift=FLAT, edge=0)
    for (y, x0, x1) in ((-0.06, -0.16, -0.02), (-0.2, -0.32, -0.08), (-0.14, 0.1, 0.24)):
        d.add(d.cut([(x0, y), (x1, y + 0.01), (x1 - 0.02, y + 0.03), (x0 + 0.02, y + 0.025)], amp=0.2), "sand2",
              lift=FLAT, edge=0)
    with d.at(0.24, -0.3, 1.25, rot=-12):
        pts = [(0.0, 0.0)] + [(0.12 * math.cos(math.radians(a)), 0.12 * math.sin(math.radians(a)))
                              for a in range(10, 175, 18)]
        d.add(d.cut(pts, amp=0.3, seg=60), "pink", lift=DET)
        for a in (45, 75, 105, 135):
            d.add(poly([(0.0, 0.0), (0.11 * math.cos(math.radians(a - 3)), 0.11 * math.sin(math.radians(a - 3))),
                        (0.11 * math.cos(math.radians(a + 3)), 0.11 * math.sin(math.radians(a + 3)))]), "pink2",
                  lift=FLAT, edge=0)


@item("item_sunfruit")
def item_sunfruit(d):
    F = d.fac(0.0, -0.06, 0.33, 0.31, n=11, amp=0.03)
    d.add(F, "sunfruit", lift=OBJ)
    d.add(intersect(F, halfplane(0.06, -0.06, 0.8, -0.6)), "sunfruit2", lift=FLAT, edge=0)
    for a in (-30, 0, 30):
        x = 0.24 * math.sin(math.radians(a))
        d.add(intersect(d.cut(ribbon_pts([(x * 0.6, 0.18), (x, -0.06), (x * 0.6, -0.3)], 0.014), amp=0.1), F),
              "sunfruit2", lift=FLAT, edge=0)
    d.add(d.fac(-0.15, 0.08, 0.08, 0.05, n=6, rot=35), "warm", lift=FLAT, edge=0)
    d.add(d.star(0.0, 0.25, 0.12, 0.055, 6, 90.0), "sun", lift=DET)
    K.big_leaf(d, (-0.02, 0.24), (-0.24, 0.4), 0.12, "cactus3", "cactus1", lift=DET, bend=0.04)
    K.big_leaf(d, (0.02, 0.24), (0.24, 0.42), 0.12, "cactus1", "cactus3", lift=DET, bend=-0.04)


@item("item_frost_crystal")
def item_frost_crystal(d):
    g = ("ice1", 0.1, 0.3)
    K.shard(d, -0.18, -0.36, 0.11, 0.54, 20, "ice1", "ice2", "ice3", lift=DET, glow=g)
    K.shard(d, 0.19, -0.36, 0.11, 0.52, -20, "ice1", "ice2", "ice3", lift=DET, glow=g)
    K.shard(d, 0.0, -0.38, 0.15, 0.8, 0, "ice1", "ice2", "ice3", lift=OBJ, glow=g)
    sparkle(d, -0.28, 0.26, 0.07)
    sparkle(d, 0.3, 0.14, 0.05)


@item("item_mushroom")
def item_mushroom(d):
    mushroom(d, 0.0, -0.4, 0.3, 0.38, 0.38, lift=OBJ, bumps=6)


@item("item_clay")
def item_clay(d):
    sil = [(-0.38, -0.24), (-0.34, 0.1), (-0.12, 0.3), (0.18, 0.28), (0.4, 0.04), (0.34, -0.26), (0.0, -0.34)]
    S = facet_lump(d, sil, "clay1", "clay3", "clay2",
                   [(-0.4, 0.1), (-0.12, 0.34), (0.0, 0.1), (-0.26, -0.04)],
                   [(0.1, -0.06), (0.42, 0.06), (0.36, -0.3), (0.02, -0.36)])
    for (y, x0, x1) in ((-0.12, -0.3, 0.06), (0.0, -0.22, 0.28), (0.12, -0.04, 0.3)):
        d.add(intersect(d.cut([(x0, y), (x1, y + 0.02), (x1, y + 0.045), (x0, y + 0.03)], amp=0.2), S), "clay2",
              lift=FLAT, edge=0)
    d.add(d.fac(-0.12, 0.16, 0.06, 0.04, n=7, rot=20), "clay2", lift=FLAT, edge=0)


@item("item_glowcap")
def item_glowcap(d):
    d.glow(0.0, 0.0, 0.5, "tglow", a=0.32)
    mushroom(d, 0.0, -0.4, 0.28, 0.36, 0.36, cap="tglow", cap2="teal1", spot="tglow2", lift=OBJ, bumps=6,
             glow=("tglow", 0.1, 0.4))
    for (x, y, r) in ((-0.34, 0.28, 0.04), (0.34, 0.32, 0.05), (0.3, -0.12, 0.035)):
        sparkle(d, x, y, r, "tglow2")


@item("item_obsidian")
def item_obsidian(d):
    pts = [(-0.08, -0.4), (0.26, -0.26), (0.36, 0.08), (0.1, 0.42), (-0.28, 0.2), (-0.34, -0.12)]
    S = d.cut(pts, amp=0.5, seg=40)
    d.add(S, "obs1", lift=OBJ)
    c = (0.02, 0.04)
    cols = ("obs2", "obs3", "obs3", "obs2", "obs1", "obs1")
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        if cols[i] != "obs1":
            d.add(intersect(poly([a, b, c]), S), cols[i], lift=FLAT, edge=0.5)
    d.add(poly([(-0.26, 0.16), (-0.22, 0.1), (0.06, 0.34), (0.06, 0.4)]), "obs4", lift=FLAT, edge=0)
    sparkle(d, -0.28, 0.3, 0.07, "obs4")


@item("item_ember_core")
def item_ember_core(d):
    d.glow(0.0, 0.0, 0.5, "eorange", a=0.45)
    O = d.fac(0.0, 0.0, 0.31, 0.31, n=8, amp=0.02, rot=22.5)
    d.add(O, "ered", lift=OBJ, glow=("eorange", 0.08, 0.4))
    d.add(intersect(O, halfplane(0.05, -0.05, 0.75, -0.66)), "ered2", lift=FLAT, edge=0)
    d.add(d.fac(-0.03, 0.03, 0.21, 0.2, n=7, amp=0.04, rot=10), "eorange", lift=TINY)
    d.add(d.fac(-0.05, 0.05, 0.12, 0.11, n=6, amp=0.05, rot=30), "eyellow", lift=FLAT)
    d.add(d.fac(-0.07, 0.07, 0.05, 0.045, n=5), "ehot", lift=FLAT, edge=0)
    sparkle(d, 0.3, 0.3, 0.065, "ehot")
    sparkle(d, -0.32, -0.28, 0.045, "ehot")


@item("item_gloom")
def item_gloom(d):
    d.glow(0.0, -0.05, 0.48, "gloom3", a=0.4)
    n = 14
    pts = []
    for i in range(n + 1):
        a = math.radians(200 + 300 * i / n)          # round bottom
        pts.append((0.27 * math.cos(a), -0.1 + 0.26 * math.sin(a)))
    pts = pts + [(0.2, 0.06), (0.16, 0.24), (0.06, 0.42), (0.02, 0.22), (-0.14, 0.12)]
    B = d.cut(pts, amp=0.4, seg=50)
    d.add(B, "gloom1", lift=OBJ)
    d.add(intersect(B, halfplane(0.06, -0.1, 0.75, -0.66)), "gloom2", lift=FLAT, edge=0)
    d.add(intersect(d.cut(ribbon_pts([(-0.2, -0.02), (-0.06, 0.12), (0.06, 0.34)], 0.04, 0.0), amp=0.2), B), "gloom3",
          lift=FLAT, edge=0)
    for x in (-0.09, 0.09):
        d.add(d.fac(x, -0.1, 0.045, 0.055, n=7), "gloom_eye", lift=TINY, glow=("gloom_eye", 0.06, 0.5))
        d.add(d.fac(x - 0.012, -0.08, 0.014, 0.014, n=5), "white", lift=FLAT, edge=0)
    sparkle(d, 0.3, -0.26, 0.05, "gloom_eye2")
    sparkle(d, -0.32, 0.22, 0.04, "gloom_eye2")


@item("item_star_shard")
def item_star_shard(d):
    d.glow(0.0, 0.0, 0.5, "star1", a=0.38)
    st = d.star(0.0, -0.02, 0.4, 0.18, 5, 100.0, amp=0.3)
    S = intersect(st, halfplane(0.18, -0.12, -0.9, 0.35))     # broken corner
    d.add(S, "star1", lift=OBJ, glow=("star1", 0.08, 0.4))
    d.add(intersect(S, halfplane(0.0, -0.02, 0.8, -0.6)), "star2", lift=FLAT, edge=0)
    d.add(d.star(-0.02, -0.02, 0.13, 0.06, 5, 100.0, amp=0.1), "star3", lift=FLAT)
    d.add(d.cut(ribbon_pts([(-0.08, 0.1), (-0.02, 0.3)], 0.02, 0.0), amp=0.1), "white", lift=FLAT, edge=0)
    sparkle(d, 0.3, 0.3, 0.07)
    sparkle(d, -0.34, -0.3, 0.05)


# ------------------------------------------------------------------------------------
# crafted
# ------------------------------------------------------------------------------------
def box3(d, x0, y0, w, h, depth, col, top, side, lift=DET):
    """3/4 view paper box: front, top and right faces pasted as separate sheets."""
    dx, dy = depth * 0.45, depth * 0.55
    allp = d.cut([(x0, y0), (x0 + w, y0), (x0 + w + dx, y0 + dy), (x0 + w + dx, y0 + h + dy), (x0 + dx, y0 + h + dy),
                  (x0, y0 + h)], amp=0.5, seg=40)
    d.add(allp, col, lift=lift)
    d.add(poly([(x0, y0 + h), (x0 + w, y0 + h), (x0 + w + dx, y0 + h + dy), (x0 + dx, y0 + h + dy)]), top, lift=FLAT,
          edge=0.6)
    d.add(poly([(x0 + w, y0), (x0 + w + dx, y0 + dy), (x0 + w + dx, y0 + h + dy), (x0 + w, y0 + h)]), side, lift=FLAT,
          edge=0)
    return allp


@item("item_brick")
def item_brick(d):
    for i, (x, y) in enumerate(((-0.38, -0.34), (-0.04, -0.34), (-0.22, -0.06))):
        box3(d, x, y, 0.32, 0.2, 0.24, "brick1", "brick3", "brick2", lift=OBJ if i < 2 else MID)
        d.add(poly([(x + 0.04, y + 0.05), (x + 0.14, y + 0.05), (x + 0.13, y + 0.07), (x + 0.05, y + 0.07)]), "brick2",
              lift=FLAT, edge=0)


def ingot(d, col, top, side, stamp=None):
    topf = [(-0.35, 0.02), (0.25, 0.02), (0.34, 0.18), (-0.22, 0.18)]
    sidef = [(0.3, -0.22), (0.42, -0.06), (0.34, 0.18), (0.25, 0.02)]
    S = d.cut([(-0.4, -0.22), (0.3, -0.22), (0.42, -0.06), (0.34, 0.18), (-0.22, 0.18), (-0.35, 0.02)], amp=0.5,
              seg=40)
    d.add(S, col, lift=OBJ)
    d.add(poly(topf), top, lift=FLAT, edge=0.8)
    d.add(poly(sidef), side, lift=FLAT, edge=0)
    d.add(poly([(-0.3, 0.05), (-0.25, 0.05), (-0.16, 0.15), (-0.21, 0.15)]), "white", lift=FLAT, edge=0, a=0.85)
    if stamp:
        with d.at(0.02, 0.1, 1.0, sy=0.6):
            d.add(d.star(0.0, 0.0, 0.07, 0.032, 5, 90.0, amp=0.1), stamp, lift=FLAT, edge=0)


@item("item_iron_ingot")
def item_iron_ingot(d):
    with d.at(0.0, -0.02, 1.08):
        ingot(d, "metal1", "metal3", "metal2")


@item("item_gold_ingot")
def item_gold_ingot(d):
    with d.at(0.0, -0.02, 1.08):
        ingot(d, "gold", "gold3", "gold2", stamp="gold2")
    sparkle(d, 0.32, 0.26, 0.065)


@item("item_steel")
def item_steel(d):
    with d.at(0.0, -0.02, 1.08):
        ingot(d, "steel1", "steel3", "steel2")
        d.add(d.cut([(-0.22, -0.11), (0.14, -0.11), (0.14, -0.085), (-0.22, -0.085)], amp=0.1), "steel2", lift=FLAT,
              edge=0)


@item("item_glass")
def item_glass(d):
    body = [(-0.22, -0.4), (0.22, -0.4), (0.26, -0.3), (0.26, 0.0), (0.1, 0.13), (0.09, 0.27), (-0.09, 0.27),
            (-0.1, 0.13), (-0.26, 0.0), (-0.26, -0.3)]
    S = d.cut(body, amp=0.5, seg=40)
    d.add(S, "glass", lift=OBJ)
    d.add(intersect(S, below(-0.12)), "glass2", lift=FLAT, edge=0)
    d.add(intersect(S, poly([(0.12, -0.4), (0.3, -0.4), (0.3, 0.02), (0.12, 0.12)])), "glass2", lift=FLAT, edge=0)
    d.add(d.cut([(-0.19, -0.3), (-0.12, -0.3), (-0.12, -0.02), (-0.19, 0.03)], amp=0.2), "white", lift=FLAT, edge=0)
    d.add(d.cut([(-0.1, 0.24), (0.1, 0.24), (0.1, 0.28), (-0.1, 0.28)], amp=0.2), "glass2", lift=TINY)
    cork = d.cut([(-0.08, 0.26), (0.08, 0.26), (0.085, 0.4), (-0.085, 0.4)], amp=0.4)
    d.add(cork, "plank1", lift=DET)
    d.add(intersect(cork, rightof(0.03)), "plank2", lift=FLAT, edge=0)


@item("item_thread")
def item_thread(d):
    d.add(d.fac(0.0, -0.31, 0.3, 0.08, n=10), "plank2", lift=OBJ)
    body = d.cut([(-0.22, -0.3), (0.22, -0.3), (0.22, 0.26), (-0.22, 0.26)], amp=0.6)
    d.add(body, "red", lift=DET)
    d.add(intersect(body, rightof(0.1)), "red2", lift=FLAT, edge=0)
    for i in range(8):
        y = -0.25 + i * 0.065
        d.add(intersect(d.cut([(-0.22, y), (0.22, y + 0.025), (0.22, y + 0.038), (-0.22, y + 0.013)], amp=0.1), body),
              "red2", lift=FLAT, edge=0)
    d.add(d.cut([(-0.16, -0.24), (-0.11, -0.24), (-0.11, 0.2), (-0.16, 0.2)], amp=0.2), "coral", lift=FLAT, edge=0)
    d.add(d.fac(0.0, 0.27, 0.3, 0.08, n=10), "plank1", lift=DET)
    d.add(d.fac(0.0, 0.275, 0.2, 0.05, n=9), "plank3", lift=FLAT)
    d.add(d.fac(0.0, 0.275, 0.06, 0.02, n=6), "plank2", lift=FLAT, edge=0)
    d.add(d.rib([(0.2, -0.04), (0.33, -0.1), (0.3, -0.24), (0.4, -0.38)], 0.028, 0.02), "red", lift=TINY)


@item("item_gear")
def item_gear(d):
    n = 8
    pts = []
    for i in range(n):
        a = 360.0 * i / n + 8
        for (da, r) in ((-12, 0.4), (12, 0.4), (18, 0.29), (45 - 18, 0.29)):
            pts.append((r * math.cos(math.radians(a + da)), r * math.sin(math.radians(a + da))))
    G = d.cut(pts, amp=0.4, seg=200)
    d.add(G, "metal1", lift=OBJ)
    d.add(intersect(G, halfplane(0.04, -0.04, 0.75, -0.66)), "metal2", lift=FLAT, edge=0)
    d.add(d.fac(0.0, 0.0, 0.2, 0.2, n=12), "metal3", lift=FLAT)
    d.add(d.fac(0.0, 0.0, 0.11, 0.11, n=8, rot=22.5), "metal2", lift=FLAT)
    d.add(d.fac(0.0, 0.0, 0.06, 0.06, n=6), "metal4", lift=FLAT, edge=0)


@item("item_jam")
def item_jam(d):
    jar = d.cut([(-0.27, -0.38), (0.27, -0.38), (0.29, -0.3), (0.29, 0.14), (-0.29, 0.14), (-0.29, -0.3)], amp=0.5)
    d.add(jar, "glass", lift=OBJ)
    fill = d.cut([(-0.24, -0.35), (0.24, -0.35), (0.25, 0.08), (-0.25, 0.08)], amp=0.4)
    d.add(fill, "jam", lift=FLAT)
    d.add(intersect(fill, rightof(0.1)), "berry2", lift=FLAT, edge=0)
    d.add(d.cut([(-0.17, -0.22), (0.17, -0.22), (0.17, -0.02), (-0.17, -0.02)], amp=0.4), "linen", lift=DET)
    K.berry(d, 0.0, -0.12, 0.055, lift=TINY)
    d.add(d.cut([(-0.24, -0.3), (-0.19, -0.3), (-0.19, 0.04), (-0.24, 0.04)], amp=0.2), "white", lift=FLAT, edge=0,
          a=0.8)
    lid = [(-0.25, 0.27), (0.25, 0.27)] + zig_pts((0.33, 0.1), (-0.33, 0.1), 6, 0.05, seed=3, jit=0.1)
    L = d.cut(lid, amp=0.3, seg=60)
    d.add(L, "red", lift=DET)
    for i in range(4):
        x0 = -0.24 + i * 0.14
        d.add(intersect(L, poly([(x0, 0.0), (x0 + 0.06, 0.0), (x0 + 0.05, 0.4), (x0 + 0.0, 0.4)])), "linen", lift=FLAT,
              edge=0)
    d.add(d.cut([(-0.31, 0.15), (0.31, 0.15), (0.3, 0.19), (-0.3, 0.19)], amp=0.2), "rope", lift=TINY)
    d.add(d.rib([(0.2, 0.17), (0.3, 0.1), (0.33, 0.0)], 0.022, 0.016), "rope", lift=TINY)
    d.add(d.fac(0.0, 0.3, 0.06, 0.035, n=7), "red2", lift=TINY)


@item("item_stew")
def item_stew(d):
    for x, ph in ((-0.1, 0.0), (0.1, 1.0)):
        path = [(x + 0.04 * math.sin(t * 3.0 + ph), 0.12 + t * 0.26) for t in [i / 6 for i in range(7)]]
        d.add(d.cut(ribbon_pts(path, 0.035, 0.008), amp=0.2), "white", lift=TINY, a=0.85)
    n = 12
    bowl = [(0.42 * math.cos(math.radians(180 + 180 * i / n)), -0.02 + 0.38 * math.sin(math.radians(180 + 180 * i / n)))
            for i in range(n + 1)]
    B = d.cut(bowl, amp=0.5, seg=40)
    d.add(B, "blue", lift=OBJ)
    d.add(intersect(B, halfplane(0.1, -0.2, 0.75, -0.66)), "blue2", lift=FLAT, edge=0)
    d.add(intersect(B, rect(-1, -0.25, 1, -0.19)), "linen", lift=FLAT, edge=0)
    d.add(d.fac(0.0, -0.02, 0.43, 0.11, n=14), "linen", lift=DET)
    d.add(d.fac(0.0, -0.01, 0.37, 0.08, n=13), "stew", lift=FLAT)
    for (x, y, c) in ((-0.17, 0.0, "sunfruit"), (0.1, 0.02, "sunfruit"), (0.0, -0.035, "leaf3"), (0.22, -0.015, "leaf2"),
                      (-0.05, 0.03, "warm")):
        d.add(d.fac(x, y, 0.04, 0.025, n=5, rot=x * 300), c, lift=TINY)
