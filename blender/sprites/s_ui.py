"""UI icons and island icons (256x256) and the app icon (1024 opaque), in cut paper.

UI icons are bold, few-piece paper cut-outs that read at 40-64 px.
Hearts: ui_heart = full; ui_heart_half = left half full, right half ink at 35% alpha;
ui_heart_empty = whole heart ink at 35% alpha.
Island icons are little paper islands (top slab, pinked hem, cliff band, plum keel) carrying a
scaled signature node; colours follow the paper palettes in Island.cs.
"""
import math
from lib2d import (sprite, poly, rect, Shape, intersect, halfplane, above, below, leftof, rightof, ribbon_pts,
                   zig_pts, FLAT, TINY, DET, MID, OBJ)
import paper_kit as K


def ui(name):
    return sprite(name, "ui", kind="icon")


def sparkle(d, x, y, r, col="white", lift=TINY):
    d.add(d.star(x, y, r, r * 0.26, 4, 90.0, amp=0.1), col, lift=lift)


# ------------------------------------------------------------------------------------
# hearts
# ------------------------------------------------------------------------------------
def heart_pts():
    pts = []
    for (cx, a0, a1) in ((0.185, -40, 180), (-0.185, 0, 220)):
        for k in range(8):
            a = math.radians(a0 + (a1 - a0) * k / 7)
            pts.append((cx + 0.215 * math.cos(a), 0.1 + 0.215 * math.sin(a)))
    pts.append((0.0, -0.39))
    return pts


def heart_full(d, S):
    d.add(S, "berry", lift=OBJ)
    d.add(intersect(S, halfplane(0.08, -0.02, 0.6, -0.8)), "berry2", lift=FLAT, edge=0)
    d.add(intersect(d.fac(-0.22, 0.17, 0.085, 0.05, n=7, rot=40), S), "white", lift=FLAT, edge=0)
    d.add(intersect(d.fac(-0.1, 0.25, 0.024, 0.024, n=6), S), "white", lift=FLAT, edge=0)


@ui("ui_heart")
def ui_heart(d):
    heart_full(d, d.cut(heart_pts(), amp=0.6, seg=60))


@ui("ui_heart_half")
def ui_heart_half(d):
    S = d.cut(heart_pts(), amp=0.6, seg=60)
    d.add(intersect(S, rightof(0.0)), "ink", lift=FLAT, edge=0, a=0.35)
    heart_full(d, intersect(S, leftof(0.0)))


@ui("ui_heart_empty")
def ui_heart_empty(d):
    d.add(d.cut(heart_pts(), amp=0.6, seg=60), "ink", lift=FLAT, edge=0, a=0.35)


# ------------------------------------------------------------------------------------
# small UI glyphs
# ------------------------------------------------------------------------------------
@ui("ui_bolt")
def ui_bolt(d):
    pts = [(-0.04, 0.44), (0.24, 0.44), (0.07, 0.09), (0.26, 0.09), (-0.13, -0.44), (-0.03, -0.05), (-0.24, -0.05)]
    S = d.cut(pts, amp=0.5, seg=40)
    d.add(S, "sun", lift=OBJ)
    d.add(intersect(S, halfplane(0.0, 0.07, 0.4, -1.0)), "sun2", lift=FLAT, edge=0)
    d.add(d.cut(ribbon_pts([(-0.0, 0.38), (-0.13, 0.03)], 0.028, 0.012), amp=0.1), "white", lift=FLAT, edge=0)


@ui("ui_hammer")
def ui_hammer(d):
    with d.at(0.02, -0.02, rot=-38):
        H = d.cut([(-0.05, -0.45), (0.05, -0.45), (0.05, 0.22), (-0.05, 0.22)], amp=0.4)
        d.add(H, "plank1", lift=OBJ)
        d.add(intersect(H, rightof(0.012)), "plank2", lift=FLAT, edge=0)
        W = d.cut([(-0.07, 0.1), (0.07, 0.1), (0.07, 0.2), (-0.07, 0.2)], amp=0.3)
        d.add(W, "rope", lift=TINY)
        d.add(intersect(W, rightof(0.02)), "rope2", lift=FLAT, edge=0)
        hd = [(-0.29, 0.17), (0.2, 0.17), (0.28, 0.22), (0.28, 0.33), (0.2, 0.39), (-0.29, 0.39)]
        Hd = d.cut(hd, amp=0.4)
        d.add(Hd, "metal1", lift=DET)
        d.add(intersect(Hd, below(0.25)), "metal2", lift=FLAT, edge=0)
        d.add(intersect(Hd, above(0.34)), "metal3", lift=FLAT, edge=0)
        d.add(d.cut([(-0.31, 0.15), (-0.24, 0.15), (-0.24, 0.41), (-0.31, 0.41)], amp=0.2), "metal4", lift=TINY)


@ui("ui_star")
def ui_star(d):
    S = d.star(0.0, -0.02, 0.44, 0.2, 5, 90.0, amp=0.4)
    d.add(S, "sun", lift=OBJ)
    d.add(intersect(S, halfplane(0.0, -0.02, 0.8, -0.6)), "sun2", lift=FLAT, edge=0)
    d.add(d.star(-0.02, 0.0, 0.16, 0.075, 5, 90.0, amp=0.2), "glim3", lift=TINY)
    sparkle(d, 0.34, 0.34, 0.06)


@ui("ui_bag")
def ui_bag(d):
    body = [(-0.33, -0.4), (0.33, -0.4), (0.38, -0.3), (0.34, 0.12), (0.22, 0.22), (-0.22, 0.22), (-0.34, 0.12),
            (-0.38, -0.3)]
    B = d.cut(body, amp=0.6, seg=40)
    d.add(B, "bark3", lift=OBJ)
    d.add(intersect(B, halfplane(0.14, -0.1, 0.8, -0.6)), "bark", lift=FLAT, edge=0)
    # neck + tie
    N = d.cut([(-0.16, 0.2), (0.16, 0.2), (0.2, 0.36), (0.1, 0.32), (0.0, 0.38), (-0.1, 0.32), (-0.2, 0.36)], amp=0.4)
    d.add(N, "bark3", lift=DET)
    d.add(d.cut([(-0.2, 0.16), (0.2, 0.16), (0.21, 0.23), (-0.21, 0.23)], amp=0.3), "rope", lift=TINY)
    d.add(d.rib([(0.12, 0.2), (0.24, 0.12), (0.26, 0.0)], 0.024, 0.018), "rope", lift=TINY)
    # flap with pinked edge + buckle
    flap = [(-0.3, 0.12), (0.3, 0.12)] + zig_pts((0.26, -0.1), (-0.26, -0.1), 6, 0.05, seed=4, jit=0.0)
    F = d.cut(flap, amp=0.3)
    d.add(F, "plank1", lift=DET)
    d.add(intersect(F, rightof(0.12)), "plank2", lift=FLAT, edge=0)
    d.add(d.cut([(-0.06, -0.08), (0.06, -0.08), (0.06, 0.02), (-0.06, 0.02)], amp=0.2), "gold", lift=TINY)
    d.add(d.cut([(-0.025, -0.05), (0.025, -0.05), (0.025, -0.01), (-0.025, -0.01)], amp=0.1), "gold2", lift=FLAT,
          edge=0)
    K.big_leaf(d, (-0.2, -0.24), (-0.06, -0.3), 0.07, "leaf3", "leaf2", lift=TINY)


@ui("ui_map")
def ui_map(d):
    xs = [-0.42, -0.14, 0.14, 0.42]
    off = [0.05, -0.05, 0.05, -0.05]
    cols = ("linen", "linen2", "linen")
    panels = []
    for i in range(3):
        P = d.cut([(xs[i], -0.3 + off[i]), (xs[i + 1], -0.3 + off[i + 1]), (xs[i + 1], 0.3 + off[i + 1]),
                   (xs[i], 0.3 + off[i])], amp=0.3, seg=40)
        d.add(P, cols[i], lift=OBJ if i == 0 else DET)
        panels.append(P)
    land = d.cut([(-0.36, 0.12), (-0.22, 0.24), (-0.05, 0.2), (0.02, 0.05), (-0.12, -0.05), (-0.3, -0.02)], amp=0.4)
    for P in panels:
        d.add(intersect(land, P), "leaf3", lift=FLAT, edge=0.5)
        d.add(intersect(d.cut([(0.12, -0.2), (0.26, -0.1), (0.36, -0.2), (0.3, -0.3), (0.16, -0.3)], amp=0.3), P),
              "leaf3", lift=FLAT, edge=0.5)
        d.add(intersect(d.fac(0.24, 0.17, 0.1, 0.06, n=9), P), "sky", lift=FLAT, edge=0.5)
    for i in range(7):
        t = i / 6
        x = -0.28 + 0.48 * t
        y = 0.02 - 0.18 * math.sin(t * math.pi * 0.9) + 0.04 * t
        d.add(d.fac(x, y, 0.018, 0.018, n=6), "red", lift=TINY)
    for sgn in (-1, 1):
        d.add(d.cut(ribbon_pts([(0.18, -0.2 + sgn * 0.045), (0.26, -0.2 - sgn * 0.045)], 0.022, 0.022), amp=0.1), "red",
              lift=TINY)


@ui("ui_gear")
def ui_gear(d):
    n = 8
    pts = []
    for i in range(n):
        a = 360.0 * i / n + 8
        for (da, r) in ((-12, 0.43), (12, 0.43), (18, 0.31), (45 - 18, 0.31)):
            pts.append((r * math.cos(math.radians(a + da)), r * math.sin(math.radians(a + da))))
    G = d.cut(pts, amp=0.4, seg=200)
    d.add(G, "metal1", lift=OBJ)
    d.add(intersect(G, halfplane(0.04, -0.04, 0.75, -0.66)), "metal2", lift=FLAT, edge=0)
    d.add(d.fac(0.0, 0.0, 0.22, 0.22, n=12), "metal3", lift=FLAT)
    d.add(d.fac(0.0, 0.0, 0.12, 0.12, n=8, rot=22.5), "metal2", lift=FLAT)
    d.add(d.fac(0.0, 0.0, 0.065, 0.065, n=6), "metal4", lift=FLAT, edge=0)


# ------------------------------------------------------------------------------------
# island icons: little paper islands carrying each biome's signature node
# ------------------------------------------------------------------------------------
# Island.cs paper palette: top, scraps, hem, path, pebble, cliff band, cliff base, keel outer, keel inner, accent
PAL = {
    "meadow": ("#47A85A", "#68BE5C", "#2F8A4C", "#E2A967", "#C98A4E", "#D2693C", "#A84C34", "#5E3A5A", "#43294A"),
    "frost": ("#EEF6FB", "#D6E8F4", "#BFD8EA", "#C9DCEC", "#A9C3DA", "#8DB4D6", "#6189B5", "#3F4F86", "#2D3866"),
    "dunes": ("#F2C879", "#F8DA98", "#D9A24F", "#E08A5C", "#C26D45", "#E57C4E", "#B5533A", "#7A3B5E", "#58294A"),
    "mire": ("#4F8F6C", "#6BAA72", "#3A6E55", "#9C82AE", "#7C6394", "#8B6A9C", "#64487A", "#3B2A50", "#29203B"),
    "ember": ("#57505E", "#6A6170", "#3B3542", "#8C6B5C", "#6E5246", "#B8452F", "#7A2C27", "#2E2633", "#1E1924"),
}
BIOMES = list(PAL)


def paper_island(d, biome, y0=-0.08, rx=0.42, seed=0):
    top, scraps, hem, path, peb, band, base, keel, keel2 = PAL[biome]
    # keel (outer + inner)
    kl = [(-rx * 0.86, y0 - 0.12), (rx * 0.86, y0 - 0.12), (rx * 0.42, y0 - 0.3), (rx * 0.08, y0 - 0.42),
          (-rx * 0.14, y0 - 0.38), (-rx * 0.5, y0 - 0.27)]
    d.add(d.cut(kl, amp=0.6, seg=40), keel, lift=OBJ)
    d.add(d.cut([(-rx * 0.5, y0 - 0.14), (rx * 0.6, y0 - 0.14), (rx * 0.3, y0 - 0.3), (rx * 0.06, y0 - 0.37),
                 (-rx * 0.2, y0 - 0.3)], amp=0.4), keel2, lift=FLAT)
    # cliff base + band
    d.add(d.cut([(-rx * 0.98, y0 - 0.02), (rx * 0.98, y0 - 0.02), (rx * 0.9, y0 - 0.16), (-rx * 0.9, y0 - 0.16)],
                amp=0.5), base, lift=DET)
    d.add(d.cut([(-rx * 1.0, y0 + 0.02), (rx * 1.0, y0 + 0.02), (rx * 0.97, y0 - 0.08), (-rx * 0.97, y0 - 0.08)],
                amp=0.5), band, lift=DET)
    # pinked hem + top slab
    hemp = [(-rx * 1.02, y0 + 0.08), (rx * 1.02, y0 + 0.08)] + zig_pts((rx * 1.02, y0 - 0.01), (-rx * 1.02, y0 - 0.01),
                                                                       12, 0.035, seed=seed, jit=0.1)
    d.add(d.cut(hemp, amp=0.3, seg=60), hem, lift=DET)
    T = d.fac(0.0, y0 + 0.06, rx, 0.11, n=14, amp=0.01)
    d.add(T, top, lift=DET)
    d.add(intersect(d.fac(-rx * 0.4, y0 + 0.08, rx * 0.3, 0.045, n=9, rot=-6), T), scraps, lift=FLAT, edge=0.5)
    d.add(intersect(d.cut([(rx * 0.1, y0 + 0.02), (rx * 0.6, y0 + 0.04), (rx * 0.5, y0 + 0.07), (rx * 0.15, y0 + 0.06)],
                          amp=0.2), T), path, lift=FLAT, edge=0.5)
    return y0 + 0.07


def feature(d, biome, y):
    import s_nodes as N
    if biome == "meadow":
        with d.at(-0.22, y - 0.02, 0.28):
            N.flowers(d)
        with d.at(0.06, y - 0.01, 0.24):
            N.tree_oak(d)
    elif biome == "frost":
        with d.at(-0.24, y - 0.02, 0.3):
            N.crystal_frost(d)
        with d.at(0.06, y - 0.01, 0.23):
            N.pine_frost(d)
    elif biome == "dunes":
        with d.at(-0.22, y - 0.02, 0.32):
            N.rock_sandstone(d)
        with d.at(0.08, y - 0.01, 0.36):
            N.cactus(d)
    elif biome == "mire":
        with d.at(-0.24, y - 0.02, 0.34):
            N.glowshroom(d)
        with d.at(0.06, y - 0.01, 0.38):
            N.mushroom_giant(d)
    elif biome == "ember":
        with d.at(-0.2, y - 0.02, 0.34):
            N.ember_vent(d)
        with d.at(0.08, y - 0.01, 0.25):
            N.tree_charred(d)


def _island_icon(biome):
    def fn(d):
        y = paper_island(d, biome, seed=BIOMES.index(biome) + 3)
        feature(d, biome, y)
    return fn


for _b in BIOMES:
    sprite("icon_island_" + _b, "islands", kind="icon")(_island_icon(_b))


# ------------------------------------------------------------------------------------
# app icon (1024 opaque): paper sky, scalloped clouds, meadow island with keel, happy Sprig
# ------------------------------------------------------------------------------------
@sprite("app_icon", "app", kind="app")
def app_icon(d):
    import s_env
    import s_sprig
    import s_items
    E = 0.6
    d.add(rect(-E, -E, E, E), "sky", lift=FLAT, edge=0, jit=0.0)
    d.add(d.cut([(-E, E), (E, E)] + zig_pts((E, 0.2), (-E, 0.26), 9, 0.04, seed=2, jit=0.4), amp=0.6, seg=80), "sky3",
          lift=MID, jit=0.0)
    d.add(d.cut(zig_pts((-E, -0.06), (E, -0.12), 10, 0.035, seed=5, jit=0.4) + [(E, -E), (-E, -E)], amp=0.6, seg=80),
          "sky2", lift=MID, jit=0.0)
    with d.at(-0.27, 0.3, 0.13):
        s_env.paper_cloud(d, [(-1.1, 1.25, 0.14, 0.3, -0.2, "cloud3"), (-1.5, 1.45, -0.08, 0.27, -0.4, "cloud2"),
                              (-1.55, 1.55, -0.28, 0.24, -0.56, "cloud")])
    with d.at(0.38, 0.02, 0.1):
        s_env.paper_cloud(d, [(-0.85, 0.8, 0.08, 0.27, -0.2, "cloud2"), (-1.12, 1.12, -0.16, 0.24, -0.46, "cloud")])
    with d.at(-0.42, -0.2, 0.08):
        s_env.paper_cloud(d, [(-0.85, 0.8, 0.08, 0.27, -0.2, "cloud2"), (-1.12, 1.12, -0.16, 0.24, -0.46, "cloud")])
    with d.at(0.0, -0.17, 1.0):
        top = paper_island(d, "meadow", y0=0.0, rx=0.44, seed=7)
    with d.at(-0.27, -0.17 + top - 0.02, 0.12):
        import s_nodes as N
        N.flowers(d)
    with d.at(0.25, -0.17 + top - 0.015, 0.13):
        N.bush_berry(d)
    with d.at(0.0, -0.17 + top - 0.04, 0.5):
        s_sprig.draw_sprig(d, "happy")
    with d.at(0.33, 0.3, 0.27, rot=-12):
        s_items.item_glim(d)
    for (x, y, r) in ((-0.33, 0.08, 0.035), (0.16, 0.42, 0.028), (0.42, 0.12, 0.022)):
        sparkle(d, x, y, r)
