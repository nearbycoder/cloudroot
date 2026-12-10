"""Resource nodes (trees, rocks, plants, crystals, chest) - pivot at the ground contact point."""
import math
from lib2d import (sprite, circle, ellipse, egg, roundpoly, rrect, rect, poly, union, leaf, leaf_mid, blob,
                   stroke, bez, smooth, arc_pts, above, below, leftof, rightof, halfplane, star,
                   shade, light, mix, sparkle_shape, rng, Shape, ring, sector)

INK = "outline"


# ------------------------------------------------------------------------------------
# shared builders
# ------------------------------------------------------------------------------------
def trunk(d, h=0.62, w=0.2, flare=0.1, col="bark", lean=0.0, knot=True):
    hw = w / 2
    pts = [(-hw - flare, 0.0), (-hw, 0.075), (-hw * 0.92 + lean, h), (hw * 0.92 + lean, h),
           (hw, 0.075), (hw + flare + 0.01, 0.0)]
    t = roundpoly(pts, [0.035, 0.09, 0.0, 0.0, 0.09, 0.035])
    # root notches at the base
    d.tone(t, col, sh=0.07, hl=0.025, ldir=(-1.0, 0.25))
    dk = shade(col, 1.2)
    d.line(bez((-hw * 0.45, 0.05), (-hw * 0.3, 0.2), (-hw * 0.5, 0.36)), w=d.px(3), w1=d.px(1.5), c=dk)
    d.line(bez((hw * 0.35, 0.12), (hw * 0.5, 0.3), (hw * 0.3, 0.46)), w=d.px(3), w1=d.px(1.5), c=dk)
    d.line(bez((-0.02, 0.0), (0.0, 0.03), (0.01, 0.07)), w=d.px(3), w1=d.px(1), c=dk)
    if knot:
        d.fill(ellipse(hw * 0.15, 0.27, 0.028, 0.036), dk)
        d.fill(ellipse(hw * 0.15 - 0.005, 0.276, 0.014, 0.02), shade(col, 2.0))
    return t


def canopy(d, clumps, col="leaf", sh=0.15, hl=0.05, shc=None, hlc=None, arcs=(), dabs=()):
    shape = union(*[circle(x, y, r) for x, y, r in clumps])
    d.tone(shape, col, sh=sh, hl=hl, shc=shc, hlc=hlc)
    dk = shc or shade(col)
    for (x, y, r, a0, a1) in arcs:
        d.line(arc_pts(x, y, r, a0, a1), w=d.px(4), wfun=lambda t: d.px(1.5 + 3.0 * math.sin(math.pi * t)), c=dk)
    lt = hlc or light(col, 1.3)
    for (x, y, s, rot) in dabs:
        d.fill(ellipse(x, y, s, s * 0.55, rot=rot), lt)
    return shape


# ------------------------------------------------------------------------------------
# trees
# ------------------------------------------------------------------------------------
@sprite("tree_oak", "nodes")
def tree_oak(d):
    t = trunk(d, h=0.62, w=0.25, flare=0.11)
    d.fill(t & ellipse(0.0, 0.62, 0.24, 0.14), shade("bark", 1.5))
    # back bumps (depth)
    for (x, y, r) in ((-0.56, 1.36, 0.17), (0.57, 1.34, 0.16), (0.2, 1.72, 0.15), (-0.18, 1.7, 0.14)):
        d.tone(circle(x, y, r), "leaf_dark", sh=0.05, hl=0.0, shc=shade("leaf_dark", 1.0))
    clumps = [(-0.28, 1.46, 0.3), (0.3, 1.47, 0.29), (0.0, 1.55, 0.27),
              (-0.45, 1.1, 0.27), (0.46, 1.11, 0.26),
              (-0.21, 0.84, 0.29), (0.24, 0.85, 0.28), (0.0, 1.15, 0.36)]
    canopy(d, clumps, sh=0.15, hl=0.055,
           arcs=[(-0.21, 0.93, 0.2, 200, 330), (0.26, 0.94, 0.19, 215, 340), (0.02, 1.3, 0.2, 210, 330),
                 (-0.43, 1.2, 0.16, 230, 320), (0.44, 1.21, 0.15, 220, 320), (0.31, 1.55, 0.15, 225, 320)],
           dabs=[(-0.4, 1.58, 0.045, 30), (-0.27, 1.66, 0.03, 20), (-0.56, 1.26, 0.03, 50), (-0.12, 1.36, 0.028, 30)])


# ------------------------------------------------------------------------------------
# rocks
# ------------------------------------------------------------------------------------
def rock_body(d, sil, ridge, col="rock", top=None, front_sh=None, r=0.11, crease=None):
    """Chunky rock: silhouette polygon (rounded), a top plane above a smile-shaped ridge.
    Returns (S_local, top_local)."""
    S = roundpoly(sil, r)
    top_c = top or light(col, 1.4)
    x0, y0, x1, y1 = S.bounds()
    d.tone(S, col, sh=front_sh or 0.13 * (y1 - y0), hl=0.0, shc=shade(col, 1.1))
    if crease:   # right-hand side facet in shadow
        (ax, ay), (bx, by) = crease
        side = S & halfplane(ax, ay, by - ay, -(bx - ax))
        d.fill(side, shade(col, 0.75))
    # top plane = S above the ridge (ridge points left->right, smile shaped => convex region)
    region = poly(list(ridge) + [(ridge[-1][0] + 5, ridge[-1][1]), (ridge[-1][0] + 5, 50), (ridge[0][0] - 5, 50),
                                 (ridge[0][0] - 5, ridge[0][1])])
    T = S & region
    d.tone(T, top_c, sh=0.0, hl=0.03 * (y1 - y0) + 0.012, line=True, lc=shade(col, 1.9))
    return S, T


@sprite("rock_boulder", "nodes")
def rock_boulder(d):
    sil = [(-0.43, 0.02), (0.44, 0.02), (0.47, 0.28), (0.3, 0.66), (0.02, 0.74), (-0.28, 0.68), (-0.46, 0.34)]
    ridge = [(-0.47, 0.37), (-0.25, 0.33), (0.05, 0.3), (0.3, 0.33), (0.48, 0.4)]
    S, T = rock_body(d, sil, ridge, "rock", top="rock_light", crease=((0.27, 0.33), (0.34, 0.0)))
    dk = shade("rock", 1.5)
    # cracks / chips on the front face
    d.line([(-0.2, 0.3), (-0.17, 0.2), (-0.21, 0.12)], w=d.px(3), w1=d.px(1.5), c=dk)
    d.line([(-0.17, 0.2), (-0.1, 0.15)], w=d.px(2.5), w1=d.px(1), c=dk)
    d.line([(0.2, 0.28), (0.24, 0.17)], w=d.px(3), w1=d.px(1.2), c=dk)
    # little pebble at the foot
    p = roundpoly([(0.3, -0.01), (0.52, -0.01), (0.53, 0.08), (0.44, 0.15), (0.33, 0.12)], 0.05)
    d.tone(p, "rock", sh=0.035, hl=0.0, shc=shade("rock", 1.1), line=True)
    d.fill(p & above(0.09), "rock_light")


ORE_SIL = [(-0.44, 0.02), (0.43, 0.02), (0.47, 0.24), (0.36, 0.56), (0.08, 0.68), (-0.24, 0.64), (-0.45, 0.4)]
ORE_RIDGE = [(-0.47, 0.42), (-0.2, 0.33), (0.08, 0.29), (0.3, 0.31), (0.5, 0.36)]
ORE_CREASE = ((0.3, 0.31), (0.36, 0.0))


def nugget_shape(x, y, r, seed, n=6, rot=0.0):
    R = rng("nug", seed)
    pts = []
    for i in range(n):
        a = math.radians(rot + 360.0 * i / n + R.uniform(-12, 12))
        rr = r * R.uniform(0.78, 1.08)
        pts.append((x + rr * math.cos(a), y + rr * 0.92 * math.sin(a)))
    return roundpoly(pts, r * 0.32)


def nugget(d, x, y, r, col, seed, clip=None, lc=None, glint=True, shc=None, hlc=None):
    s = nugget_shape(x, y, r, seed)
    if clip is not None:
        s = s & clip
    d.tone(s, col, sh=r * 0.42, hl=r * 0.22, line=True, lc=lc or INK, shc=shc, hlc=hlc)
    if glint:
        d.dot(x - r * 0.35, y + r * 0.3, r * 0.17, "white")


def ore_rock(d, seed=0):
    return rock_body(d, ORE_SIL, ORE_RIDGE, "rock", top="rock_light", crease=ORE_CREASE)


@sprite("rock_coal", "nodes")
def rock_coal(d):
    S, T = ore_rock(d)
    for i, (x, y, r) in enumerate(((-0.2, 0.18, 0.1), (0.12, 0.14, 0.085), (-0.05, 0.45, 0.09), (0.25, 0.44, 0.065),
                                   (0.33, 0.12, 0.06))):
        nugget(d, x, y, r, "coal", i + 10, clip=S, shc="#1E1D24", hlc="#55545E")


def iron_veins(d, S, paths, w):
    from lib2d import stroke as _st
    for path in paths:
        d.fill(_st(path, w) & S, "#7F93B0", line=True)
        d.fill(_st([(x - w * 0.12, y + w * 0.2) for x, y in path], w * 0.42) & S, "#E4ECF7")


@sprite("rock_iron", "nodes")
def rock_iron(d):
    S, T = ore_rock(d)
    iron_veins(d, S, ([(-0.44, 0.3), (-0.3, 0.24), (-0.22, 0.3), (-0.08, 0.17), (0.02, 0.2)],
                      [(-0.05, 0.52), (0.06, 0.44), (0.14, 0.5), (0.27, 0.41)]), 0.04)
    for i, (x, y, r) in enumerate(((0.16, 0.17, 0.075), (-0.3, 0.44, 0.062), (0.33, 0.11, 0.05), (-0.18, 0.1, 0.05))):
        nugget(d, x, y, r, "#C9D6E6", i + 20, clip=S, shc="#8496B4", hlc="#F4F8FF")


@sprite("rock_gold", "nodes")
def rock_gold(d):
    S, T = ore_rock(d)
    for i, (x, y, r) in enumerate(((-0.2, 0.17, 0.095), (0.14, 0.15, 0.08), (-0.04, 0.46, 0.085), (0.26, 0.42, 0.06),
                                   (0.34, 0.12, 0.05))):
        nugget(d, x, y, r, "gold", i + 30, clip=S, shc="gold_dark", hlc="#FFF1A8")
    d.glint(-0.27, 0.27, 0.06)
    d.glint(0.07, 0.56, 0.05)


# ------------------------------------------------------------------------------------
# meadow plants
# ------------------------------------------------------------------------------------
@sprite("tree_oak_b", "nodes")
def tree_oak_b(d):
    t = trunk(d, h=0.6, w=0.24, flare=0.1)
    d.fill(t & ellipse(0.0, 0.6, 0.24, 0.13), shade("bark", 1.5))
    # branch fork peeking under the canopy
    d.line(bez((0.04, 0.5), (0.1, 0.6), (0.2, 0.66)), w=0.07, w1=0.04, c="bark", kind="solid")
    cx, cy, R = 0.0, 1.19, 0.56
    bumps = []
    for i in range(11):
        a = math.radians(90 + 360.0 * i / 11 + 8)
        bumps.append((cx + (R - 0.02) * math.cos(a), cy + (R - 0.05) * math.sin(a) * 0.98, 0.17))
    body = union(circle(cx, cy, R), *[circle(x, y, r) for x, y, r in bumps])
    d.tone(body, "leaf", sh=0.16, hl=0.06, shc=shade("leaf", 1.1))
    dk = shade("leaf", 1.1)
    for (x, y, r, a0, a1) in ((-0.22, 1.0, 0.2, 200, 330), (0.22, 0.98, 0.2, 210, 335), (0.0, 1.3, 0.22, 205, 335),
                              (-0.36, 1.38, 0.15, 220, 320), (0.36, 1.36, 0.15, 215, 330)):
        d.line(arc_pts(x, y, r, a0, a1), w=d.px(4), wfun=lambda t: d.px(1.5 + 3.0 * math.sin(math.pi * t)), c=dk)
    # little blossoms
    for (x, y) in ((-0.3, 1.5), (0.18, 1.58), (0.42, 1.12), (-0.46, 1.08), (0.02, 0.86), (-0.08, 1.6)):
        for k in range(5):
            a = math.radians(90 + 72 * k)
            d.dot(x + 0.03 * math.cos(a), y + 0.03 * math.sin(a), 0.026, "petal_white")
        d.dot(x, y, 0.018, "petal_yellow")
    lt = light("leaf", 1.3)
    for (x, y, s_, rot) in ((-0.42, 1.55, 0.045, 30), (-0.28, 1.66, 0.03, 20), (-0.55, 1.3, 0.03, 50)):
        d.fill(ellipse(x, y, s_, s_ * 0.55, rot=rot), lt)


def berry(d, x, y, r):
    d.tone(circle(x, y, r), "berry", sh=r * 0.35, hl=0.0, line=True)
    d.dot(x - r * 0.35, y + r * 0.35, r * 0.28, "white")


@sprite("bush_berry", "nodes")
def bush_berry(d):
    for (x, y, r) in ((-0.3, 0.42, 0.17), (0.3, 0.46, 0.16), (0.02, 0.62, 0.16)):
        d.tone(circle(x, y, r), "leaf_dark", sh=0.05, hl=0.0)
    clumps = [(-0.25, 0.28, 0.23), (0.26, 0.3, 0.22), (0.0, 0.42, 0.28), (-0.06, 0.22, 0.24), (0.12, 0.22, 0.22)]
    body = union(*[circle(x, y, r) for x, y, r in clumps]) & above(0.0)
    d.tone(body, "leaf", sh=0.12, hl=0.045)
    dk = shade("leaf", 1.1)
    for (x, y, r, a0, a1) in ((-0.22, 0.33, 0.15, 210, 320), (0.24, 0.35, 0.14, 220, 330), (0.0, 0.5, 0.16, 215, 325)):
        d.line(arc_pts(x, y, r, a0, a1), w=d.px(4), wfun=lambda t: d.px(1.5 + 3.0 * math.sin(math.pi * t)), c=dk)
    for (x, y, r) in ((-0.2, 0.42, 0.058), (-0.12, 0.36, 0.052), (-0.24, 0.32, 0.048),
                      (0.18, 0.5, 0.055), (0.26, 0.42, 0.05),
                      (0.04, 0.2, 0.056), (0.13, 0.15, 0.05), (-0.33, 0.14, 0.045), (0.02, 0.62, 0.05)):
        berry(d, x, y, r)
    d.fill(ellipse(-0.3, 0.58, 0.04, 0.022, rot=30), light("leaf", 1.3))


def flower(d, x, y, r, petal, centre="petal_yellow", n=5, rot=90.0, line=True):
    pc = []
    for k in range(n):
        a = math.radians(rot + 360.0 * k / n)
        pc.append(circle(x + r * 0.55 * math.cos(a), y + r * 0.55 * math.sin(a), r * 0.48))
    petals = union(*pc)
    d.tone(petals, petal, sh=r * 0.22, hl=0.0, line=line)
    d.fill(circle(x, y, r * 0.3), centre, line=line, lc=shade(centre, 1.6))
    d.dot(x - r * 0.1, y + r * 0.1, r * 0.1, "white")


def blade(d, x, y, h, lean, w, col):
    pts = bez((x, y), (x + lean * 0.2, y + h * 0.5), (x + lean, y + h))
    d.line(pts, w=w, w1=0.0, c=col, kind="solid")


@sprite("flowers", "nodes")
def flowers(d):
    gc = "leaf"
    for (x, h, lean) in ((-0.28, 0.22, -0.1), (-0.18, 0.3, -0.04), (-0.06, 0.26, 0.02), (0.08, 0.3, 0.05),
                         (0.2, 0.24, 0.09), (0.3, 0.18, 0.12)):
        blade(d, x, 0.0, h, lean, 0.06, gc)
    for (x, h, lean) in ((-0.22, 0.18, -0.08), (0.0, 0.2, 0.0), (0.16, 0.17, 0.06)):
        blade(d, x, 0.0, h, lean, 0.055, light(gc, 0.8))
    # stems
    for (x0, x1, y1) in ((-0.17, -0.2, 0.32), (0.04, 0.06, 0.38), (0.22, 0.24, 0.27), (-0.05, -0.08, 0.2)):
        d.line(bez((x0, 0.0), (x0, y1 * 0.6), (x1, y1)), w=0.026, c=shade(gc, 0.7), kind="solid")
    flower(d, -0.2, 0.32, 0.11, "petal_pink")
    flower(d, 0.06, 0.38, 0.12, "petal_yellow", centre="#FF9F40")
    flower(d, 0.24, 0.27, 0.1, "petal_white")
    flower(d, -0.08, 0.2, 0.085, "petal_pink", rot=60)
    # base leaves
    for (b, t_, w, bend) in (((-0.02, 0.0), (-0.3, 0.08), 0.09, 0.2), ((0.02, 0.0), (0.32, 0.07), 0.09, -0.2)):
        d.tone(leaf(b, t_, w, bend), gc, sh=0.02, hl=0.0, line=True)


# ------------------------------------------------------------------------------------
# crystals
# ------------------------------------------------------------------------------------
def shard(d, bx, by, h, w, tilt, cl, cm, cr, line=True, lc=INK, tip=0.72, glint=True):
    """Hexagonal crystal shard standing on (bx,by); faces: left=cl, mid=cm, right=cr."""
    with d.at(bx, by, rot=tilt):
        full = roundpoly([(-w, 0.0), (-w, h * tip), (0.0, h), (w, h * tip), (w, 0.0)],
                         [0.0, w * 0.25, w * 0.18, w * 0.25, 0.0])
        d.fill(full, cr, line=line, lc=lc)
        mx0, mx1 = -w * 0.28, w * 0.36
        left = full & poly([(-5, -1), (mx0, -1), (mx0, h * (tip + 0.06)), (0.0, h + 1), (-5, h + 1)])
        mid = full & poly([(mx0, -1), (mx1, -1), (mx1, h * (tip + 0.05)), (0.0, h * 1.02), (mx0, h * (tip + 0.06))])
        d.fill(left, cl)
        d.fill(mid, cm)
        if glint:
            d.line([(-w * 0.62, h * 0.12), (-w * 0.62, h * 0.62)], w=w * 0.22, c="white", kind="solid")
            d.dot(-w * 0.62, h * 0.72, w * 0.12, "white")


def rock_base(d, x0, x1, h, col="rock", top="rock_light", y=0.0):
    w = x1 - x0
    sil = [(x0, y), (x1, y), (x1 + 0.02, y + h * 0.6), (x1 - w * 0.2, y + h), (x0 + w * 0.2, y + h), (x0 - 0.02, y + h * 0.6)]
    ridge = [(x0 - 0.05, y + h * 0.62), (x0 + w * 0.5, y + h * 0.45), (x1 + 0.05, y + h * 0.62)]
    return rock_body(d, sil, ridge, col, top=top, r=h * 0.35)


@sprite("glim_crystal", "nodes")
def glim_crystal(d):
    d.glow(0.0, 0.5, 0.62, "emit_glim", a=0.32, ry=0.62)
    cl, cm, cr = "#FFF7B8", "emit_glim", "gold"
    lc = "#B8741A"
    shard(d, -0.25, 0.12, 0.5, 0.085, 22, cl, cm, cr, lc=INK)
    shard(d, 0.27, 0.12, 0.56, 0.09, -20, cl, cm, cr, lc=INK)
    shard(d, 0.0, 0.14, 0.86, 0.13, 2, cl, cm, cr, lc=INK)
    shard(d, -0.11, 0.08, 0.36, 0.075, 10, cl, cm, cr, lc=INK)
    shard(d, 0.14, 0.07, 0.32, 0.07, -12, cl, cm, cr, lc=INK)
    rock_base(d, -0.38, 0.38, 0.27)
    d.glint(-0.27, 0.86, 0.075, "white")
    d.glint(0.33, 0.95, 0.055, "#FFF7B8")
    d.glint(0.2, 0.34, 0.04, "white")


# ------------------------------------------------------------------------------------
# chest
# ------------------------------------------------------------------------------------
@sprite("chest", "nodes")
def chest(d):
    W, Hb, Hl = 0.4, 0.38, 0.27
    pk, pkd = "plank", "plank_dark"
    body = rrect(-W, 0.0, W, Hb, [0.05, 0.05, 0.0, 0.0])
    d.tone(body, pk, sh=0.05, hl=0.0, ldir=(-0.8, 0.6))
    for x in (-0.13, 0.13):
        d.line([(x, 0.03), (x, Hb - 0.02)], w=d.px(3), c=pkd)
    d.line([(-W + 0.03, 0.19), (W - 0.03, 0.19)], w=d.px(3), c=pkd)
    # lid: half-barrel front with a sliver of top
    lid = rrect(-W - 0.015, Hb - 0.02, W + 0.015, Hb + Hl, [0.0, 0.0, 0.16, 0.16])
    d.tone(lid, pk, sh=0.05, hl=0.03, line=True, ldir=(-0.8, 0.6))
    d.line([(-W + 0.04, Hb + 0.1), (W - 0.04, Hb + 0.1)], w=d.px(3), c=pkd)
    d.line([(-W + 0.1, Hb + 0.19), (W - 0.1, Hb + 0.19)], w=d.px(3), c=pkd)
    # gold trim bands
    g, gd = "gold", "gold_dark"
    for x in (-0.27, 0.27):
        d.tone(rect(x - 0.035, 0.0, x + 0.035, Hb), g, sh=0.015, hl=0.0, shc=gd, line=True)
        d.tone(lid & rect(x - 0.035, Hb - 0.05, x + 0.035, 2), g, sh=0.015, hl=0.0, shc=gd, line=True)
    d.tone(rect(-W - 0.015, Hb - 0.035, W + 0.015, Hb + 0.025), g, sh=0.015, hl=0.008, shc=gd, line=True)
    for x in (-0.27, 0.27):
        d.dot(x, 0.06, 0.012, gd)
        d.dot(x, Hb - 0.08, 0.012, gd)
    # lock
    lock = rrect(-0.075, Hb - 0.13, 0.075, Hb + 0.07, 0.035)
    d.tone(lock, g, sh=0.025, hl=0.012, shc=gd, line=True)
    d.fill(circle(0.0, Hb - 0.02, 0.022), INK)
    d.fill(poly([(-0.012, Hb - 0.03), (0.012, Hb - 0.03), (0.018, Hb - 0.09), (-0.018, Hb - 0.09)]), INK)
    d.dot(-0.045, Hb + 0.04, 0.012, "white")


# ------------------------------------------------------------------------------------
# frost biome
# ------------------------------------------------------------------------------------
def pine_tier(d, cx, y0, w, h, col="pine"):
    """Rounded triangular tier with a scalloped bottom; snow on top."""
    pts = [(cx - w, y0 + 0.04), (cx, y0 + h), (cx + w, y0 + 0.04)]
    tri = roundpoly(pts, [0.05, 0.06, 0.05])
    sc = union(*[circle(cx - w + (2 * w) * (i + 0.5) / 4, y0 + 0.05, w / 4 + 0.01) for i in range(4)])
    S = union(tri, sc & below(y0 + 0.08))
    d.tone(S, col, sh=0.07, hl=0.03, hlc="pine_light", line=True)
    return S


@sprite("pine_frost", "nodes")
def pine_frost(d):
    t = rrect(-0.09, 0.0, 0.09, 0.4, [0.03, 0.03, 0, 0])
    d.tone(t, "bark", sh=0.04, hl=0.0, ldir=(-1, 0.2))
    tiers = [(0.28, 0.6, 0.62), (0.72, 0.5, 0.55), (1.12, 0.4, 0.5), (1.46, 0.28, 0.46)]
    for (y0, w, h) in tiers:
        S = pine_tier(d, 0.0, y0, w, h)
        # snow: the tier shape clipped to a band under its apex, wavy lower edge
        top_y = y0 + h
        snow = S & poly([(-w, top_y - h * 0.62), (-w * 0.5, top_y - h * 0.52), (0.0, top_y - h * 0.6),
                         (w * 0.5, top_y - h * 0.5), (w, top_y - h * 0.6), (w, top_y + 0.1), (-w, top_y + 0.1)])
        d.tone(snow, "snow", sh=0.025, hl=0.0, shc="snow_shade")
        for sx in (-0.5, 0.0, 0.45):
            d.fill(circle(sx * w, top_y - h * 0.56 + (0.02 if sx == 0 else 0.0), 0.04) & S, "snow")
    d.fill(circle(-0.22, 0.95, 0.025), "snow")
    d.fill(circle(0.3, 0.55, 0.03), "snow")
    d.glint(0.0, 1.98, 0.06)


@sprite("rock_ice", "nodes")
def rock_ice(d):
    sil = [(-0.43, 0.02), (0.44, 0.02), (0.47, 0.26), (0.3, 0.6), (0.0, 0.68), (-0.3, 0.62), (-0.46, 0.32)]
    ridge = [(-0.47, 0.36), (-0.2, 0.3), (0.08, 0.27), (0.3, 0.3), (0.5, 0.36)]
    S, T = rock_body(d, sil, ridge, "frost_rock", top="snow", crease=((0.3, 0.3), (0.36, 0.0)))
    d.fill(T & below(0.42) & S, "snow_shade")
    for (x, y, h, w, tlt) in ((-0.2, 0.12, 0.2, 0.05, 15), (0.12, 0.1, 0.24, 0.055, -10), (0.3, 0.12, 0.14, 0.04, -25)):
        shard(d, x, y, h, w, tlt, "#E8FAFF", "ice", "#6FBCE8")
    d.glint(-0.28, 0.6, 0.05)


@sprite("crystal_frost", "nodes")
def crystal_frost(d):
    d.glow(0.0, 0.5, 0.6, "emit_frost", a=0.3)
    cl, cm, cr = "#E8FAFF", "ice", "#6FBCE8"
    shard(d, -0.24, 0.12, 0.52, 0.09, 24, cl, cm, cr)
    shard(d, 0.27, 0.12, 0.6, 0.095, -20, cl, cm, cr)
    shard(d, 0.0, 0.14, 0.88, 0.135, 0, cl, cm, cr)
    shard(d, -0.1, 0.08, 0.34, 0.07, 10, cl, cm, cr)
    shard(d, 0.14, 0.07, 0.3, 0.068, -12, cl, cm, cr)
    S = union(egg(0.0, 0.0, 0.42, 0.2, 0.02) & above(0.0))
    d.tone(S, "snow", sh=0.04, hl=0.0, shc="snow_shade")
    d.glint(-0.3, 0.86, 0.07)
    d.glint(0.34, 0.96, 0.05, "#E8FAFF")


# ------------------------------------------------------------------------------------
# dunes biome
# ------------------------------------------------------------------------------------
def cactus_limb(d, pts, w):
    S = stroke(pts, w)
    d.tone(S, "cactus", sh=w * 0.25, hl=w * 0.12, hlc="cactus_light", line=True)
    return S


@sprite("cactus", "nodes")
def cactus(d):
    cactus_limb(d, smooth([(-0.12, 0.42), (-0.27, 0.44), (-0.28, 0.6), (-0.27, 0.72)]), 0.14)
    cactus_limb(d, smooth([(0.12, 0.52), (0.27, 0.52), (0.28, 0.66), (0.27, 0.8)]), 0.13)
    body = rrect(-0.15, 0.04, 0.15, 1.0, [0.06, 0.06, 0.15, 0.15])
    d.tone(body, "cactus", sh=0.045, hl=0.022, hlc="cactus_light", line=True)
    dk = shade("cactus", 1.1)
    for x in (-0.06, 0.06):
        d.line([(x, 0.1), (x, 0.9)], w=d.px(3), c=dk)
    for (x, y) in ((-0.1, 0.3), (0.1, 0.55), (-0.1, 0.75), (0.0, 0.42), (0.1, 0.2), (-0.27, 0.62), (0.28, 0.7)):
        d.line([(x, y), (x + 0.025, y + 0.02)], w=d.px(2.5), c="#FFF6D8", kind="solid")
    # sunfruit on top
    d.tone(circle(0.02, 1.04, 0.09), "sunfruit", sh=0.025, hl=0.01, line=True)
    d.fill(star(0.02, 1.12, 0.05, 0.022, 5, r=0.006), "cactus_light", line=0.8)
    d.dot(-0.01, 1.07, 0.016, "white")
    # sand base
    sb = egg(0.0, 0.0, 0.36, 0.1, 0.02) & above(-0.005)
    d.tone(sb, "sand", sh=0.025, hl=0.0, shc="sand_dark", line=True)


@sprite("rock_sandstone", "nodes")
def rock_sandstone(d):
    sil = [(-0.48, 0.02), (0.47, 0.02), (0.49, 0.3), (0.34, 0.6), (0.04, 0.68), (-0.3, 0.63), (-0.47, 0.36)]
    ridge = [(-0.5, 0.42), (-0.2, 0.36), (0.1, 0.34), (0.32, 0.37), (0.52, 0.43)]
    S, T = rock_body(d, sil, ridge, "sandstone", top="#F2C58A", crease=((0.32, 0.37), (0.38, 0.0)))
    # strata bands across the front face
    for (y0, y1) in ((0.06, 0.12), (0.2, 0.25)):
        band_ = S & poly([(-1, y0), (1, y0 + 0.03), (1, y1 + 0.03), (-1, y1)]) & below(0.34)
        d.fill(band_, "sandstone_dark")
    for (y, x0, x1) in ((0.29, -0.4, -0.05), (0.16, 0.0, 0.3)):
        d.line([(x0, y), (x1, y + 0.01)], w=d.px(3), c=shade("sandstone", 1.6))
    d.fill(T & poly([(-1, 0.5), (1, 0.53), (1, 0.56), (-1, 0.53)]), light("sandstone", 0.6))
    d.tone(egg(0.44, 0.0, 0.13, 0.08, 0.0) & above(0.0), "sand", sh=0.02, hl=0.0, shc="sand_dark", line=True)


@sprite("sunbloom", "nodes")
def sunbloom(d):
    d.fill(stroke(bez((0.0, 0.0), (0.02, 0.25), (-0.02, 0.45), (0.0, 0.55)), 0.06), "cactus", line=True)
    for (b, t_, w, bend) in (((0.0, 0.18), (-0.26, 0.3), 0.12, 0.2), ((0.0, 0.28), (0.25, 0.42), 0.11, -0.2)):
        d.tone(leaf(b, t_, w, bend), "cactus", sh=0.02, hl=0.0, hlc="cactus_light", line=True)
    cx, cy = 0.0, 0.56
    n = 12
    back = union(*[leaf((cx, cy), (cx + 0.37 * math.cos(math.radians(15 + 30 * i)),
                                      cy + 0.37 * math.sin(math.radians(15 + 30 * i))), 0.17, fat=0.6, tip_round=0.3)
                   for i in range(n)])
    d.tone(back, "petal_yellow", sh=0.03, hl=0.0, shc="#FFB52E", line=True)
    front = union(*[leaf((cx, cy), (cx + 0.32 * math.cos(math.radians(30 * i)), cy + 0.32 * math.sin(math.radians(30 * i))),
                         0.16, fat=0.6, tip_round=0.3) for i in range(n)])
    d.tone(front, "sunfruit", sh=0.035, hl=0.014, hlc="#FFC260", line=True)
    disk = circle(cx, cy, 0.15)
    d.tone(disk, "#9A5A2E", sh=0.03, hl=0.0, line=True)
    for k in range(10):
        a = math.radians(36 * k + 10)
        d.dot(cx + 0.088 * math.cos(a), cy + 0.088 * math.sin(a), 0.014, "#6E3B1E")
    d.dot(cx, cy, 0.014, "#6E3B1E")
    d.fill(ellipse(cx - 0.05, cy + 0.06, 0.035, 0.02, rot=35), "#C98250")


# ------------------------------------------------------------------------------------
# mire biome
# ------------------------------------------------------------------------------------
@sprite("mushroom_giant", "nodes")
def mushroom_giant(d):
    from s_items import mushroom
    mushroom(d, 0.0, 0.0, 0.62, 0.48, 0.6, "mushroom_cap")
    mushroom(d, 0.36, 0.0, 0.16, 0.13, 0.15, "mushroom_cap", tilt=-10)
    mushroom(d, -0.33, 0.0, 0.1, 0.1, 0.11, "mushroom_cap", tilt=12)
    for (x, h, lean) in ((-0.2, 0.12, -0.05), (0.2, 0.1, 0.04), (-0.08, 0.08, -0.02)):
        d.fill(stroke(bez((x, 0.0), (x, h * 0.6), (x + lean, h)), 0.035, 0.0), "moss", line=0.8)


@sprite("clay_mound", "nodes")
def clay_mound(d):
    S = blob([(-0.46, 0.02), (-0.4, 0.22), (-0.2, 0.42), (0.05, 0.5), (0.3, 0.4), (0.46, 0.18), (0.44, 0.02)])
    S = S & above(0.0)
    d.tone(S, "clay", sh=0.1, hl=0.04, shc="clay_dark", line=True)
    for (pts) in ([(-0.38, 0.14), (-0.1, 0.1), (0.2, 0.13), (0.4, 0.1)], [(-0.26, 0.3), (0.0, 0.27), (0.26, 0.3)]):
        d.line(smooth(pts), w=d.px(3), c="clay_dark")
    for (x, y, r) in ((-0.38, 0.0, 0.08), (0.36, 0.0, 0.07)):
        d.tone(egg(x, y, r * 1.3, r, 0.0) & above(0.0), "clay", sh=0.02, hl=0.0, shc="clay_dark", line=True)
    d.fill(ellipse(-0.15, 0.37, 0.07, 0.03, rot=20), light("clay", 1.6))
    d.fill(ellipse(0.12, 0.22, 0.05, 0.025), "#9BC7D8")


@sprite("glowshroom", "nodes")
def glowshroom(d):
    from s_items import mushroom
    d.glow(0.0, 0.32, 0.5, "emit_glowcap", a=0.4)
    mushroom(d, -0.2, 0.0, 0.26, 0.16, 0.16, "emit_glowcap", spot_col="#DFFFF8", tilt=12)
    mushroom(d, 0.06, 0.0, 0.42, 0.2, 0.2, "emit_glowcap", spot_col="#DFFFF8", tilt=-4)
    mushroom(d, 0.27, 0.0, 0.18, 0.12, 0.12, "emit_glowcap", spot_col="#DFFFF8", tilt=-15)
    mushroom(d, -0.04, 0.0, 0.1, 0.09, 0.09, "emit_glowcap", spot_col="#DFFFF8", tilt=8)
    for (x, y, r) in ((-0.3, 0.55, 0.018), (0.32, 0.5, 0.022), (0.0, 0.75, 0.015), (0.18, 0.66, 0.012)):
        d.dot(x, y, r, "#DFFFF8", kind="over")


@sprite("reeds", "nodes")
def reeds(d):
    for (x, h, lean, c) in ((-0.3, 0.5, -0.12, "reed"), (-0.18, 0.66, -0.06, shade("reed", 0.5)), (0.2, 0.62, 0.08, "reed"),
                            (0.32, 0.44, 0.14, shade("reed", 0.5)), (0.04, 0.5, 0.02, light("reed", 0.6))):
        d.fill(stroke(bez((x, 0.0), (x + lean * 0.2, h * 0.5), (x + lean, h)), 0.07, 0.0), c, line=0.9)
    for (x, h, lean) in ((-0.1, 0.84, -0.04), (0.1, 0.9, 0.04), (-0.24, 0.7, -0.1)):
        top = (x + lean, h)
        d.fill(stroke([(x, 0.0), top], 0.026), shade("reed", 0.9), line=0.8)
        tail = rrect(top[0] - 0.042, h - 0.26, top[0] + 0.042, h - 0.04, 0.042)
        d.tone(tail, "cattail", sh=0.018, hl=0.008, line=True, ldir=(-1, 0.2))
        d.fill(stroke([(top[0], h - 0.05), (top[0], h + 0.04)], 0.016), "cattail", line=0.6)
    d.tone(egg(0.0, 0.0, 0.36, 0.06, 0.0) & above(0.0), "mire_grass", sh=0.015, hl=0.0, line=True)


# ------------------------------------------------------------------------------------
# ember biome
# ------------------------------------------------------------------------------------
@sprite("tree_charred", "nodes")
def tree_charred(d):
    c = "charcoal"
    hl = "#4A4450"
    branches = [smooth([(0.0, 0.8), (-0.18, 1.08), (-0.42, 1.24), (-0.52, 1.44)]),
                smooth([(0.02, 0.95), (0.22, 1.18), (0.44, 1.32), (0.5, 1.58)]),
                smooth([(0.0, 1.0), (0.02, 1.35), (-0.06, 1.62), (-0.02, 1.76)]),
                smooth([(-0.3, 1.17), (-0.2, 1.4)]), smooth([(0.3, 1.25), (0.22, 1.46)])]
    ws = [(0.12, 0.04), (0.12, 0.04), (0.13, 0.04), (0.05, 0.02), (0.05, 0.02)]
    for pts, (w0, w1) in zip(branches, ws):
        d.fill(stroke(pts, w0, w1), c, line=True)
    trunk_s = roundpoly([(-0.24, 0.0), (-0.13, 0.08), (-0.1, 1.02), (0.1, 1.02), (0.13, 0.08), (0.25, 0.0)],
                        [0.03, 0.08, 0.0, 0.0, 0.08, 0.03])
    d.tone(trunk_s, c, sh=0.05, hl=0.025, hlc=hl, ldir=(-1, 0.25))
    for pts, (w0, w1) in zip(branches, ws):
        d.fill(stroke(pts, w0, w1) & trunk_s.moved(0, 0), c)
        d.line([(x - w0 * 0.2, y + 0.01) for x, y in pts[:len(pts) * 2 // 3]], w=d.px(2.5), c=hl)
    # glowing ember cracks
    for path in ([(-0.04, 0.2), (0.0, 0.32), (-0.03, 0.44)], [(0.05, 0.6), (0.07, 0.72)], [(-0.06, 0.82), (-0.03, 0.9)]):
        d.line(path, w=d.px(5), c="emit_lava")
        d.line(path, w=d.px(2), c="emit_ember")
    for (x, y, r) in ((-0.38, 1.5, 0.022), (0.36, 1.62, 0.018), (0.15, 1.75, 0.015)):
        d.dot(x, y, r, "emit_ember", kind="over")
    d.tone(egg(0.0, 0.0, 0.34, 0.07, 0.0) & above(0.0), "ash", sh=0.015, hl=0.0, line=True)


@sprite("rock_obsidian", "nodes")
def rock_obsidian(d):
    base = roundpoly([(-0.46, 0.0), (0.46, 0.0), (0.42, 0.2), (-0.42, 0.22)], 0.06)
    cols = ("#8C7AB8", "obsidian_sheen", "obsidian", "#1C1626")
    for (x, h, w, t) in ((-0.24, 0.5, 0.12, 18), (0.26, 0.58, 0.13, -16), (0.0, 0.84, 0.16, 2), (-0.36, 0.28, 0.08, 30),
                         (0.38, 0.3, 0.08, -28)):
        shard(d, x, 0.1, h, w, t, cols[0], cols[1], cols[2], glint=False)
        with d.at(x, 0.1, rot=t):
            d.line([(-w * 0.6, h * 0.15), (-w * 0.6, h * 0.6)], w=w * 0.18, c="#D9CCFF", kind="solid")
    d.tone(base, "basalt", sh=0.04, hl=0.02, hlc="ash", line=True)
    d.glint(-0.28, 0.72, 0.05, "#E7DEFF")
    d.glint(0.12, 0.95, 0.04, "#E7DEFF")


@sprite("ember_vent", "nodes")
def ember_vent(d):
    d.glow(0.0, 0.5, 0.55, "emit_lava", a=0.4)
    sil = [(-0.47, 0.0), (0.47, 0.0), (0.4, 0.3), (0.2, 0.5), (-0.2, 0.5), (-0.4, 0.3)]
    S = roundpoly(sil, 0.1)
    d.tone(S, "basalt", sh=0.07, hl=0.03, hlc="ash", line=True)
    mouth = ellipse(0.0, 0.48, 0.2, 0.07)
    d.fill(mouth, "#1C1626", line=True)
    d.fill(ellipse(0.0, 0.47, 0.15, 0.045), "emit_lava")
    d.fill(ellipse(0.0, 0.465, 0.08, 0.025), "#FFF1B0")
    for path in ([(-0.06, 0.42), (-0.1, 0.3), (-0.06, 0.2), (-0.14, 0.06)], [(0.08, 0.42), (0.14, 0.28), (0.24, 0.16)]):
        d.line(path, w=d.px(7), c="emit_lava")
        d.line(path, w=d.px(3), c="emit_ember")
    # rising embers + heat puff
    for (x, y, r) in ((-0.05, 0.66, 0.028), (0.1, 0.78, 0.022), (-0.12, 0.88, 0.018), (0.04, 0.98, 0.014)):
        d.dot(x, y, r, "emit_ember", kind="over")
        d.dot(x, y, r * 0.5, "#FFF1B0", kind="over")
