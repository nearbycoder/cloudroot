"""Resource nodes in cut paper (trees, rocks, plants, crystals, chest). Pivot = ground contact point.

Shape language: angular, faceted, spiky, stepped, deliberately asymmetric. Each biome has its own
paper stock (see palette.PAPER): meadow greens + coral/yellow, frost white/ice/teal, dunes
sand/terracotta/magenta, mire plum/acid/teal glow, ember charcoal/red/orange.
"""
import math
from lib2d import (sprite, poly, rect, Shape, intersect, halfplane, above, below, leftof, rightof, ribbon_pts,
                   scallop_pts, zig_pts, star_pts, facet_pts, FLAT, TINY, DET, MID, OBJ)
import paper_kit as K


# ------------------------------------------------------------------------------------
# meadow
# ------------------------------------------------------------------------------------
def oak_crown(d, leaves, sx=0.88):
    rib = {"leaf1": "leaf3", "leaf2": "leaf3", "leaf3": "leaf2", "leaf4": "leaf3"}
    for k, (base, tip, w, col) in enumerate(leaves):
        base, tip = (base[0] * sx, base[1]), (tip[0] * sx, tip[1])
        K.big_leaf(d, base, tip, w * (0.5 + 0.5 * sx), col, rib[col], lift=OBJ if k < 4 else DET)


@sprite("tree_oak", "nodes")
def tree_oak(d):
    """A crooked trunk carrying a bouquet of huge pointed leaves (dark at the back, light in front)."""
    d.add(d.cut([(-0.17, 0.0), (-0.07, 0.07), (-0.1, 0.76), (0.05, 0.92), (0.1, 0.5), (0.2, 0.0)], amp=0.8), "bark",
          lift=OBJ)
    d.add(d.cut([(0.04, 0.0), (0.2, 0.0), (0.1, 0.5), (0.06, 0.62)], amp=0.5), "bark2", lift=FLAT, edge=0)
    d.add(d.cut([(-0.28, 0.0), (-0.1, 0.0), (-0.09, 0.13)], amp=0.3), "bark", lift=DET)
    oak_crown(d, [((-0.44, 0.8), (-0.8, 1.56), 0.5, "leaf1"), ((0.44, 0.78), (0.82, 1.44), 0.48, "leaf1"),
                  ((-0.08, 0.88), (-0.24, 1.92), 0.64, "leaf1"), ((0.16, 0.88), (0.45, 1.84), 0.6, "leaf1"),
                  ((-0.32, 0.82), (-0.6, 1.6), 0.46, "leaf2"), ((0.3, 0.8), (0.58, 1.56), 0.46, "leaf2"),
                  ((0.016, 0.86), (0.1, 1.78), 0.53, "leaf2"),
                  ((-0.18, 0.78), (-0.35, 1.38), 0.38, "leaf3"), ((0.21, 0.78), (0.38, 1.34), 0.35, "leaf3"),
                  ((0.0, 0.8), (0.02, 1.2), 0.27, "leaf4")])


@sprite("tree_oak_b", "nodes")
def tree_oak_b(d):
    """Lopsided, tiered variant: a leaning trunk with three stacked fans of pointed leaves stepping
    to the right, a stub branch on the left and coral blossoms."""
    d.add(d.cut([(-0.16, 0.0), (-0.06, 0.08), (0.0, 0.7), (0.12, 1.38), (0.22, 1.36), (0.14, 0.62), (0.18, 0.0)],
                amp=0.8), "bark", lift=OBJ)
    d.add(d.cut([(0.06, 0.0), (0.18, 0.0), (0.14, 0.62), (0.2, 1.2), (0.12, 0.7)], amp=0.4), "bark2", lift=FLAT, edge=0)
    d.add(d.rib([(0.02, 0.62), (-0.18, 0.78), (-0.36, 0.84)], 0.08, 0.04, tip=True), "bark", lift=DET)
    rib = {"leaf1": "leaf3", "leaf2": "leaf3", "leaf3": "leaf2", "leaf4": "leaf3"}
    K.big_leaf(d, (-0.3, 0.82), (-0.58, 1.02), 0.2, "leaf2", "leaf3", lift=DET)
    K.big_leaf(d, (-0.32, 0.84), (-0.42, 1.12), 0.17, "leaf3", "leaf2", lift=DET)
    tiers = [(0.06, 0.86, 0.62, 0.3, ("leaf1", "leaf2", "leaf3")),
             (0.16, 1.2, 0.5, 0.28, ("leaf1", "leaf2", "leaf3")),
             (0.26, 1.5, 0.38, 0.26, ("leaf2", "leaf3", "leaf4"))]
    for ti, (cx, cy, reach, up, cols) in enumerate(tiers):
        fan = [(168, 1.0, cols[0]), (14, 1.05, cols[0]), (140, 0.78, cols[1]), (40, 0.84, cols[1]),
               (112, 0.62, cols[2]), (70, 0.66, cols[2])]
        for k, (ang, ln, col) in enumerate(fan):
            a = math.radians(ang)
            tip = (cx + math.cos(a) * reach * ln, cy + math.sin(a) * reach * ln * 0.9 + up * 0.35)
            K.big_leaf(d, (cx, cy), tip, 0.2 + 0.05 * ln, col, rib[col], lift=OBJ if k < 2 else DET)
    K.big_leaf(d, (0.3, 1.62), (0.36, 2.0), 0.24, "leaf3", "leaf2", lift=DET)
    for (x, y, r) in ((-0.38, 0.96, 0.06), (0.62, 1.06, 0.055), (-0.12, 1.42, 0.055), (0.5, 1.56, 0.05),
                      (0.12, 1.08, 0.05)):
        K.petal_flower(d, x, y, r, "coral", "sun", 5, 90.0, lift=TINY)


@sprite("rock_boulder", "nodes")
def rock_boulder(d):
    """Faceted boulder: one silhouette sheet with distinct flat facets."""
    sil = [(-0.5, 0.0), (-0.54, 0.26), (-0.3, 0.6), (0.08, 0.7), (0.42, 0.48), (0.53, 0.12), (0.46, 0.0)]
    K.facet_rock(d, sil, [
        ([(-0.54, 0.26), (-0.3, 0.6), (0.08, 0.7), (-0.03, 0.4), (-0.36, 0.27)], "rock3"),
        ([(-0.03, 0.4), (0.08, 0.7), (0.42, 0.48), (0.22, 0.28)], "rock1"),
        ([(0.22, 0.28), (0.42, 0.48), (0.53, 0.12), (0.46, 0.0), (0.15, 0.0)], "rock4"),
    ], "rock2")
    d.add(d.cut([(-0.3, 0.2), (-0.2, 0.12), (-0.24, 0.04)], amp=0.2), "rock4", lift=FLAT, edge=0)
    d.add(d.cut([(0.36, -0.01), (0.64, -0.01), (0.6, 0.1), (0.46, 0.15)], amp=0.3), "rock1", lift=DET)
    d.add(d.cut([(0.5, -0.01), (0.64, -0.01), (0.6, 0.1)], amp=0.2), "rock4", lift=FLAT, edge=0)


@sprite("rock_coal", "nodes")
def rock_coal(d):
    """Low, wide pale rock bristling with black coal shards."""
    sil = [(-0.48, 0.0), (-0.5, 0.2), (-0.32, 0.48), (-0.02, 0.58), (0.3, 0.5), (0.48, 0.24), (0.45, 0.0)]
    K.facet_rock(d, sil, [
        ([(-0.5, 0.2), (-0.32, 0.48), (-0.02, 0.58), (-0.08, 0.32), (-0.36, 0.2)], "rock3"),
        ([(0.16, 0.26), (0.3, 0.5), (0.48, 0.24), (0.45, 0.0), (0.12, 0.0)], "rock2"),
    ], "rock1")
    for (x, y, w, h, ang) in ((-0.28, 0.1, 0.09, 0.34, 18), (-0.04, 0.2, 0.11, 0.42, -6), (0.22, 0.12, 0.09, 0.3, -24),
                              (0.06, 0.04, 0.07, 0.2, 30), (-0.42, 0.04, 0.06, 0.16, 40), (0.36, 0.02, 0.06, 0.18, -38)):
        K.shard(d, x, y, w, h, ang, "coal2", "coal", "coal3", lift=DET, tip=0.62, slit=True)


@sprite("rock_iron", "nodes")
def rock_iron(d):
    """Tall dark rock studded with rust-orange triangle chips."""
    sil = [(-0.44, 0.0), (-0.48, 0.36), (-0.18, 0.74), (0.16, 0.68), (0.27, 0.5), (0.48, 0.34), (0.42, 0.0)]
    K.facet_rock(d, sil, [
        ([(-0.48, 0.36), (-0.18, 0.74), (0.16, 0.68), (-0.08, 0.42)], "rock1"),
        ([(-0.08, 0.42), (0.16, 0.68), (0.27, 0.5), (0.48, 0.34), (0.42, 0.0), (0.04, 0.0)], "rock2"),
    ], "rock4")
    for (cx, cy, s, rot) in ((-0.24, 0.48, 0.13, 15), (0.08, 0.55, 0.09, -25), (0.24, 0.22, 0.12, 40),
                             (-0.18, 0.15, 0.1, 0), (0.36, 0.42, 0.07, 70)):
        K.chip(d, cx, cy, s, "rust", rot, 3, "rust2")


@sprite("rock_gold", "nodes")
def rock_gold(d):
    """Chunky rock with angular gold chips and a sparkle."""
    sil = [(-0.46, 0.0), (-0.48, 0.3), (-0.26, 0.6), (0.1, 0.66), (0.4, 0.5), (0.49, 0.2), (0.42, 0.0)]
    K.facet_rock(d, sil, [
        ([(-0.48, 0.3), (-0.26, 0.6), (0.1, 0.66), (0.0, 0.38), (-0.32, 0.28)], "rock3"),
        ([(0.2, 0.3), (0.4, 0.5), (0.49, 0.2), (0.42, 0.0), (0.12, 0.0)], "rock4"),
    ], "rock2")
    for (cx, cy, s, rot, n) in ((-0.22, 0.16, 0.11, 10, 4), (0.12, 0.2, 0.1, -20, 3), (-0.08, 0.46, 0.1, 35, 4),
                                (0.28, 0.4, 0.07, 5, 3), (0.32, 0.1, 0.06, 60, 3)):
        K.chip(d, cx, cy, s, "gold", rot, n, "gold2")
    d.add(d.star(-0.3, 0.36, 0.075, 0.02, 4, 90.0, amp=0.1), "gold3", lift=TINY)
    d.add(d.star(0.04, 0.7, 0.06, 0.016, 4, 90.0, amp=0.1), "white", lift=TINY)


@sprite("bush_berry", "nodes")
def bush_berry(d):
    """Wide, low, asymmetric clump of spiky paper fans studded with berries."""
    for i, (cx, w, h, col, n, inner) in enumerate([(-0.2, 0.36, 0.52, "leaf1", 4, 0.5), (0.2, 0.38, 0.46, "leaf2", 4, 0.52),
                                                   (-0.02, 0.32, 0.66, "leaf3", 5, 0.55)]):
        d.add(d.cut(K.spiky(cx, w, h, n, seed=7 + i, valley=inner), amp=0.4, seg=60), col,
              lift=OBJ if i == 0 else DET)
    d.add(d.cut(K.spiky(0.1, 0.2, 0.3, 2, seed=12, valley=0.5), amp=0.3, seg=60), "leaf4", lift=DET)
    for (bx, by, r) in [(-0.34, 0.26, 0.058), (-0.13, 0.43, 0.062), (0.11, 0.34, 0.058), (0.32, 0.2, 0.055),
                        (-0.02, 0.18, 0.06), (-0.23, 0.1, 0.052), (0.24, 0.42, 0.05)]:
        K.berry(d, bx, by, r)


@sprite("flowers", "nodes")
def flowers(d):
    """A patch of star / petal cut-out flowers on pinked grass."""
    d.add(d.cut(K.spiky(-0.08, 0.36, 0.26, 5, seed=3, valley=0.35, lean=0.2), amp=0.3), "leaf1", lift=DET)
    for (x0, x1, y1) in ((-0.17, -0.21, 0.34), (0.04, 0.07, 0.42), (0.22, 0.25, 0.3), (-0.04, -0.07, 0.22)):
        d.add(d.rib([(x0, 0.0), (x0 + (x1 - x0) * 0.5, y1 * 0.5), (x1, y1)], 0.026, 0.02), "leaf2", lift=TINY)
    K.big_leaf(d, (0.02, 0.0), (0.34, 0.14), 0.11, "leaf2", "leaf3", lift=DET)
    K.big_leaf(d, (-0.02, 0.0), (-0.34, 0.1), 0.1, "leaf2", "leaf3", lift=DET)
    K.petal_flower(d, -0.21, 0.34, 0.12, "coral", "sun", 5, 90.0)
    K.petal_flower(d, 0.07, 0.42, 0.13, "sun", "coral2", 6, 90.0, shape="petal")
    K.petal_flower(d, 0.25, 0.3, 0.1, "pink", "sun", 5, 72.0)
    K.petal_flower(d, -0.07, 0.22, 0.085, "white", "sun", 5, 60.0, shape="petal")
    d.add(d.cut(K.spiky(0.12, 0.3, 0.16, 4, seed=5, valley=0.35, lean=0.2), amp=0.3), "leaf3", lift=DET)


@sprite("glim_crystal", "nodes")
def glim_crystal(d):
    """Sharp golden shards on a small rock, with a soft gold glow."""
    g = ("glim1", 0.22, 0.42)
    d.add(d.cut([(-0.42, 0.0), (-0.38, 0.14), (0.0, 0.22), (0.36, 0.16), (0.44, 0.0)]), "rock2", lift=OBJ)
    for (x, y, w, h, ang) in ((-0.26, 0.06, 0.1, 0.56, 22), (0.28, 0.06, 0.1, 0.62, -20), (0.02, 0.08, 0.14, 0.94, -2),
                              (-0.12, 0.04, 0.08, 0.38, 10), (0.15, 0.04, 0.075, 0.34, -12)):
        K.shard(d, x, y, w, h, ang, "glim1", "glim2", "glim3", lift=OBJ if h > 0.5 else DET, glow=g)
    d.add(d.cut([(-0.44, 0.0), (0.46, 0.0), (0.38, 0.1), (-0.36, 0.1)], amp=0.4), "rock1", lift=DET)
    d.add(d.star(-0.3, 0.82, 0.08, 0.02, 4, 90.0, amp=0.1), "white", lift=TINY)
    d.add(d.star(0.34, 0.94, 0.06, 0.016, 4, 90.0, amp=0.1), "glim3", lift=TINY)


@sprite("chest", "nodes")
def chest(d):
    """Cardboard treasure chest: box, slanted lid, gold straps and a pointed lock."""
    W, Hb = 0.42, 0.36
    box = d.cut([(-W, 0.0), (W, 0.0), (W, Hb), (-W, Hb)], amp=0.6)
    d.add(box, "plank1", lift=OBJ)
    d.add(intersect(box, below(0.1)), "plank2", lift=FLAT, edge=0)
    lid = d.cut([(-W - 0.03, Hb - 0.02), (W + 0.03, Hb - 0.02), (W - 0.04, Hb + 0.26), (-W + 0.04, Hb + 0.26)], amp=0.6)
    d.add(lid, "plank3", lift=DET)
    d.add(intersect(lid, above(Hb + 0.18)), "plank1", lift=FLAT, edge=0)
    for x in (-0.27, 0.27):
        d.add(d.cut([(x - 0.04, 0.0), (x + 0.04, 0.0), (x + 0.04, Hb), (x - 0.04, Hb)], amp=0.3), "gold", lift=TINY)
        d.add(intersect(d.cut([(x - 0.04, Hb - 0.05), (x + 0.04, Hb - 0.05), (x + 0.03, Hb + 0.3),
                               (x - 0.03, Hb + 0.3)], amp=0.3), lid), "gold", lift=TINY)
    d.add(d.cut([(-W - 0.03, Hb - 0.04), (W + 0.03, Hb - 0.04), (W + 0.03, Hb + 0.02), (-W - 0.03, Hb + 0.02)], amp=0.3),
          "gold2", lift=TINY)
    lock = [(-0.07, Hb + 0.08), (0.07, Hb + 0.08), (0.07, Hb - 0.07), (0.0, Hb - 0.13), (-0.07, Hb - 0.07)]
    d.add(d.cut(lock, amp=0.3), "gold", lift=DET)
    d.add(d.cut([(-0.018, Hb + 0.02), (0.018, Hb + 0.02), (0.012, Hb - 0.07), (-0.012, Hb - 0.07)], amp=0.1), "ink",
          lift=FLAT, edge=0)
    for sx in (-1, 1):
        d.add(poly([(sx * W, 0.0), (sx * (W - 0.1), 0.0), (sx * W, 0.1)]), "gold2", lift=TINY)


# ------------------------------------------------------------------------------------
# frost
# ------------------------------------------------------------------------------------
@sprite("pine_frost", "nodes")
def pine_frost(d):
    """Stacked zig-zag triangles, each with a snow cap; the tiers step slightly right."""
    d.add(d.cut([(-0.08, 0.0), (0.1, 0.0), (0.08, 0.42), (-0.06, 0.42)], amp=0.5), "bark", lift=OBJ)
    tiers = [(0.28, 0.62, 0.78), (0.72, 0.52, 0.7), (1.12, 0.42, 0.62), (1.48, 0.31, 0.54), (1.8, 0.19, 0.4)]
    for i, (y, hw, h) in enumerate(tiers):
        x = 0.035 * i
        apex = (x + 0.025, y + h)
        hem = zig_pts((x + hw, y), (x - hw, y), 5 if hw > 0.3 else 3, 0.09, seed=20 + i, jit=0.2)
        body = d.cut([apex] + hem, amp=0.4, seg=60)
        d.add(body, "pine1", lift=OBJ)
        side = poly([apex, (x + hw, y), (x + 0.02, y + 0.06)]) if i % 2 else poly([apex, (x - hw, y), (x + 0.02, y + 0.06)])
        d.add(intersect(side, body), "pine2", lift=FLAT, edge=0.5)
        k = 0.5 if i < 4 else 0.62
        sy = y + h * (1 - k)
        cap = [apex] + zig_pts((x + 0.025 + hw * k * 1.02, sy), (x + 0.025 - hw * k * 1.02, sy), 3, 0.06,
                               seed=40 + i, jit=0.3)
        d.add(intersect(d.cut(cap, amp=0.3, seg=60), body), "snow", lift=DET)
        d.add(poly([apex, (x + 0.025 + hw * k * 0.98, sy + 0.01), (x + 0.05, sy + h * 0.1)]), "snow2", lift=FLAT,
              edge=0)
    d.add(d.star(0.17, 2.22, 0.07, 0.02, 4, 90.0, amp=0.1), "white", lift=TINY)


@sprite("rock_ice", "nodes")
def rock_ice(d):
    """Faceted frost rock with a pinked snow cap and ice shards at its foot."""
    sil = [(-0.44, 0.0), (-0.48, 0.3), (-0.28, 0.6), (0.04, 0.68), (0.34, 0.54), (0.48, 0.24), (0.42, 0.0)]
    S = K.facet_rock(d, sil, [
        ([(0.14, 0.3), (0.34, 0.54), (0.48, 0.24), (0.42, 0.0), (0.1, 0.0)], "frock2"),
        ([(-0.48, 0.3), (-0.28, 0.2), (-0.1, 0.0), (-0.44, 0.0)], "frock3"),
    ], "frock1")
    cap = [(-0.5, 0.33), (-0.28, 0.62), (0.04, 0.72), (0.36, 0.56)] + zig_pts((0.36, 0.44), (-0.5, 0.33), 6, 0.07, 9)
    d.add(intersect(d.cut(cap, amp=0.4), S), "snow", lift=DET)
    for (x, y, w, h, a) in ((-0.22, 0.02, 0.05, 0.24, 14), (0.12, 0.02, 0.06, 0.3, -8), (0.3, 0.02, 0.045, 0.18, -24)):
        K.shard(d, x, y, w, h, a, "ice1", "ice2", "ice3", lift=DET)


@sprite("crystal_frost", "nodes")
def crystal_frost(d):
    """Sharp ice shards bursting from a scalloped snow mound (faint cold glow)."""
    g = ("ice1", 0.2, 0.3)
    for (x, y, w, h, ang) in ((-0.24, 0.08, 0.09, 0.54, 24), (0.27, 0.08, 0.1, 0.62, -20), (0.0, 0.1, 0.14, 0.96, 0),
                              (-0.1, 0.04, 0.07, 0.36, 10), (0.14, 0.04, 0.07, 0.32, -12), (0.42, 0.02, 0.05, 0.24, -36)):
        K.shard(d, x, y, w, h, ang, "ice1", "ice2", "ice3", lift=OBJ if h > 0.5 else DET, glow=g)
    d.add(K.scallop_strip(d, -0.46, 0.48, 0.06, 0.08, 0.0, seed=8, drop=0.5), "snow", lift=DET)
    d.add(d.cut([(0.08, 0.0), (0.48, 0.0), (0.44, 0.07), (0.1, 0.05)], amp=0.2), "snow2", lift=FLAT, edge=0)


# ------------------------------------------------------------------------------------
# dunes
# ------------------------------------------------------------------------------------
def cactus_seg(d, x0, y0, x1, y1, chamfer=0.04, lift=DET):
    pts = [(x0, y0), (x1, y0), (x1, y1 - chamfer), (x1 - chamfer, y1), (x0 + chamfer, y1), (x0, y1 - chamfer)]
    S = d.cut(pts, amp=0.5, seg=40)
    d.add(S, "cactus1", lift=lift)
    d.add(intersect(S, rightof(x0 + (x1 - x0) * 0.62)), "cactus2", lift=FLAT, edge=0)
    d.add(intersect(S, rect(x0 + (x1 - x0) * 0.18, y0 + 0.03, x0 + (x1 - x0) * 0.3, y1 - 0.05)), "cactus3", lift=FLAT,
          edge=0)
    return S


@sprite("cactus", "nodes")
def cactus(d):
    """Angular segmented cactus: stacked blocks, L-shaped arms, a sunfruit and a magenta flower."""
    cactus_seg(d, -0.34, 0.38, -0.08, 0.5, 0.0)                 # left arm (horizontal)
    cactus_seg(d, -0.36, 0.38, -0.22, 0.8, 0.05)                # left arm (up)
    cactus_seg(d, 0.08, 0.52, 0.34, 0.64, 0.0)                  # right arm
    cactus_seg(d, 0.22, 0.52, 0.36, 0.96, 0.05)
    for (y0, y1, hw) in ((0.02, 0.4, 0.16), (0.38, 0.76, 0.15), (0.74, 1.04, 0.14)):
        cactus_seg(d, -hw, y0, hw, y1, 0.06, lift=DET)
    for (x, y) in ((-0.1, 0.22), (0.08, 0.58), (-0.08, 0.86), (0.1, 0.3), (-0.3, 0.66), (0.3, 0.84), (0.0, 0.46)):
        d.add(poly([(x, y), (x + 0.045, y + 0.018), (x + 0.008, y - 0.01)]), "sand3", lift=FLAT, edge=0)
    d.add(d.fac(0.0, 1.1, 0.085, 0.075, n=8), "sunfruit", lift=DET)
    d.add(d.star(-0.25, 0.86, 0.075, 0.035, 5, 90.0), "magenta", lift=DET)
    d.add(d.fac(-0.25, 0.86, 0.022, 0.022, n=6), "sun", lift=FLAT, edge=0)
    d.add(d.cut([(-0.34, 0.0), (0.36, 0.0), (0.24, 0.08), (0.02, 0.12), (-0.24, 0.07)], amp=0.4), "sand1", lift=DET)
    d.add(d.cut([(0.22, 0.0), (0.36, 0.0), (0.24, 0.08)], amp=0.2), "sand2", lift=FLAT, edge=0)


@sprite("rock_sandstone", "nodes")
def rock_sandstone(d):
    """Stepped mesa of stacked sandstone slabs, each with a pale top and a dark side."""
    slabs = [([(-0.5, 0.0), (0.5, 0.0), (0.46, 0.22), (-0.47, 0.22)], "terra1"),
             ([(-0.44, 0.2), (0.34, 0.2), (0.3, 0.42), (-0.42, 0.42)], "sand2"),
             ([(-0.3, 0.4), (0.18, 0.4), (0.14, 0.6), (-0.28, 0.6)], "terra3")]
    for i, (pts, col) in enumerate(slabs):
        S = d.cut(pts, amp=0.6, seg=36)
        d.add(S, col, lift=OBJ if i == 0 else DET)
        (x0, y0), (x1, _), (x2, y2), (x3, _) = pts
        d.add(intersect(S, above(y2 - 0.05)), "sand3", lift=FLAT, edge=0)
        d.add(intersect(S, halfplane(x1 - 0.12, y0, 1.0, -0.25)), "terra2", lift=FLAT, edge=0)
    d.add(d.cut([(-0.36, 0.1), (0.2, 0.1), (0.2, 0.125), (-0.36, 0.13)], amp=0.2), "terra2", lift=FLAT, edge=0)
    d.add(d.cut([(0.42, -0.01), (0.62, -0.01), (0.56, 0.09), (0.47, 0.1)], amp=0.3), "terra3", lift=DET)


@sprite("sunbloom", "nodes")
def sunbloom(d):
    """Tall desert sunflower: two rings of pointed paper petals, a terracotta disc, magenta seeds."""
    d.add(d.rib([(0.0, 0.0), (0.02, 0.3), (-0.02, 0.6)], 0.06, 0.045), "cactus1", lift=DET)
    K.big_leaf(d, (0.0, 0.16), (-0.28, 0.32), 0.13, "cactus1", "cactus3", lift=DET, bend=0.05)
    K.big_leaf(d, (0.0, 0.3), (0.28, 0.46), 0.12, "cactus2", "cactus3", lift=DET, bend=-0.05)
    cx, cy = 0.0, 0.66
    d.add(d.star(cx, cy, 0.38, 0.2, 12, 90.0, amp=0.3), "sunfruit", lift=OBJ)
    d.add(d.star(cx, cy, 0.31, 0.17, 12, 105.0, amp=0.3), "sun", lift=DET)
    d.add(d.fac(cx, cy, 0.15, 0.15, n=11), "terra2", lift=DET)
    d.add(d.fac(cx - 0.015, cy + 0.015, 0.1, 0.1, n=9), "terra1", lift=FLAT)
    for k in range(7):
        a = math.radians(52 * k + 10)
        d.add(d.fac(cx + 0.07 * math.cos(a), cy + 0.07 * math.sin(a), 0.017, 0.017, n=5), "magenta", lift=FLAT, edge=0)


# ------------------------------------------------------------------------------------
# mire
# ------------------------------------------------------------------------------------
def mushroom(d, x, y, h, cw, ch, cap="mush1", cap2="mush2", spot="mush3", stem="stem", stem2="stem2", tilt=0.0,
             lift=OBJ, glow=None, spots=True, bumps=None):
    """Scalloped-cap paper mushroom standing on (x, y)."""
    with d.at(x, y, rot=tilt):
        S = d.cut([(-cw * 0.3, 0.0), (cw * 0.3, 0.0), (cw * 0.22, h + 0.02), (-cw * 0.22, h + 0.02)], amp=0.4)
        d.add(S, stem, lift=lift)
        d.add(intersect(S, rightof(cw * 0.06)), stem2, lift=FLAT, edge=0)
        n = 9
        dome = [(cw * math.cos(math.pi * (1 - i / n)) * (1 - 0.04 * math.sin(math.pi * i / n)),
                 h + ch * math.sin(math.pi * i / n) ** 0.85) for i in range(n + 1)]
        nb = bumps or max(3, int(cw / 0.07))
        hem = scallop_pts(-cw, cw, h, cw / nb, seed=int(cw * 100), ky=-0.55, var=(0.85, 1.15))
        capS = d.cut(dome + hem[::-1][1:-1], amp=0.4, seg=60)
        d.add(capS, cap, lift=DET, glow=glow)
        d.add(intersect(capS, halfplane(cw * 0.25, h, 0.8, -0.35)), cap2, lift=FLAT, edge=0)
        if spots:
            for (sx, sy, r) in ((-0.45, 0.55, 0.18), (0.05, 0.8, 0.15), (0.45, 0.45, 0.13), (-0.12, 0.35, 0.1)):
                d.add(d.fac(sx * cw, h + sy * ch, r * cw, r * cw * 0.8, n=6, amp=0.1), spot, lift=FLAT, edge=0.5)


@sprite("mushroom_giant", "nodes")
def mushroom_giant(d):
    mushroom(d, 0.0, 0.0, 0.62, 0.5, 0.52)
    mushroom(d, 0.38, 0.0, 0.16, 0.15, 0.14, tilt=-10, lift=DET)
    mushroom(d, -0.35, 0.0, 0.11, 0.11, 0.11, tilt=12, lift=DET, spots=False)
    for (x, w, h) in ((-0.18, 0.1, 0.12), (0.18, 0.08, 0.1)):
        d.add(d.cut(K.spiky(x, w, h, 3, seed=int(x * 100) + 50, valley=0.4), amp=0.2), "acid2", lift=TINY)


@sprite("clay_mound", "nodes")
def clay_mound(d):
    """Faceted clay mound sliced into strata, with a teal puddle and acid-green sprigs."""
    sil = [(-0.48, 0.0), (-0.42, 0.2), (-0.2, 0.4), (0.06, 0.48), (0.3, 0.38), (0.47, 0.16), (0.45, 0.0)]
    S = K.facet_rock(d, sil, [
        ([(-0.42, 0.2), (-0.2, 0.4), (0.06, 0.48), (-0.04, 0.26), (-0.3, 0.16)], "clay3"),
        ([(0.14, 0.24), (0.3, 0.38), (0.47, 0.16), (0.45, 0.0), (0.12, 0.0)], "clay2"),
    ], "clay1")
    for (y, x0, x1) in ((0.1, -0.4, 0.1), (0.2, -0.2, 0.3)):
        d.add(intersect(d.cut([(x0, y), (x1, y + 0.01), (x1, y + 0.03), (x0, y + 0.025)], amp=0.2), S), "clay2",
              lift=FLAT, edge=0)
    d.add(d.cut([(0.18, -0.01), (0.56, -0.01), (0.52, 0.05), (0.24, 0.06)], amp=0.3), "teal1", lift=TINY)
    d.add(d.cut([(0.3, 0.015), (0.46, 0.015), (0.44, 0.035), (0.32, 0.035)], amp=0.1), "tglow2", lift=FLAT, edge=0)
    d.add(d.cut(K.spiky(-0.38, 0.09, 0.14, 3, seed=4, valley=0.35), amp=0.2), "acid1", lift=TINY)


@sprite("glowshroom", "nodes")
def glowshroom(d):
    """A cluster of teal glowing mushrooms."""
    g = ("tglow", 0.2, 0.5)
    kw = dict(cap="tglow", cap2="teal1", spot="tglow2", stem="stem", stem2="stem2", glow=g)
    mushroom(d, -0.2, 0.0, 0.26, 0.17, 0.15, tilt=12, lift=DET, **kw)
    mushroom(d, 0.06, 0.0, 0.42, 0.21, 0.19, tilt=-4, lift=OBJ, **kw)
    mushroom(d, 0.27, 0.0, 0.18, 0.13, 0.12, tilt=-15, lift=DET, **kw)
    mushroom(d, -0.05, 0.0, 0.1, 0.09, 0.08, tilt=8, lift=DET, spots=False, **kw)
    for (x, y, r) in ((-0.3, 0.55, 0.03), (0.32, 0.5, 0.034), (0.0, 0.78, 0.026), (0.2, 0.68, 0.02)):
        d.add(d.star(x, y, r, r * 0.3, 4, 90.0, amp=0.05), "tglow2", lift=TINY)


@sprite("reeds", "nodes")
def reeds(d):
    """Mire reeds: sharp acid-green blades and cattails over a plum mud strip."""
    for (x, h, lean, c) in ((-0.3, 0.52, -0.12, "acid2"), (-0.18, 0.7, -0.06, "teal2"), (0.2, 0.64, 0.08, "acid2"),
                            (0.32, 0.46, 0.14, "teal2"), (0.04, 0.54, 0.02, "acid1")):
        d.add(d.rib([(x, 0.0), (x + lean * 0.3, h * 0.5), (x + lean, h)], 0.075, 0.0, tip=True), c, lift=DET)
    for (x, h, lean) in ((-0.1, 0.88, -0.04), (0.1, 0.94, 0.05), (-0.25, 0.72, -0.1)):
        top = (x + lean, h)
        d.add(d.rib([(x, 0.0), top], 0.026, 0.02), "acid2", lift=TINY)
        d.add(d.fac(top[0] - lean * 0.15, h - 0.14, 0.045, 0.12, n=8, rot=math.degrees(math.atan2(lean, 1.0))),
              "bark2", lift=DET)
        d.add(poly([(top[0] - 0.012, h - 0.03), (top[0] + lean * 0.1, h + 0.08), (top[0] + 0.012, h - 0.03)]), "acid2",
              lift=TINY)
    d.add(d.cut(K.spiky(0.12, 0.2, 0.3, 3, seed=9, valley=0.4), amp=0.3), "acid1", lift=DET)
    d.add(d.cut([(-0.4, 0.0), (0.42, 0.0), (0.34, 0.07), (-0.3, 0.08)], amp=0.4), "plum3", lift=DET)


# ------------------------------------------------------------------------------------
# ember
# ------------------------------------------------------------------------------------
@sprite("tree_charred", "nodes")
def tree_charred(d):
    """Jagged burnt tree: spiky charcoal branches, glowing ember cracks."""
    branches = [([(0.0, 0.78), (-0.2, 1.04), (-0.44, 1.2), (-0.56, 1.46)], 0.13),
                ([(0.02, 0.92), (0.22, 1.16), (0.44, 1.3), (0.52, 1.6)], 0.13),
                ([(0.0, 1.0), (0.04, 1.34), (-0.06, 1.62), (-0.02, 1.84)], 0.14),
                ([(-0.3, 1.14), (-0.18, 1.42)], 0.06), ([(0.3, 1.22), (0.2, 1.5)], 0.06),
                ([(-0.44, 1.22), (-0.66, 1.28)], 0.05), ([(0.44, 1.32), (0.66, 1.36)], 0.05)]
    for pts, w in branches:
        d.add(d.rib(pts, w, 0.0, tip=True, amp=1.0), "char1", lift=OBJ)
    trunk = [(-0.26, 0.0), (-0.12, 0.07), (-0.1, 1.0), (0.1, 1.04), (0.12, 0.07), (0.27, 0.0)]
    T = d.cut(trunk, amp=1.4, seg=22)
    d.add(T, "char1", lift=OBJ)
    d.add(intersect(T, rightof(0.03)), "char2", lift=FLAT, edge=0)
    d.add(d.cut([(-0.09, 0.12), (-0.06, 0.12), (-0.06, 0.9), (-0.08, 0.92)], amp=0.2), "char3", lift=FLAT, edge=0)
    for path in ([(-0.02, 0.16), (0.03, 0.28), (-0.02, 0.38), (0.02, 0.48)], [(0.05, 0.6), (0.02, 0.7), (0.06, 0.8)]):
        d.add(d.cut(ribbon_pts(path, 0.04), amp=0.3), "ered", lift=FLAT, edge=0)
        d.add(d.cut(ribbon_pts(path, 0.016), amp=0.1), "eyellow", lift=FLAT, edge=0)
    for (x, y, r) in ((-0.42, 1.56, 0.04), (0.38, 1.7, 0.034), (0.14, 1.86, 0.03)):
        d.add(poly([(x, y + r), (x + r * 0.6, y), (x, y - r), (x - r * 0.6, y)]), "eorange", lift=TINY)
    d.add(d.cut([(-0.38, 0.0), (0.4, 0.0), (0.24, 0.07), (-0.2, 0.08)], amp=0.4), "char3", lift=DET)


@sprite("rock_obsidian", "nodes")
def rock_obsidian(d):
    """Glassy obsidian shards jutting from a basalt slab."""
    for (x, h, w, t) in ((-0.36, 0.3, 0.08, 30), (0.38, 0.32, 0.08, -28), (-0.24, 0.52, 0.12, 18), (0.26, 0.6, 0.13, -16),
                         (0.0, 0.88, 0.16, 2)):
        K.shard(d, x, 0.1, w, h, t, "obs2", "obs1", "obs3", lift=OBJ if h > 0.5 else DET)
    S = d.cut([(-0.47, 0.0), (0.47, 0.0), (0.42, 0.2), (0.1, 0.24), (-0.42, 0.21)], amp=0.6)
    d.add(S, "char1", lift=DET)
    d.add(intersect(S, rightof(0.2)), "char2", lift=FLAT, edge=0)
    d.add(d.star(-0.28, 0.72, 0.06, 0.016, 4, 90.0, amp=0.1), "obs4", lift=TINY)
    d.add(d.star(0.12, 0.98, 0.05, 0.014, 4, 90.0, amp=0.1), "obs4", lift=TINY)


@sprite("ember_vent", "nodes")
def ember_vent(d):
    """Faceted basalt cone with a lava mouth, glowing rivulets and rising embers."""
    d.glow(0.0, 0.56, 0.6, "eorange", a=0.38)
    sil = [(-0.48, 0.0), (-0.38, 0.26), (-0.2, 0.5), (0.2, 0.5), (0.4, 0.28), (0.48, 0.0)]
    K.facet_rock(d, sil, [
        ([(-0.48, 0.0), (-0.38, 0.26), (-0.2, 0.5), (-0.1, 0.5), (-0.22, 0.0)], "char3"),
        ([(0.12, 0.5), (0.2, 0.5), (0.4, 0.28), (0.48, 0.0), (0.18, 0.0)], "char2"),
    ], "char1")
    d.add(d.fac(0.0, 0.5, 0.2, 0.07, n=10), "char4", lift=DET)
    d.add(d.fac(0.0, 0.49, 0.15, 0.045, n=9), "ered", lift=FLAT, glow=("eorange", 0.14, 0.5))
    d.add(d.fac(0.0, 0.486, 0.08, 0.024, n=8), "ehot", lift=FLAT, edge=0)
    for path in ([(-0.06, 0.44), (-0.1, 0.32), (-0.05, 0.2), (-0.13, 0.04)], [(0.08, 0.44), (0.14, 0.3), (0.24, 0.14)]):
        d.add(d.cut(ribbon_pts(path, 0.05, 0.03), amp=0.3), "ered", lift=FLAT, edge=0)
        d.add(d.cut(ribbon_pts(path, 0.02, 0.01), amp=0.1), "eyellow", lift=FLAT, edge=0)
    for (x, y, r) in ((-0.06, 0.68, 0.04), (0.1, 0.8, 0.032), (-0.12, 0.92, 0.026), (0.04, 1.02, 0.02)):
        d.add(poly([(x, y + r), (x + r * 0.6, y), (x, y - r), (x - r * 0.6, y)]), "eorange", lift=TINY)
        d.add(poly([(x, y + r * 0.45), (x + r * 0.25, y), (x, y - r * 0.45), (x - r * 0.25, y)]), "ehot", lift=FLAT,
              edge=0)
