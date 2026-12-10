"""Creatures in cut paper: wisp, gloomling, drone, birds. Rounder and friendlier than the world.

Glows: wisp (soft aqua aura + body glow), gloomling eyes ('over' glow), drone eye screen.
bird_a / bird_b share one canvas (group 'bird', centre pivot).
"""
import math
from lib2d import (sprite, poly, intersect, halfplane, above, below, rightof, ribbon_pts, zig_pts,
                   FLAT, TINY, DET, MID, OBJ)
import paper_kit as K


def round_pts(cx, cy, rx, ry, n=18, seed=0, wob=0.025):
    """Softly faceted round outline (characters stay rounder than the world)."""
    rr = K.R(seed)
    return [(cx + rx * math.cos(2 * math.pi * i / n) * (1 + rr.uniform(-wob, wob)),
             cy + ry * math.sin(2 * math.pi * i / n) * (1 + rr.uniform(-wob, wob))) for i in range(n)]


def eye(d, ex, ey, rx, ry, col="eye"):
    d.add(d.fac(ex, ey, rx, ry, n=10, amp=0.03), col, lift=TINY)
    d.add(d.fac(ex - rx * 0.3, ey + ry * 0.34, rx * 0.42, rx * 0.42, n=7), "white", lift=FLAT, edge=0)
    d.add(d.fac(ex + rx * 0.35, ey - ry * 0.35, rx * 0.2, rx * 0.2, n=6), "white", lift=FLAT, edge=0)


def folds(d, S, lo=("x", 0.0, 0.0), dark="", lite="", lo_n=(0.55, -0.84), hi_pt=(0.0, 0.0), hi_n=(-0.6, 0.8)):
    if dark:
        d.add(intersect(S, halfplane(lo[1], lo[2], *lo_n)), dark, lift=FLAT, edge=0)
    if lite:
        d.add(intersect(S, halfplane(hi_pt[0], hi_pt[1], *hi_n)), lite, lift=FLAT, edge=0)


# ------------------------------------------------------------------------------------
# wisp: floating water-drop spirit with a curly tip
# ------------------------------------------------------------------------------------
@sprite("wisp", "creatures")
def wisp(d):
    d.glow(0.0, 0.3, 0.5, "wisp2", a=0.42)
    for sgn, rot in ((-1, 35), (1, -30)):
        d.add(d.fac(sgn * 0.27, 0.22, 0.06, 0.042, n=9, rot=rot), "wisp2", lift=DET)
    # drop body + curly tip (one sheet)
    pts = []
    n = 16
    for i in range(n + 1):
        a = math.radians(-205 + 230 * i / n)          # round lower body, open at the top
        pts.append((0.275 * math.cos(a), 0.25 + 0.245 * math.sin(a)))
    body = pts + [(0.16, 0.48), (0.08, 0.6), (0.06, 0.7), (0.14, 0.78), (0.22, 0.73), (0.2, 0.83), (0.08, 0.84),
                  (0.0, 0.76), (-0.02, 0.6), (-0.1, 0.5)]
    B = d.cut(body, amp=0.5, seg=60)
    d.add(B, "wisp1", lift=OBJ, glow=("wisp2", 0.12, 0.45))
    d.add(intersect(B, halfplane(0.06, 0.12, 0.55, -0.84)), "wisp2", lift=FLAT, edge=0)
    d.add(intersect(B, halfplane(-0.12, 0.42, -0.62, 0.79)), "wisp3", lift=FLAT, edge=0)
    d.add(d.fac(0.01, 0.15, 0.15, 0.09, n=12), "wisp3", lift=FLAT, edge=0, a=0.6)
    # face
    eye(d, -0.075, 0.27, 0.05, 0.066)
    eye(d, 0.098, 0.27, 0.047, 0.063)
    d.add(d.fac(-0.16, 0.19, 0.045, 0.026, n=8), "blush", lift=TINY, edge=0.5)
    d.add(d.fac(0.18, 0.19, 0.04, 0.025, n=8), "blush", lift=TINY, edge=0.5)
    m = [(-0.002, 0.205), (0.05, 0.205), (0.038, 0.16), (0.012, 0.16)]
    d.add(d.cut(m, amp=0.1), "mouth", lift=TINY)
    d.add(d.fac(0.025, 0.172, 0.016, 0.012, n=6), "tongue", lift=FLAT, edge=0)
    for (x, y, r) in ((-0.32, 0.56, 0.04), (0.32, 0.46, 0.03), (-0.24, 0.74, 0.025)):
        d.add(d.star(x, y, r, r * 0.26, 4, 90.0, amp=0.05), "white", lift=TINY)


# ------------------------------------------------------------------------------------
# gloomling: shadowy purple critter, ragged hem, glowing eyes, toothy grin
# ------------------------------------------------------------------------------------
@sprite("gloomling", "creatures")
def gloomling(d):
    # jagged horns
    for sgn in (-1, 1):
        d.add(d.cut([(sgn * 0.08, 0.5), (sgn * 0.26, 0.5), (sgn * 0.33, 0.76), (sgn * 0.22, 0.64)], amp=0.3), "gloom2",
              lift=DET)
    # stubby feet
    for sgn in (-1, 1):
        d.add(d.fac(sgn * 0.16, 0.04, 0.085, 0.05, n=9), "gloom2", lift=DET)
    # body: round top, ragged shadowy hem
    n = 14
    top = [(0.38 * math.cos(math.radians(180 * i / n)), 0.3 + 0.3 * math.sin(math.radians(180 * i / n)))
           for i in range(n + 1)]
    rag = list(reversed(zig_pts((0.34, 0.08), (-0.34, 0.08), 6, 0.07, seed=5, jit=0.2)))   # teeth down
    body = top + [(-0.4, 0.2)] + rag + [(0.4, 0.2)]
    B = d.cut(body, amp=0.5, seg=60)
    d.add(B, "gloom1", lift=OBJ)
    d.add(intersect(B, halfplane(0.08, 0.16, 0.55, -0.84)), "gloom2", lift=FLAT, edge=0)
    d.add(intersect(B, halfplane(-0.16, 0.5, -0.62, 0.79)), "gloom3", lift=FLAT, edge=0)
    # arms
    for sgn in (-1, 1):
        d.add(d.fac(sgn * 0.39, 0.22, 0.06, 0.045, n=8, rot=sgn * -30), "gloom1", lift=DET)
    # glowing eyes with mischievous slant
    for (ex, ey, rx, ry, sgn) in ((-0.13, 0.36, 0.085, 0.09, 1), (0.14, 0.36, 0.08, 0.088, -1)):
        d.glow(ex, ey, rx * 2.2, "gloom_eye", a=0.38, kind="over")
        E = intersect(d.fac(ex, ey, rx, ry, n=10), halfplane(ex, ey + ry * 0.4, -sgn * 0.5, -1.0))
        d.add(E, "gloom_eye", lift=TINY)
        d.add(intersect(E, below(ey - ry * 0.05)), "gloom_eye2", lift=FLAT, edge=0)
        d.add(d.fac(ex + 0.022, ey - 0.012, rx * 0.36, ry * 0.42, n=7), "ink", lift=FLAT, edge=0)
        d.add(d.fac(ex - rx * 0.35, ey + ry * 0.05, rx * 0.2, rx * 0.2, n=6), "white", lift=FLAT, edge=0)
    # toothy grin
    M = d.cut([(-0.17, 0.215), (-0.08, 0.08), (0.1, 0.08), (0.19, 0.225), (0.05, 0.17), (-0.05, 0.17)], amp=0.3)
    d.add(M, "ink", lift=TINY)
    d.add(intersect(d.fac(0.02, 0.09, 0.07, 0.035, n=8), M), "mush1", lift=FLAT, edge=0)
    for (x, y) in ((-0.1, 0.178), (0.12, 0.18)):
        d.add(poly([(x - 0.03, y + 0.004), (x + 0.03, y + 0.004), (x, y - 0.048)]), "white", lift=FLAT, edge=0)
    d.add(d.fac(-0.25, 0.24, 0.045, 0.024, n=8), "plum3", lift=TINY, edge=0.4)
    d.add(d.fac(0.27, 0.24, 0.042, 0.023, n=8), "plum3", lift=TINY, edge=0.4)


# ------------------------------------------------------------------------------------
# drone: round copper bot, single glowing eye-screen, leaf rotor
# ------------------------------------------------------------------------------------
@sprite("drone", "creatures")
def drone(d):
    d.add(d.cut(ribbon_pts([(0.0, 0.36), (0.0, 0.48)], 0.02, 0.02), amp=0.1), "metal4", lift=DET)
    for tip, bend in (((-0.33, 0.52), 0.06), ((0.33, 0.52), -0.06)):
        K.big_leaf(d, (0.0, 0.485), tip, 0.1, "sprout", "sprout3", lift=DET, bend=bend)
    d.add(d.fac(0.0, 0.485, 0.045, 0.03, n=8), "copper1", lift=TINY)
    for sgn in (-1, 1):
        d.add(d.cut([(sgn * 0.11 - 0.045, 0.0), (sgn * 0.11 + 0.045, 0.0), (sgn * 0.11 + 0.04, 0.07),
                     (sgn * 0.11 - 0.04, 0.07)], amp=0.2), "metal4", lift=DET)
        d.add(d.fac(sgn * 0.225, 0.22, 0.048, 0.048, n=8), "metal1", lift=DET)
    B = d.cut(round_pts(0.0, 0.22, 0.215, 0.19, n=16, seed=3), amp=0.4, seg=60)
    d.add(B, "copper1", lift=OBJ)
    d.add(intersect(B, halfplane(0.06, 0.12, 0.55, -0.84)), "copper2", lift=FLAT, edge=0)
    d.add(intersect(B, halfplane(-0.1, 0.33, -0.62, 0.79)), "copper3", lift=FLAT, edge=0)
    for (x, y) in ((-0.15, 0.1), (0.15, 0.1)):
        d.add(d.fac(x, y, 0.013, 0.013, n=6), "copper2", lift=FLAT, edge=0)
    K.big_leaf(d, (-0.14, 0.34), (-0.05, 0.39), 0.05, "sprout", "sprout3", lift=TINY)
    # eye screen
    S = d.cut([(-0.14, 0.15), (0.15, 0.15), (0.16, 0.3), (0.1, 0.33), (-0.1, 0.33), (-0.15, 0.3)], amp=0.3)
    d.add(S, "char1", lift=DET)
    d.add(intersect(S, below(0.19)), "char3", lift=FLAT, edge=0)
    d.glow(0.01, 0.24, 0.13, "beacon1", a=0.4, kind="over")
    d.add(d.fac(0.01, 0.24, 0.058, 0.062, n=10), "beacon1", lift=FLAT)
    d.add(d.fac(0.016, 0.232, 0.03, 0.034, n=8), "beacon4", lift=FLAT, edge=0)
    d.add(d.fac(-0.012, 0.262, 0.017, 0.017, n=6), "white", lift=FLAT, edge=0)


# ------------------------------------------------------------------------------------
# birds: chubby white paper bird, side view (wings up / down share one canvas)
# ------------------------------------------------------------------------------------
def bird(d, up):
    if up:
        d.add(d.leaf((-0.02, 0.05), (0.06, 0.21), 0.08, bend=-0.1, amp=0.2), "cloud3", lift=DET)
    d.add(d.cut([(-0.1, 0.02), (-0.23, 0.08), (-0.2, 0.0), (-0.24, -0.05), (-0.1, -0.03)], amp=0.2), "cloud2", lift=DET)
    B = d.cut(round_pts(-0.01, -0.005, 0.15, 0.105, n=14, seed=4), amp=0.3, seg=60)
    d.add(B, "white", lift=OBJ)
    H = d.fac(0.085, 0.04, 0.085, 0.085, n=11)
    d.add(H, "white", lift=FLAT)
    d.add(intersect(B, below(-0.04)), "cloud2", lift=FLAT, edge=0)
    d.add(d.cut([(0.155, 0.065), (0.22, 0.036), (0.155, 0.012)], amp=0.1), "beak", lift=TINY)
    d.add(d.fac(0.11, 0.065, 0.02, 0.025, n=8), "eye", lift=TINY)
    d.add(d.fac(0.104, 0.074, 0.008, 0.008, n=5), "white", lift=FLAT, edge=0)
    d.add(d.fac(0.105, 0.024, 0.022, 0.012, n=7), "blush", lift=TINY, edge=0.4)
    if up:
        d.add(d.leaf((-0.04, 0.03), (-0.12, 0.21), 0.11, bend=0.1, amp=0.2), "white", lift=DET)
        d.add(d.leaf((-0.05, 0.05), (-0.1, 0.16), 0.03, amp=0.1), "cloud2", lift=FLAT, edge=0)
    else:
        d.add(d.leaf((-0.03, 0.02), (-0.13, -0.12), 0.11, bend=-0.1, amp=0.2), "white", lift=DET)
        d.add(d.leaf((-0.04, 0.0), (-0.1, -0.08), 0.03, amp=0.1), "cloud2", lift=FLAT, edge=0)


@sprite("bird_a", "creatures", pivot="center", group="bird", osh=0.6)
def bird_a(d):
    bird(d, True)


@sprite("bird_b", "creatures", pivot="center", group="bird", osh=0.6)
def bird_b(d):
    bird(d, False)
