"""Structures in cut paper: front facade, pivot at the bottom centre of the base (world PPU 160).

Shape language: stepped, stacked, pinked. 2x2 buildings are ~2 units wide. Engine hooks this art
lines up with (Structure.cs): kiln smoke at (0.45, 2.1) = chimney top; cookpot smoke at (0, 1.3)
= above the pot; lantern light at (0, 1.3); default smoke (0.4, 1.8).
Glows: lantern (lamp), star_shrine (star), beacon (crystal).
"""
import math
from lib2d import (sprite, poly, rect, intersect, halfplane, above, below, leftof, rightof, ribbon_pts, zig_pts,
                   FLAT, TINY, DET, MID, OBJ)
import paper_kit as K


def struct(name):
    return sprite(name, "structures")


# ------------------------------------------------------------------------------------
# helpers
# ------------------------------------------------------------------------------------
def course(d, x0, x1, y, h, col, col2=None, lift=DET, amp=0.6, inset=0.0, dark=0.22):
    """Horizontal paper strip (masonry course / beam) with an optional darker right end."""
    S = d.cut([(x0, y), (x1, y), (x1 - inset, y + h), (x0 + inset, y + h)], amp=amp, seg=44)
    d.add(S, col, lift=lift)
    if col2:
        d.add(intersect(S, rightof(x1 - (x1 - x0) * dark)), col2, lift=FLAT, edge=0)
    return S


def post(d, x0, x1, y0, y1, col="plank1", col2="plank2", lift=DET, amp=0.6):
    S = d.cut([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], amp=amp, seg=44)
    d.add(S, col, lift=lift)
    if col2:
        d.add(intersect(S, rightof(x0 + (x1 - x0) * 0.6)), col2, lift=FLAT, edge=0)
    return S


def plinth(d, x0, x1, y=0.0, h=0.2, col="stone2", block="stone1", n=4, lift=OBJ):
    """Stone footing: a dark strip with lighter faceted blocks pasted on it."""
    d.add(d.cut([(x0, y), (x0 - 0.02, y + h), (x1 + 0.02, y + h), (x1, y)], amp=0.7), col, lift=lift)
    w = (x1 - x0) / n
    for i in range(n):
        xa = x0 + i * w
        d.add(d.cut([(xa + 0.03, y + 0.03), (xa + 0.03, y + h - 0.025), (xa + w - 0.03, y + h - 0.02),
                     (xa + w - 0.03, y + 0.03)], amp=0.5), block, lift=TINY)


def window(d, x, y, w, h, frame="plank2", pane="warm", arch=False, cross=True):
    """Window: frame sheet, glowing pane, mullions. (x, y) = bottom centre."""
    def shape(hw, y0, y1):
        if arch:
            return [(x - hw, y0), (x + hw, y0), (x + hw, y1 - hw * 0.8), (x, y1), (x - hw, y1 - hw * 0.8)]
        return [(x - hw, y0), (x + hw, y0), (x + hw, y1), (x - hw, y1)]
    d.add(d.cut(shape(w * 0.5 + 0.035, y - 0.035, y + h + 0.035), amp=0.4), frame, lift=DET)
    P = d.cut(shape(w * 0.5, y, y + h), amp=0.3)
    d.add(P, pane, lift=FLAT)
    d.add(intersect(P, halfplane(x + w * 0.1, y + h * 0.5, 0.7, -0.7)), "fire1", lift=FLAT, edge=0, a=0.5)
    if cross:
        d.add(poly([(x - 0.012, y), (x + 0.012, y), (x + 0.012, y + h), (x - 0.012, y + h)]), frame, lift=FLAT, edge=0)
        d.add(poly([(x - w * 0.5, y + h * 0.48), (x + w * 0.5, y + h * 0.48), (x + w * 0.5, y + h * 0.48 + 0.024),
                    (x - w * 0.5, y + h * 0.48 + 0.024)]), frame, lift=FLAT, edge=0)


def roof(d, x0, x1, y, apex, col, col2, teeth=7, depth=0.07, seed=0, lift=OBJ):
    """Triangular roof with a pinked (zig-zag) eave; darker right slope."""
    pts = [apex] + zig_pts((x1, y), (x0, y), teeth, depth, seed=seed, jit=0.12)
    S = d.cut(pts, amp=0.5, seg=60)
    d.add(S, col, lift=lift)
    d.add(intersect(S, poly([apex, (x1 + 0.2, y - 0.2), (apex[0] + 0.02, y - 0.2)])), col2, lift=FLAT, edge=0.4)
    return S


def coin(d, x, y, r, lift=DET):
    d.add(d.fac(x, y, r, r, n=8, amp=0.02, rot=22.5), "gold2", lift=lift)
    d.add(d.fac(x - r * 0.06, y + r * 0.06, r * 0.8, r * 0.8, n=8, amp=0.02, rot=22.5), "gold", lift=FLAT)
    d.add(d.star(x - r * 0.06, y + r * 0.06, r * 0.5, r * 0.22, 4, 90.0, amp=0.1), "gold3", lift=FLAT, edge=0)


def bolt(d, x, y, r=0.025, col="metal4"):
    d.add(d.fac(x, y, r, r, n=6), col, lift=FLAT, edge=0.5)


# ------------------------------------------------------------------------------------
# kiln
# ------------------------------------------------------------------------------------
@struct("kiln")
def kiln(d):
    """Stepped ziggurat kiln: brick courses as paper strips, each narrower than the last."""
    for (x, y, r) in ((-1.08, 0.1, 0.1), (-0.88, 0.1, 0.1), (-0.98, 0.27, 0.1)):
        K.log_end(d, x, y, r, lift=DET)
    d.add(d.cut([(-0.98, 0.0), (-1.0, 0.2), (1.0, 0.22), (0.97, 0.0)]), "stone2", lift=OBJ)
    for i, x in enumerate((-0.98, -0.5, 0.0, 0.5)):
        d.add(d.cut([(x + 0.03, 0.03), (x + 0.03, 0.2), (x + 0.46, 0.21), (x + 0.46, 0.03)], amp=0.5), "stone1",
              lift=TINY)
    # chimney
    d.add(d.cut([(0.3, 0.9), (0.33, 2.0), (0.62, 2.0), (0.64, 0.88)]), "brick2", lift=OBJ)
    for k in range(4):
        y = 1.15 + k * 0.22
        d.add(d.cut([(0.33, y), (0.62, y), (0.62, y + 0.1), (0.33, y + 0.1)], amp=0.4), "brick1", lift=TINY)
    d.add(d.cut([(0.26, 1.96), (0.27, 2.1), (0.68, 2.1), (0.68, 1.96)]), "stone1", lift=DET)
    courses = [(0.2, 0.88), (0.42, 0.84), (0.64, 0.76), (0.86, 0.64), (1.06, 0.5), (1.24, 0.34), (1.38, 0.18)]
    for k, (y, hw) in enumerate(courses):
        hgt = 0.24 if k < len(courses) - 1 else 0.14
        col = "brick1" if k % 2 == 0 else "brick3"
        S = d.cut([(-hw, y), (hw, y), (hw - 0.06, y + hgt), (-hw + 0.06, y + hgt)], amp=0.6, seg=48)
        d.add(S, col, lift=DET)
        d.add(intersect(S, rect(hw * 0.35, y - 1, 5, y + 1)), "brick2", lift=FLAT, edge=0)
    # pointed fire mouth + flames
    arch = [(-0.34, 0.22), (-0.34, 0.5), (0.0, 0.86), (0.34, 0.5), (0.34, 0.22)]
    d.add(d.cut([(x * 1.32, 0.2 + (y - 0.2) * 1.12) for x, y in arch], amp=0.5), "stone1", lift=DET)
    d.add(d.cut(arch, amp=0.3), "mouth", lift=FLAT)
    d.add(d.cut([(-0.27, 0.22), (-0.22, 0.48), (-0.1, 0.36), (0.0, 0.68), (0.1, 0.38), (0.2, 0.5), (0.27, 0.22)],
                amp=0.3), "fire2", lift=DET)
    d.add(d.cut([(-0.16, 0.22), (-0.07, 0.42), (0.02, 0.32), (0.1, 0.48), (0.17, 0.22)], amp=0.3), "fire1", lift=TINY)
    d.add(d.cut([(-0.06, 0.22), (0.01, 0.33), (0.07, 0.22)], amp=0.2), "fire3", lift=TINY)


# ------------------------------------------------------------------------------------
# mint: a little paper house with a coin on the gable
# ------------------------------------------------------------------------------------
@struct("mint")
def mint(d):
    # chimney (behind the roof); default smoke offset is (0.4, 1.8)
    post(d, 0.3, 0.52, 1.1, 1.72, "stone1", "stone2", lift=OBJ)
    course(d, 0.26, 0.56, 1.7, 0.08, "stone3", "stone2", lift=DET)
    # walls
    W = d.cut([(-0.78, 0.16), (0.78, 0.16), (0.76, 1.08), (-0.76, 1.08)], amp=0.7, seg=44)
    d.add(W, "brick1", lift=OBJ)
    d.add(intersect(W, rightof(0.42)), "brick2", lift=FLAT, edge=0)
    for k, y in enumerate((0.34, 0.56, 0.78)):
        off = 0.12 if k % 2 else 0.0
        for x in (-0.64 + off, -0.18 + off, 0.3 + off):
            d.add(intersect(d.cut([(x, y), (x + 0.3, y), (x + 0.3, y + 0.025), (x, y + 0.025)], amp=0.1), W), "brick3",
                  lift=FLAT, edge=0)
    # roof with a pinked eave, coin on the gable
    roof(d, -0.98, 0.98, 1.0, (0.0, 1.78), "red", "red2", teeth=9, seed=4)
    coin(d, 0.0, 1.3, 0.19)
    # door (pointed arch) + step
    d.add(d.cut([(-0.24, 0.16), (0.24, 0.16), (0.24, 0.62), (0.0, 0.82), (-0.24, 0.62)], amp=0.4), "plank2", lift=DET)
    D = d.cut([(-0.18, 0.16), (0.18, 0.16), (0.18, 0.6), (0.0, 0.75), (-0.18, 0.6)], amp=0.3)
    d.add(D, "plank1", lift=FLAT)
    d.add(intersect(D, rightof(0.0)), "plank2", lift=FLAT, edge=0)
    d.add(d.fac(0.1, 0.4, 0.025, 0.025, n=6), "gold", lift=TINY)
    window(d, -0.5, 0.48, 0.26, 0.3)
    window(d, 0.5, 0.48, 0.26, 0.3)
    plinth(d, -0.86, 0.86, 0.0, 0.18, n=5)
    # stack of fresh coins
    for k in range(3):
        d.add(d.fac(0.84, 0.06 + k * 0.05, 0.12, 0.035, n=8), "gold2" if k % 2 else "gold", lift=TINY)
    coin(d, 0.84, 0.28, 0.08, lift=TINY)


# ------------------------------------------------------------------------------------
# workbench
# ------------------------------------------------------------------------------------
@struct("workbench")
def workbench(d):
    # pegboard + hanging tools
    B = d.cut([(-0.82, 0.76), (0.5, 0.76), (0.52, 1.52), (-0.8, 1.5)], amp=0.8)
    d.add(B, "card", lift=OBJ)
    d.add(intersect(B, rightof(0.2)), "card2", lift=FLAT, edge=0)
    for i in range(6):
        for j in range(3):
            d.add(d.fac(-0.7 + i * 0.22, 0.9 + j * 0.2, 0.018, 0.018, n=5), "card2", lift=FLAT, edge=0)
    # saw
    d.add(d.cut([(-0.68, 1.36), (-0.24, 1.36)] + zig_pts((-0.24, 1.22), (-0.62, 1.22), 8, 0.03, seed=2, jit=0.0),
                amp=0.2), "metal3", lift=DET)
    d.add(d.cut([(-0.24, 1.2), (-0.1, 1.2), (-0.1, 1.38), (-0.24, 1.38)], amp=0.3), "red", lift=DET)
    # wrench
    d.add(d.cut(ribbon_pts([(0.08, 0.92), (0.2, 1.32)], 0.05, 0.05), amp=0.3), "metal1", lift=DET)
    d.add(d.cut([(0.14, 1.3), (0.3, 1.3), (0.3, 1.46), (0.25, 1.46), (0.24, 1.38), (0.2, 1.38), (0.19, 1.46),
                 (0.14, 1.46)], amp=0.2), "metal1", lift=DET)
    # legs + shelf
    for x0 in (-0.86, 0.68):
        post(d, x0, x0 + 0.18, 0.0, 0.66, "plank2", None, lift=OBJ)
    course(d, -0.78, 0.78, 0.18, 0.08, "plank1", "plank2", lift=DET)
    for (x, y) in ((-0.5, 0.33), (-0.32, 0.33), (-0.41, 0.48)):
        K.log_end(d, x, y, 0.09, lift=DET)
    K.chip(d, 0.38, 0.32, 0.1, "rock3", 20, 4, "rock2", lift=DET)
    # tabletop
    T = course(d, -0.98, 0.98, 0.62, 0.16, "plank3", None, lift=OBJ)
    d.add(intersect(T, below(0.68)), "plank1", lift=FLAT, edge=0)
    # vise (right) + hammer + gear on top
    post(d, 0.34, 0.78, 0.78, 0.92, "metal2", "metal4", lift=DET)
    post(d, 0.4, 0.56, 0.92, 1.08, "metal1", "metal2", lift=DET)
    post(d, 0.6, 0.74, 0.92, 1.08, "metal1", "metal2", lift=DET)
    d.add(d.cut(ribbon_pts([(0.3, 1.0), (0.84, 1.0)], 0.03, 0.03), amp=0.2), "metal3", lift=TINY)
    d.add(d.cut(ribbon_pts([(-0.58, 0.8), (-0.18, 0.9)], 0.045, 0.04), amp=0.3), "plank2", lift=DET)
    d.add(d.cut([(-0.26, 0.82), (-0.12, 0.85), (-0.15, 1.04), (-0.3, 1.0)], amp=0.3), "metal2", lift=DET)
    n = 7
    pts = []
    for i in range(n):
        a = 360.0 * i / n
        for (da, r) in ((-13, 0.12), (13, 0.12), (20, 0.085), (360 / n - 20, 0.085)):
            pts.append((-0.02 + r * math.cos(math.radians(a + da)), 0.92 + r * math.sin(math.radians(a + da))))
    d.add(d.cut(pts, amp=0.2, seg=200), "copper1", lift=DET)
    d.add(d.fac(-0.02, 0.92, 0.035, 0.035, n=6), "copper2", lift=FLAT, edge=0)


# ------------------------------------------------------------------------------------
# cookpot
# ------------------------------------------------------------------------------------
@struct("cookpot")
def cookpot(d):
    # tripod behind the pot
    for (a, b) in (((-0.82, 0.0), (0.06, 1.62)), ((0.82, 0.0), (-0.06, 1.62)), ((-0.1, 0.1), (0.0, 1.6))):
        d.add(d.cut(ribbon_pts([a, b], 0.055, 0.04), amp=0.5), "bark", lift=OBJ)
    d.add(d.fac(0.0, 1.58, 0.07, 0.06, n=7), "rope", lift=DET)
    d.add(d.cut(ribbon_pts([(0.0, 1.55), (0.0, 1.06)], 0.018, 0.018), amp=0.1), "metal4", lift=TINY)
    # stone ring (behind the flames)
    for i, (x, r) in enumerate(((-0.8, 0.15), (-0.54, 0.14), (0.54, 0.14), (0.8, 0.15))):
        K.chip(d, x, 0.11, r, "stone1" if i % 2 else "stone2", 15 + i * 40, 5, "stone4", lift=DET, stretch=1.15)
    d.add(d.cut([(-0.44, 0.0), (0.44, 0.0), (0.38, 0.06), (-0.38, 0.06)], amp=0.3), "char2", lift=TINY)
    # fire under the pot
    K.fire(d, 0.0, 0.04, 1.2, glow=("fire2", 0.14, 0.4))
    for (x, r) in ((-0.3, 0.07), (0.28, 0.065)):
        K.log_end(d, x, 0.07, r, lift=TINY)
    # pot
    body = [(-0.6, 0.98), (-0.66, 0.76), (-0.56, 0.48), (-0.3, 0.33), (0.3, 0.33), (0.56, 0.48), (0.66, 0.76),
            (0.6, 0.98)]
    P = d.cut(body, amp=0.7, seg=40)
    d.add(P, "char3", lift=OBJ)
    d.add(intersect(P, poly([(0.08, 1.2), (0.9, 1.2), (0.9, 0.0), (0.1, 0.0)])), "char1", lift=FLAT, edge=0)
    d.add(intersect(P, poly([(-0.66, 0.74), (-0.56, 0.42), (-0.4, 0.34), (-0.46, 0.76)])), "metal2", lift=FLAT, edge=0)
    for x in (-0.72, 0.72):
        d.add(d.fac(x, 0.82, 0.07, 0.07, n=7), "char1", lift=DET)
    course(d, -0.72, 0.72, 0.94, 0.12, "char2", None, lift=DET)
    d.add(d.fac(0.0, 1.06, 0.62, 0.075, n=14), "stew", lift=FLAT)
    for (x, c) in ((-0.34, "sunfruit"), (-0.12, "leaf3"), (0.14, "sunfruit"), (0.36, "leaf2"), (0.02, "warm")):
        d.add(d.fac(x, 1.07, 0.06, 0.03, n=5, rot=x * 200), c, lift=TINY)
    # ladle
    d.add(d.cut(ribbon_pts([(0.22, 1.05), (0.58, 1.46)], 0.035, 0.03), amp=0.2), "plank1", lift=DET)


# ------------------------------------------------------------------------------------
# loom
# ------------------------------------------------------------------------------------
@struct("loom")
def loom(d):
    for x0 in (-0.82, 0.66):
        post(d, x0, x0 + 0.16, 0.0, 1.62, "plank1", "plank2", lift=OBJ)
        d.add(d.cut([(x0 - 0.12, 0.0), (x0 + 0.28, 0.0), (x0 + 0.2, 0.1), (x0 - 0.04, 0.1)], amp=0.3), "plank2", lift=DET)
    course(d, -0.92, 0.92, 1.5, 0.16, "plank3", "plank1", lift=OBJ)
    course(d, -0.72, 0.72, 0.3, 0.12, "plank1", "plank2", lift=DET)
    for i in range(11):
        x = -0.6 + i * 0.12
        d.add(d.cut([(x - 0.012, 0.42), (x + 0.012, 0.42), (x + 0.012, 1.5), (x - 0.012, 1.5)], amp=0.1), "linen",
              lift=TINY)
    # woven cloth: pinked stripes
    cols = ("red", "linen", "blue", "sun", "red")
    for k, c in enumerate(cols):
        y = 0.42 + k * 0.13
        top = zig_pts((-0.66, y + 0.15), (0.66, y + 0.15), 10, 0.04, seed=k, jit=0.0)
        d.add(d.cut([(0.66, y), (-0.66, y)] + top, amp=0.2), c, lift=TINY)
    d.add(d.cut([(-0.66, 0.42), (-0.5, 0.42), (-0.5, 1.02), (-0.66, 1.02)], amp=0.1), "white", lift=FLAT, edge=0, a=0.25)
    # beater bar + shuttle
    course(d, -0.78, 0.78, 1.08, 0.08, "plank2", None, lift=DET)
    d.add(d.cut([(-0.36, 1.2), (-0.2, 1.17), (0.24, 1.17), (0.4, 1.2), (0.24, 1.24), (-0.2, 1.24)], amp=0.2), "plank3",
          lift=DET)
    d.add(d.cut([(-0.08, 1.185), (0.1, 1.185), (0.1, 1.225), (-0.08, 1.225)], amp=0.1), "red", lift=FLAT, edge=0)
    # spools on the top beam + fibre basket
    for (x, c, c2) in ((-0.5, "red", "red2"), (0.46, "blue", "blue2")):
        post(d, x - 0.08, x + 0.08, 1.66, 1.84, c, c2, lift=DET)
        course(d, x - 0.11, x + 0.11, 1.64, 0.04, "plank2", None, lift=TINY)
        course(d, x - 0.11, x + 0.11, 1.82, 0.04, "plank2", None, lift=TINY)
    for (tx, c) in ((-0.2, "leaf3"), (-0.1, "leaf2"), (0.02, "leaf4"), (0.1, "leaf3")):
        d.add(d.leaf((0.95 + tx * 0.3, 0.2), (0.95 + tx * 1.4, 0.48), 0.07, amp=0.3), c, lift=DET)
    B = d.cut([(0.74, 0.0), (1.12, 0.0), (1.16, 0.26), (0.7, 0.26)], amp=0.5)
    d.add(B, "rope", lift=OBJ)
    d.add(intersect(B, rightof(1.0)), "rope2", lift=FLAT, edge=0)
    for y in (0.07, 0.15):
        d.add(intersect(d.cut([(0.7, y), (1.16, y), (1.16, y + 0.025), (0.7, y + 0.025)], amp=0.1), B), "rope2",
              lift=FLAT, edge=0)


# ------------------------------------------------------------------------------------
# market: counter with crates, striped zig-zag awning
# ------------------------------------------------------------------------------------
@struct("market")
def market(d):
    for x in (-0.86, 0.72):
        post(d, x, x + 0.14, 0.5, 1.62, "plank1", "plank2", lift=OBJ)
    # goods
    for (x0, fill) in ((-0.72, "berry"), (0.08, "sunfruit")):
        C = d.cut([(x0, 0.6), (x0 + 0.56, 0.6), (x0 + 0.56, 0.86), (x0, 0.86)], amp=0.5)
        for k in range(5):
            K.berry(d, x0 + 0.08 + k * 0.1, 0.9 + (k % 2) * 0.03, 0.065, col=fill, lift=TINY)
        d.add(C, "card", lift=DET)
        d.add(intersect(C, rightof(x0 + 0.4)), "card2", lift=FLAT, edge=0)
        d.add(d.cut([(x0 + 0.04, 0.7), (x0 + 0.52, 0.7), (x0 + 0.52, 0.73), (x0 + 0.04, 0.73)], amp=0.1), "card2",
              lift=FLAT, edge=0)
    for (x, y) in ((0.76, 0.66), (0.86, 0.66)):
        d.add(d.fac(x, y, 0.06, 0.06, n=6), "glass", lift=DET)
    # counter
    Cn = d.cut([(-0.98, 0.0), (0.98, 0.0), (0.98, 0.6), (-0.98, 0.6)], amp=0.8)
    d.add(Cn, "plank3", lift=OBJ)
    d.add(intersect(Cn, rightof(0.6)), "plank1", lift=FLAT, edge=0)
    for x in (-0.66, -0.33, 0.0, 0.33, 0.66):
        d.add(intersect(d.cut([(x - 0.012, 0.0), (x + 0.012, 0.0), (x + 0.012, 0.6), (x - 0.012, 0.6)], amp=0.1), Cn),
              "plank1", lift=FLAT, edge=0)
    course(d, -1.04, 1.04, 0.56, 0.1, "plank1", "plank2", lift=DET)
    # sign
    d.add(d.cut([(-0.3, 0.16), (0.3, 0.16), (0.3, 0.44), (-0.3, 0.44)], amp=0.4), "linen", lift=DET)
    coin(d, 0.0, 0.3, 0.1, lift=TINY)
    # awning: alternating stripes, pinked hem
    top_y, hem_y = 2.02, 1.48
    aw = [(-0.86, top_y), (0.86, top_y)] + zig_pts((1.06, hem_y), (-1.06, hem_y), 10, 0.1, seed=6, jit=0.0)
    A = d.cut(aw, amp=0.4, seg=80)
    d.add(A, "linen", lift=OBJ)
    for i in range(10):
        if i % 2 == 0:
            xa, xb = -1.06 + i * 0.212, -1.06 + (i + 1) * 0.212
            d.add(intersect(A, poly([(xa * 0.81, top_y + 0.1), (xb * 0.81, top_y + 0.1), (xb, hem_y - 0.2),
                                     (xa, hem_y - 0.2)])), "red", lift=FLAT, edge=0)
    d.add(intersect(A, halfplane(0.0, 1.7, 0.0, -1.0)), "linen2", lift=FLAT, edge=0, a=0.35)
    course(d, -0.9, 0.9, 1.98, 0.08, "red2", None, lift=DET)
    # pennant
    d.add(d.cut(ribbon_pts([(0.0, 2.04), (0.0, 2.42)], 0.018, 0.018), amp=0.1), "plank2", lift=DET)
    d.add(d.cut([(0.01, 2.42), (0.3, 2.34), (0.01, 2.25)], amp=0.2), "yellow", lift=DET)


# ------------------------------------------------------------------------------------
# lantern (1x1): post at x=0, lamp hanging to the right; engine light at (0, 1.3)
# ------------------------------------------------------------------------------------
@struct("lantern")
def lantern(d):
    cx, cy = 0.27, 1.06
    d.glow(cx, cy + 0.05, 0.5, "warm", a=0.45)
    K.chip(d, 0.0, 0.06, 0.16, "rock3", 10, 5, "rock2", lift=DET, stretch=1.2)
    post(d, -0.06, 0.06, 0.0, 1.46, "bark", "bark2", lift=OBJ)
    d.add(d.cut([(-0.09, 1.4), (0.36, 1.43), (0.36, 1.49), (-0.09, 1.5)], amp=0.3), "bark", lift=DET)
    d.add(d.cut([(0.04, 1.42), (0.14, 1.42), (0.04, 1.32)], amp=0.1), "bark2", lift=DET)
    d.add(d.cut(ribbon_pts([(cx, 1.43), (cx, 1.28)], 0.012, 0.012), amp=0.1), "metal4", lift=TINY)
    # lamp: pointed cap, glowing pane with flame, base plate
    d.add(d.cut([(cx - 0.13, cy + 0.17), (cx + 0.13, cy + 0.17), (cx, cy + 0.28)], amp=0.2), "metal4", lift=DET)
    F = d.cut([(cx - 0.11, cy - 0.15), (cx + 0.11, cy - 0.15), (cx + 0.12, cy + 0.18), (cx - 0.12, cy + 0.18)], amp=0.2)
    d.add(F, "metal4", lift=DET)
    G = d.cut([(cx - 0.075, cy - 0.11), (cx + 0.075, cy - 0.11), (cx + 0.08, cy + 0.14), (cx - 0.08, cy + 0.14)],
              amp=0.2)
    d.add(G, "warm", lift=FLAT, glow=("warm", 0.12, 0.6))
    d.add(d.cut(K.flame_pts(cx, cy - 0.1, 0.04, 0.17, 0.0, 1, 5), amp=0.1), "fire2", lift=FLAT, edge=0)
    d.add(d.cut(K.flame_pts(cx, cy - 0.1, 0.022, 0.1, 0.0, 1, 6), amp=0.1), "fire3", lift=FLAT, edge=0)
    d.add(poly([(cx - 0.008, cy - 0.11), (cx + 0.008, cy - 0.11), (cx + 0.008, cy + 0.14), (cx - 0.008, cy + 0.14)]),
          "metal4", lift=FLAT, edge=0)
    d.add(d.cut([(cx - 0.14, cy - 0.21), (cx + 0.14, cy - 0.21), (cx + 0.12, cy - 0.14), (cx - 0.12, cy - 0.14)],
                amp=0.2), "metal2", lift=DET)


# ------------------------------------------------------------------------------------
# drone hut: stepped copper dome with a landing pad on the left
# ------------------------------------------------------------------------------------
@struct("drone_hut")
def drone_hut(d):
    # landing pad (left)
    post(d, -0.76, -0.66, 0.0, 0.5, "plank1", "plank2", lift=OBJ)
    d.add(d.fac(-0.71, 0.5, 0.3, 0.09, n=12), "metal4", lift=DET)
    d.add(d.fac(-0.71, 0.54, 0.28, 0.08, n=12), "metal1", lift=FLAT)
    d.add(d.fac(-0.71, 0.54, 0.19, 0.05, n=10), "beacon2", lift=FLAT, edge=0)
    d.add(d.fac(-0.71, 0.54, 0.14, 0.035, n=10), "metal1", lift=FLAT, edge=0)
    # antenna
    d.add(d.cut(ribbon_pts([(0.26, 1.3), (0.34, 1.92)], 0.025, 0.02), amp=0.1), "metal4", lift=DET)
    d.add(d.fac(0.345, 1.94, 0.06, 0.06, n=7), "berry", lift=DET)
    d.add(d.fac(0.33, 1.955, 0.018, 0.018, n=5), "white", lift=FLAT, edge=0)
    # stepped dome
    tiers = [(0.06, 0.72, 0.3), (0.34, 0.64, 0.28), (0.6, 0.53, 0.27), (0.85, 0.4, 0.24), (1.07, 0.25, 0.2)]
    for k, (y, hw, h) in enumerate(tiers):
        col = "copper1" if k % 2 == 0 else "copper3"
        S = d.cut([(0.05 - hw, y), (0.05 + hw, y), (0.05 + hw * 0.9, y + h), (0.05 - hw * 0.9, y + h)], amp=0.6, seg=44)
        d.add(S, col, lift=OBJ if k == 0 else DET)
        d.add(intersect(S, rightof(0.05 + hw * 0.4)), "copper2", lift=FLAT, edge=0)
        for j in range(-2, 3):
            if abs(j * 0.2) < hw * 0.8:
                bolt(d, 0.05 + j * hw * 0.38, y + h * 0.5, 0.018, "copper2")
    # sprout on top
    d.add(d.cut(ribbon_pts([(0.05, 1.25), (0.06, 1.38)], 0.03, 0.025), amp=0.1), "sprout2", lift=DET)
    K.big_leaf(d, (0.05, 1.36), (-0.15, 1.48), 0.12, "sprout", "sprout3", lift=DET, bend=0.05)
    K.big_leaf(d, (0.06, 1.36), (0.26, 1.52), 0.13, "sprout", "sprout3", lift=DET, bend=-0.05)
    # porch + door + window
    course(d, -0.3, 0.42, 0.0, 0.08, "plank1", "plank2", lift=DET)
    d.add(d.cut([(-0.24, 0.08), (0.34, 0.08), (0.34, 0.5), (0.05, 0.74), (-0.24, 0.5)], amp=0.4), "copper2", lift=DET)
    Dr = d.cut([(-0.17, 0.08), (0.27, 0.08), (0.27, 0.48), (0.05, 0.66), (-0.17, 0.48)], amp=0.3)
    d.add(Dr, "mouth", lift=FLAT)
    d.add(intersect(Dr, rightof(0.14)), "ink", lift=FLAT, edge=0)
    d.add(d.fac(0.4, 0.98, 0.08, 0.08, n=8, rot=22.5), "copper2", lift=DET)
    d.add(d.fac(0.4, 0.98, 0.055, 0.055, n=8, rot=22.5), "warm", lift=FLAT)
    # flag
    d.add(d.cut(ribbon_pts([(-0.44, 0.66), (-0.44, 1.08)], 0.02, 0.02), amp=0.1), "plank2", lift=DET)
    d.add(d.cut([(-0.43, 1.08), (-0.2, 1.02), (-0.43, 0.95)], amp=0.2), "yellow", lift=DET)


# ------------------------------------------------------------------------------------
# vault: stone strongroom with an octagonal steel door
# ------------------------------------------------------------------------------------
@struct("vault")
def vault(d):
    W = d.cut([(-0.84, 0.18), (0.84, 0.18), (0.84, 1.3), (-0.84, 1.3)], amp=0.7)
    d.add(W, "stone2", lift=OBJ)
    for k in range(5):
        y = 0.2 + k * 0.22
        off = 0.14 if k % 2 else 0.0
        for j in range(5):
            x = -0.84 + off + j * 0.36 - (0.14 if k % 2 else 0.0)
            d.add(intersect(d.cut([(x + 0.02, y + 0.02), (x + 0.34, y + 0.02), (x + 0.34, y + 0.2), (x + 0.02, y + 0.2)],
                                  amp=0.4), W), "stone1" if (j + k) % 3 else "stone3", lift=TINY)
    d.add(intersect(W, rightof(0.5)), "stone4", lift=FLAT, edge=0, a=0.5)
    # pilasters
    for x in (-0.84, 0.66):
        post(d, x, x + 0.18, 0.18, 1.3, "stone3", "stone1", lift=DET)
    # cornice + pediment with coin
    course(d, -0.98, 0.98, 1.28, 0.12, "stone3", "stone2", lift=DET)
    course(d, -0.86, 0.86, 1.4, 0.08, "stone1", "stone2", lift=DET)
    P = d.cut([(-0.82, 1.48), (0.82, 1.48), (0.0, 1.84)], amp=0.5)
    d.add(P, "stone3", lift=DET)
    d.add(intersect(P, rightof(0.0)), "stone1", lift=FLAT, edge=0)
    coin(d, 0.0, 1.6, 0.1, lift=TINY)
    # octagonal door
    cx, cy, r = 0.0, 0.72, 0.42
    d.add(d.fac(cx, cy, r + 0.05, r + 0.05, n=8, amp=0.01, rot=22.5), "steel2", lift=DET)
    Dd = d.fac(cx, cy, r, r, n=8, amp=0.01, rot=22.5)
    d.add(Dd, "steel1", lift=TINY)
    d.add(intersect(Dd, halfplane(cx, cy, 0.7, -0.7)), "steel2", lift=FLAT, edge=0)
    d.add(intersect(Dd, halfplane(cx - 0.12, cy + 0.12, -0.7, 0.7)), "steel3", lift=FLAT, edge=0)
    for i in range(8):
        a = math.radians(22.5 + 45 * i)
        bolt(d, cx + (r - 0.06) * math.cos(a), cy + (r - 0.06) * math.sin(a), 0.028, "metal4")
    for i in range(3):
        a = math.radians(90 + 120 * i)
        d.add(d.cut(ribbon_pts([(cx, cy), (cx + 0.24 * math.cos(a), cy + 0.24 * math.sin(a))], 0.03, 0.03), amp=0.1),
              "gold", lift=TINY)
        d.add(d.fac(cx + 0.24 * math.cos(a), cy + 0.24 * math.sin(a), 0.04, 0.04, n=6), "gold2", lift=TINY)
    d.add(d.fac(cx, cy, 0.08, 0.08, n=8), "gold", lift=TINY)
    d.add(d.fac(cx - 0.015, cy + 0.015, 0.035, 0.035, n=6), "gold3", lift=FLAT, edge=0)
    plinth(d, -0.96, 0.96, 0.0, 0.2, n=5)


# ------------------------------------------------------------------------------------
# star shrine: stepped plinth, faceted column, big glowing paper star
# ------------------------------------------------------------------------------------
@struct("star_shrine")
def star_shrine(d):
    sx, sy = 0.0, 2.18
    d.glow(sx, sy, 0.56, "star1", a=0.42)
    # side obelisks with small shards
    for x in (-0.72, 0.72):
        O = d.cut([(x - 0.1, 0.5), (x + 0.1, 0.5), (x + 0.07, 1.02), (x, 1.14), (x - 0.07, 1.02)], amp=0.4)
        d.add(O, "stone1", lift=OBJ)
        d.add(intersect(O, rightof(x + 0.01)), "stone2", lift=FLAT, edge=0)
        K.shard(d, x, 1.1, 0.045, 0.22, 0, "star1", "star2", "star3", lift=DET, glow=("star1", 0.06, 0.4))
    # stepped plinth
    for k, (y, hw, h) in enumerate(((0.0, 0.98, 0.22), (0.22, 0.8, 0.18), (0.4, 0.6, 0.16))):
        S = d.cut([(-hw, y), (hw, y), (hw - 0.03, y + h), (-hw + 0.03, y + h)], amp=0.7)
        d.add(S, "stone3" if k % 2 == 0 else "stone1", lift=OBJ)
        d.add(intersect(S, rightof(hw * 0.5)), "stone2", lift=FLAT, edge=0)
        d.add(intersect(S, above(y + h - 0.04)), "white", lift=FLAT, edge=0, a=0.35)
    # column
    C = d.cut([(-0.22, 0.56), (0.22, 0.56), (0.17, 1.52), (-0.17, 1.52)], amp=0.6)
    d.add(C, "stone3", lift=OBJ)
    d.add(intersect(C, rightof(0.05)), "stone1", lift=FLAT, edge=0)
    for y in (0.78, 1.04, 1.28):
        d.add(intersect(d.cut([(-0.3, y), (0.3, y), (0.3, y + 0.025), (-0.3, y + 0.025)], amp=0.1), C), "stone2",
              lift=FLAT, edge=0)
    d.add(d.cut([(-0.08, 0.66), (-0.04, 0.66), (-0.04, 1.44), (-0.08, 1.44)], amp=0.1), "star3", lift=FLAT, edge=0,
          a=0.8)
    course(d, -0.32, 0.32, 1.5, 0.1, "stone3", "stone2", lift=DET)
    # gold cradle
    d.add(d.cut([(-0.34, 1.6), (0.34, 1.6), (0.42, 1.86), (0.22, 1.72), (-0.22, 1.72), (-0.42, 1.86)], amp=0.3), "gold",
          lift=DET)
    d.add(d.cut([(0.0, 1.6), (0.34, 1.6), (0.42, 1.86), (0.22, 1.72), (0.0, 1.72)], amp=0.2), "gold2", lift=FLAT,
          edge=0)
    # star
    st = d.star(sx, sy, 0.5, 0.23, 5, 90.0, amp=0.4)
    d.add(st, "star1", lift=OBJ, glow=("star1", 0.18, 0.55))
    d.add(intersect(st, halfplane(sx, sy, 0.8, -0.6)), "star2", lift=FLAT, edge=0)
    d.add(d.star(sx - 0.02, sy + 0.02, 0.2, 0.09, 5, 90.0, amp=0.2), "star3", lift=TINY)
    d.add(d.star(sx - 0.02, sy + 0.02, 0.07, 0.03, 4, 45.0, amp=0.1), "white", lift=FLAT, edge=0)
    for (x, y, r) in ((-0.56, 2.42, 0.06), (0.6, 2.58, 0.05), (0.5, 1.82, 0.04), (-0.48, 1.9, 0.035)):
        d.add(d.star(x, y, r, r * 0.26, 4, 90.0, amp=0.05), "star3", lift=TINY)


# ------------------------------------------------------------------------------------
# beacon: tall tower of stacked paper blocks carrying a big faceted crystal (~3.8 tall)
# ------------------------------------------------------------------------------------
@struct("beacon")
def beacon(d):
    gx, gy = 0.0, 3.24
    d.glow(gx, gy - 0.05, 0.62, "beacon1", a=0.45)
    # tower blocks (tapering), alternating stone / steel bands
    blocks = [(0.0, 0.92, 0.3, "stone2", "stone4"), (0.3, 0.74, 0.36, "stone3", "stone2"),
              (0.66, 0.62, 0.42, "steel1", "steel2"), (1.08, 0.54, 0.42, "stone3", "stone2"),
              (1.5, 0.47, 0.42, "steel1", "steel2"), (1.92, 0.41, 0.38, "stone3", "stone2"),
              (2.3, 0.36, 0.3, "steel1", "steel2")]
    for k, (y, hw, h, c, c2) in enumerate(blocks):
        S = d.cut([(-hw, y), (hw, y), (hw * 0.96, y + h), (-hw * 0.96, y + h)], amp=0.7, seg=44)
        d.add(S, c, lift=OBJ if k < 2 else MID)
        d.add(intersect(S, rightof(hw * 0.38)), c2, lift=FLAT, edge=0)
        d.add(intersect(S, above(y + h - 0.035)), "white", lift=FLAT, edge=0, a=0.3)
    # windows + door
    for y in (1.18, 1.98):
        window(d, -0.06, y, 0.16, 0.24, frame="steel2", pane="beacon1", arch=True, cross=False)
    d.add(d.cut([(-0.24, 0.3), (0.16, 0.3), (0.16, 0.66), (-0.04, 0.84), (-0.24, 0.66)], amp=0.4), "steel2", lift=DET)
    d.add(d.cut([(-0.18, 0.3), (0.1, 0.3), (0.1, 0.62), (-0.04, 0.75), (-0.18, 0.62)], amp=0.3), "mouth", lift=FLAT)
    # glowing seams climbing the tower
    for (x, y0, y1) in ((-0.46, 0.7, 1.46), (0.36, 1.12, 1.88), (-0.3, 1.96, 2.56)):
        d.add(d.cut(ribbon_pts([(x, y0), (x + 0.02, y1)], 0.02, 0.02), amp=0.1), "beacon2", lift=FLAT, edge=0)
    # gold cradle prongs
    for (a, b) in (((-0.34, 2.6), (-0.42, 3.1)), ((0.34, 2.6), (0.42, 3.1))):
        d.add(d.cut(ribbon_pts([a, b], 0.06, 0.0, tip=True), amp=0.3), "gold", lift=DET)
    d.add(d.cut([(-0.42, 2.58), (0.42, 2.58), (0.32, 2.74), (-0.32, 2.74)], amp=0.4), "gold", lift=DET)
    d.add(d.cut([(0.06, 2.58), (0.42, 2.58), (0.32, 2.74), (0.06, 2.74)], amp=0.2), "gold2", lift=FLAT, edge=0)
    # crystal: elongated faceted gem
    top, bot = (gx + 0.02, gy + 0.6), (gx, gy - 0.54)
    L, Rt = (gx - 0.32, gy + 0.06), (gx + 0.32, gy + 0.02)
    gem = [bot, Rt, (gx + 0.22, gy + 0.34), top, (gx - 0.22, gy + 0.36), L]
    G = d.cut(gem, amp=0.4, seg=60)
    d.add(G, "beacon2", lift=OBJ, glow=("beacon1", 0.3, 0.6))
    c = (gx - 0.04, gy + 0.08)
    d.add(poly([L, (gx - 0.22, gy + 0.36), top, c]), "beacon1", lift=FLAT, edge=0.5)
    d.add(poly([Rt, (gx + 0.22, gy + 0.34), top, c]), "beacon2", lift=FLAT, edge=0.5)
    d.add(poly([bot, Rt, c]), "beacon4", lift=FLAT, edge=0)
    d.add(poly([(gx - 0.2, gy + 0.08), (gx - 0.14, gy + 0.32), (gx - 0.04, gy + 0.46), (gx - 0.1, gy + 0.1)]),
          "beacon3", lift=FLAT, edge=0)
    for (x, y, r) in ((-0.62, 3.56, 0.07), (0.6, 3.7, 0.055), (0.64, 2.9, 0.045), (-0.56, 2.84, 0.04)):
        d.add(d.star(x, y, r, r * 0.26, 4, 90.0, amp=0.05), "beacon3", lift=TINY)
    plinth(d, -1.0, 1.0, 0.0, 0.18, n=5)
