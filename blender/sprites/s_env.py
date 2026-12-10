"""Environment in cut paper: bridge, island roots, clouds, FX and ground decorations.

Decorations (deco_*, pebbles) recede: biome-ground colours (matching Island.cs paper palettes),
low contrast, flat lifts and only a faint drop shadow. Clouds carry no drop shadow; FX are white /
greyscale for tinting. deco_ember_b has a tiny lava glow.
"""
import math
from lib2d import (sprite, poly, rect, Shape, intersect, halfplane, above, below, ribbon_pts, facet_pts, leaf_pts,
                   zig_pts, FLAT, TINY, DET, MID, OBJ)
import paper_kit as K


# ------------------------------------------------------------------------------------
# bridge (cardboard)
# ------------------------------------------------------------------------------------
@sprite("bridge_plank", "env", pivot="center")
def bridge_plank(d):
    P = d.cut([(-0.565, -0.135), (0.565, -0.135), (0.565, 0.135), (-0.565, 0.135)], amp=0.8, seg=40)
    d.add(P, "card", lift=MID)
    d.add(intersect(P, below(-0.07)), "card2", lift=FLAT, edge=0)
    for (x0, x1, y) in ((-0.44, 0.1, 0.03), (-0.2, 0.46, -0.02), (0.06, 0.42, 0.075), (-0.5, -0.2, 0.08)):
        d.add(d.cut([(x0, y), (x1, y + 0.006), (x1, y + 0.02), (x0, y + 0.014)], amp=0.1), "card3", lift=FLAT, edge=0)
    for x in (-0.5, 0.5):
        for y in (-0.05, 0.065):
            d.add(d.fac(x, y, 0.018, 0.018, n=6), "metal4", lift=FLAT, edge=0.4)


@sprite("bridge_post", "env")
def bridge_post(d):
    P = d.cut([(-0.065, 0.0), (0.065, 0.0), (0.06, 0.38), (0.0, 0.43), (-0.06, 0.38)], amp=0.5)
    d.add(P, "card2", lift=MID)
    d.add(intersect(P, halfplane(0.015, 0.2, 1.0, 0.0)), "plank2", lift=FLAT, edge=0)
    d.add(poly([(-0.045, 0.06), (-0.03, 0.06), (-0.03, 0.3), (-0.045, 0.3)]), "card3", lift=FLAT, edge=0)
    for y in (0.24, 0.3):
        R = d.cut([(-0.08, y - 0.024), (0.08, y - 0.02), (0.08, y + 0.024), (-0.08, y + 0.02)], amp=0.2)
        d.add(R, "rope", lift=TINY)
        d.add(intersect(R, halfplane(0.03, y, 1.0, 0.0)), "rope2", lift=FLAT, edge=0)


# ------------------------------------------------------------------------------------
# island roots: short dangling paper vines, pivot at the top centre (hard top edge at y = 0)
# ------------------------------------------------------------------------------------
def roots(d, seed, strands, leaves):
    rr = K.R(seed)
    for (x0, y1, w, sway, col) in strands:
        path = [(x0, 0.06), (x0 + sway * 0.5, y1 * 0.35), (x0 - sway * 0.3, y1 * 0.7), (x0 + sway * 0.6, y1)]
        d.add(d.rib(path, w, 0.0, tip=True, amp=0.5), col, lift=DET)
        k = rr.choice((1, 2))
        px, py = path[k]
        side = 1 if sway >= 0 else -1
        d.add(d.rib([(px, py), (px + side * 0.07, py - 0.05), (px + side * 0.1, py - 0.13)], w * 0.45, 0.0, tip=True,
                    amp=0.3), col, lift=TINY)
    for (x, y, ang, s, col) in leaves:
        a = math.radians(ang)
        K.big_leaf(d, (x, y), (x + math.cos(a) * s, y + math.sin(a) * s), s * 0.5, col, "leaf3", lift=TINY)
    # torn soil strip under the keel line
    strip = [(-0.3, 0.06), (0.3, 0.06)] + zig_pts((0.3, -0.06), (-0.3, -0.06), 6, 0.05, seed=seed, jit=0.3)
    d.add(d.cut(strip, amp=0.4, seg=60), "plum1", lift=DET)


@sprite("roots_a", "env", pivot="top")
def roots_a(d):
    roots(d, 1, [(-0.14, -0.86, 0.06, -0.06, "plum3"), (0.05, -0.98, 0.07, 0.07, "bark2"),
                 (0.19, -0.66, 0.05, 0.05, "plum3")],
          [(-0.17, -0.44, 200, 0.12, "leaf2"), (0.1, -0.6, -20, 0.13, "leaf1")])


@sprite("roots_b", "env", pivot="top")
def roots_b(d):
    roots(d, 2, [(-0.1, -0.74, 0.06, 0.08, "bark2"), (0.12, -0.92, 0.065, -0.05, "plum3")],
          [(-0.05, -0.38, 210, 0.11, "leaf2"), (0.1, -0.7, -30, 0.12, "leaf1")])


@sprite("roots_c", "env", pivot="top")
def roots_c(d):
    roots(d, 3, [(-0.18, -0.68, 0.05, -0.05, "plum3"), (-0.02, -0.96, 0.07, 0.04, "bark2"),
                 (0.16, -0.8, 0.055, 0.08, "plum3")],
          [(-0.2, -0.5, 200, 0.1, "leaf1"), (0.2, -0.46, -15, 0.12, "leaf2"), (0.0, -0.8, 220, 0.1, "leaf2")])


# ------------------------------------------------------------------------------------
# ground decorations (low contrast, flat)
# ------------------------------------------------------------------------------------
def deco(name):
    return sprite(name, "deco", kind="deco")


def tuft(d, x, w, h, n, col, seed, lift=TINY):
    d.add(d.cut(K.spiky(x, w, h, n, seed=seed, valley=0.3, lean=0.25, jit=0.15), amp=0.2, seg=60), col, lift=lift)


@deco("deco_meadow")
def deco_meadow(d):
    tuft(d, -0.03, 0.16, 0.24, 4, "#2F8A4C", 1)
    tuft(d, 0.05, 0.12, 0.17, 3, "#68BE5C", 2)


@deco("deco_meadow_b")
def deco_meadow_b(d):
    tuft(d, -0.05, 0.14, 0.18, 3, "#2F8A4C", 3)
    for (x, y, a) in ((0.03, 0.08, 20), (0.11, 0.1, -30), (0.07, 0.15, 80)):
        d.add(d.leaf((0.07, 0.1), (0.07 + 0.06 * math.cos(math.radians(a + 90)) + (x - 0.07),
                                   0.1 + 0.06 * math.sin(math.radians(a + 90)) + (y - 0.1)), 0.05, amp=0.1), "#68BE5C",
              lift=TINY)


@deco("deco_meadow_flower")
def deco_meadow_flower(d):
    tuft(d, 0.0, 0.12, 0.12, 3, "#2F8A4C", 4)
    for (x, y) in ((-0.05, 0.17), (0.07, 0.13)):
        d.add(d.rib([(x, 0.0), (x, y)], 0.016, 0.012), "#2F8A4C", lift=FLAT)
        K.petal_flower(d, x, y, 0.045, "cream", "sun", 5, 90.0, lift=TINY)


@deco("deco_meadow_flower_b")
def deco_meadow_flower_b(d):
    tuft(d, 0.0, 0.13, 0.13, 3, "#2F8A4C", 5)
    for (x, y, c) in ((-0.07, 0.15, "pink"), (0.02, 0.2, "sun"), (0.09, 0.13, "pink")):
        d.add(d.rib([(x, 0.0), (x, y)], 0.015, 0.012), "#2F8A4C", lift=FLAT)
        K.petal_flower(d, x, y, 0.035, c, "cream" if c == "sun" else "sun", 4, 45.0, lift=TINY)


@deco("deco_frost")
def deco_frost(d):
    tuft(d, 0.0, 0.1, 0.18, 3, "pine2", 6)
    d.add(K.scallop_strip(d, -0.15, 0.17, 0.05, 0.05, 0.0, seed=6, drop=0.5), "#D6E8F4", lift=TINY)
    d.add(d.cut([(0.02, 0.0), (0.17, 0.0), (0.15, 0.035), (0.04, 0.03)], amp=0.1), "#BFD8EA", lift=FLAT, edge=0)


@deco("deco_frost_b")
def deco_frost_b(d):
    for (x, h, w, t) in ((-0.08, 0.16, 0.035, 18), (0.06, 0.13, 0.03, -20), (0.0, 0.24, 0.045, 0)):
        K.shard(d, x, 0.0, w, h, t, "#BFE6F6", "#A9C3DA", "#EEF6FB", lift=TINY, slit=False)


@deco("deco_dunes")
def deco_dunes(d):
    tuft(d, 0.0, 0.15, 0.24, 4, "#D9A24F", 7)
    tuft(d, 0.05, 0.1, 0.15, 3, "#F8DA98", 8)


@deco("deco_dunes_b")
def deco_dunes_b(d):
    with d.at(0.0, 0.0):
        pts = [(0.0, 0.0)] + [(0.13 * math.cos(math.radians(a)), 0.13 * math.sin(math.radians(a)))
                              for a in range(12, 175, 18)]
        S = d.cut(pts, amp=0.2, seg=60)
        d.add(S, "#F6C7A6", lift=TINY)
        for a in (40, 70, 100, 130):
            d.add(poly([(0.0, 0.0), (0.12 * math.cos(math.radians(a - 3)), 0.12 * math.sin(math.radians(a - 3))),
                        (0.12 * math.cos(math.radians(a + 3)), 0.12 * math.sin(math.radians(a + 3)))]), "#E0A385",
                  lift=FLAT, edge=0)


@deco("deco_mire")
def deco_mire(d):
    d.add(K.scallop_strip(d, -0.17, 0.2, 0.09, 0.055, 0.0, seed=9, drop=0.6), "#3A6E55", lift=TINY)
    d.add(K.scallop_strip(d, -0.1, 0.13, 0.06, 0.045, 0.0, seed=10, drop=0.6), "#6BAA72", lift=TINY)
    for (x, y) in ((-0.06, 0.1), (0.05, 0.13)):
        d.add(d.fac(x, y, 0.012, 0.012, n=5), "acid3", lift=FLAT, edge=0)


@deco("deco_mire_b")
def deco_mire_b(d):
    P = d.fac(0.0, 0.05, 0.2, 0.07, n=14)
    S = intersect(P, Shape([[(0.0, 0.05), (-0.4, 0.5), (-0.4, -0.5), (0.4, -0.5), (0.4, 0.07)]]))
    d.add(S, "#6BAA72", lift=TINY)
    d.add(intersect(S, below(0.03)), "#4F8F6C", lift=FLAT, edge=0)
    K.petal_flower(d, -0.05, 0.09, 0.06, "pink", "sun", 5, 90.0, lift=TINY)


@deco("deco_ember")
def deco_ember(d):
    tuft(d, 0.0, 0.14, 0.2, 4, "#3B3542", 11)
    tuft(d, 0.05, 0.09, 0.13, 3, "#6A6170", 12)


@deco("deco_ember_b")
def deco_ember_b(d):
    d.glow(0.0, 0.06, 0.16, "eorange", a=0.3)
    S = d.cut([(-0.12, 0.0), (0.12, 0.0), (0.13, 0.08), (0.03, 0.14), (-0.1, 0.11)], amp=0.2)
    d.add(S, "#3B3542", lift=TINY)
    d.add(intersect(S, halfplane(-0.02, 0.1, -0.6, 0.8)), "#6A6170", lift=FLAT, edge=0)
    path = [(-0.06, 0.03), (-0.01, 0.07), (0.05, 0.05), (0.09, 0.09)]
    d.add(d.cut(ribbon_pts(path, 0.02, 0.012), amp=0.1), "ered", lift=FLAT, edge=0, glow=("eorange", 0.04, 0.4))
    d.add(d.cut(ribbon_pts(path, 0.008, 0.005), amp=0.05), "eyellow", lift=FLAT, edge=0)


PEB, PEB2, PEB3 = "#A7A2B4", "#8E88A0", "#C3BFCC"


@deco("pebble")
def pebble(d):
    S = d.cut([(-0.11, 0.0), (0.1, 0.0), (0.12, 0.06), (0.02, 0.11), (-0.09, 0.09)], amp=0.2)
    d.add(S, PEB, lift=TINY)
    d.add(intersect(S, above(0.06)), PEB3, lift=FLAT)
    d.add(intersect(S, halfplane(0.05, 0.03, 1.0, -0.3)), PEB2, lift=FLAT, edge=0)


@deco("pebble_b")
def pebble_b(d):
    for (x, s_) in ((-0.07, 1.0), (0.08, 0.7)):
        S = d.cut([(x - 0.08 * s_, 0.0), (x + 0.08 * s_, 0.0), (x + 0.07 * s_, 0.07 * s_), (x - 0.06 * s_, 0.09 * s_)],
                  amp=0.2)
        d.add(S, PEB2 if s_ < 1 else PEB, lift=TINY)
        d.add(intersect(S, above(0.055 * s_)), PEB3, lift=FLAT)


# ------------------------------------------------------------------------------------
# clouds: stacked scalloped strips, white over lilac, no drop shadow
# ------------------------------------------------------------------------------------
def paper_cloud(d, layers, stripe=None):
    """Stacked scalloped paper strips with flat bottoms, back (lilac) to front (white)."""
    for i, (x0, x1, y, r, bottom, col) in enumerate(layers):
        d.add(K.scallop_strip(d, x0, x1, y, r, bottom, seed=31 + i * 7), col, lift=MID, jit=0.3)
    if stripe:
        x0, x1, y0, y1 = stripe
        d.add(d.cut([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], amp=0.6, seg=50), "cloud2", lift=TINY, jit=0.3)


@sprite("cloud_a", "sky", kind="soft", pivot="center", osh=None)
def cloud_a(d):
    paper_cloud(d, [(-1.55, 1.3, 0.2, 0.32, -0.2, "cloud3"), (-1.85, 1.7, -0.04, 0.29, -0.42, "cloud2"),
                    (-1.95, 1.95, -0.26, 0.26, -0.62, "cloud")], stripe=(-1.7, 1.78, -0.62, -0.5))


@sprite("cloud_b", "sky", kind="soft", pivot="center", osh=None)
def cloud_b(d):
    paper_cloud(d, [(-1.1, 1.25, 0.14, 0.3, -0.2, "cloud3"), (-1.5, 1.45, -0.08, 0.27, -0.4, "cloud2"),
                    (-1.55, 1.55, -0.28, 0.24, -0.56, "cloud")], stripe=(-1.38, 1.4, -0.56, -0.46))


@sprite("cloud_c", "sky", kind="soft", pivot="center", osh=None)
def cloud_c(d):
    paper_cloud(d, [(-0.85, 0.8, 0.08, 0.27, -0.2, "cloud2"), (-1.12, 1.12, -0.16, 0.24, -0.46, "cloud")],
                stripe=(-0.98, 1.0, -0.46, -0.37))


@sprite("cloud_puff", "sky", kind="soft", pivot="center", osh=None)
def cloud_puff(d):
    paper_cloud(d, [(-0.42, 0.4, 0.02, 0.2, -0.16, "cloud2"), (-0.56, 0.56, -0.12, 0.17, -0.38, "cloud")],
                stripe=(-0.48, 0.5, -0.38, -0.31))


# ------------------------------------------------------------------------------------
# FX (128x128, white / greyscale for tinting, no drop shadow)
# ------------------------------------------------------------------------------------
FOLD = "#D4D4D4"


def fx(name):
    return sprite(name, "fx", kind="fx")


@fx("fx_star")
def fx_star(d):
    S = d.star(0.0, -0.02, 0.47, 0.21, 5, 90.0, amp=0.4)
    d.add(S, "#FFFFFF", lift=DET)
    d.add(intersect(S, halfplane(0.0, -0.02, 1.0, -0.12)), FOLD, lift=FLAT, edge=0)


@fx("fx_puff")
def fx_puff(d):
    S = K.puff(d, 0.0, 0.0, 0.33, 0.27, 7, seed=4)
    d.add(S, "#FFFFFF", lift=DET)
    d.add(intersect(S, halfplane(0.0, -0.08, 0.45, -1.0)), FOLD, lift=FLAT, edge=0)
    d.add(K.puff(d, -0.08, 0.06, 0.14, 0.11, 5, seed=5), "#FFFFFF", lift=TINY)


@fx("fx_chip")
def fx_chip(d):
    pts = [(-0.38, -0.16), (0.12, -0.4), (0.4, 0.02), (-0.06, 0.38)]
    d.add(d.cut(pts, amp=0.6, seg=40), "#FFFFFF", lift=DET)
    d.add(d.cut([(0.12, -0.4), (0.4, 0.02), (0.02, -0.02)], amp=0.3), FOLD, lift=FLAT, edge=0)


@fx("fx_leaf")
def fx_leaf(d):
    base, tip = (-0.34, -0.36), (0.36, 0.38)
    pts = leaf_pts(base, tip, 0.46, bend=0.03)
    d.add(d.cut(pts, amp=0.5, seg=60), "#FFFFFF", lift=DET)
    d.add(poly(pts[:5]), FOLD, lift=FLAT, edge=0)          # right half folded into shade


@fx("fx_ring")
def fx_ring(d):
    n = 22
    outer = facet_pts(0.0, 0.0, 0.46, 0.46, n, 3, 0.0)
    inner = facet_pts(0.0, 0.0, 0.37, 0.37, n, 3, 0.0)
    quads = [[outer[i], outer[(i + 1) % n], inner[(i + 1) % n], inner[i]] for i in range(n)]
    d.add(Shape(quads), "#FFFFFF", lift=DET)
