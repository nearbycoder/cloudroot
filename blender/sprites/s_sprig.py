"""Sprig, the player, in cut paper: a cream seed body (+ expression frames), sprout leaf, foot, portrait.

Characters stay rounder and friendlier than the angular world, but are still stacks of snipped
paper pieces. All five body frames share ONE explicit canvas / pivot (group "sprig_body").

Engine rig (Player.cs): body at y 0.05, leaf child of body at 0.9 * body sprite height, feet at
(+-0.13, 0.03). The body canvas is fixed so the leaf lands just inside the top of the head.
"""
import math
import random
from lib2d import (sprite, poly, Shape, halfplane, intersect, ribbon_pts, leaf_pts, facet_pts,
                   FLAT, TINY, DET, MID, OBJ)

FX = 0.04                       # face turned slightly right
BODY_CANVAS = (-0.52, -0.10, 0.62, 0.74)   # leaf at 0.9 * 0.84 = 0.756 (head top ~0.695)


def body_pts(seed=11):
    """Round-topped seed / mochi with a softly flattened base, ~24 snipped facets."""
    R = random.Random(seed)
    n = 24
    pts = []
    for i in range(n):
        a = 2 * math.pi * (i + R.uniform(-0.12, 0.12)) / n
        ca, sa = math.cos(a), math.sin(a)
        if sa >= 0:
            x, y = 0.365 * ca * (1 - 0.06 * sa), 0.36 * sa
        else:
            e = 2.0 / 3.0
            x = 0.372 * math.copysign(abs(ca) ** e, ca)
            y = 0.31 * math.copysign(abs(sa) ** e, sa)
        k = 1 + R.uniform(-0.01, 0.01)
        pts.append((x * k, 0.335 + y * k))
    return pts


def mitten(d, side):
    cx, cy = side * 0.395, 0.15
    S = d.fac(cx, cy, 0.085, 0.068, n=9, rot=-28 * side, amp=0.04)
    d.add(S, "sprig" if side > 0 else "sprig2", lift=DET)


EYES = [(-0.085 + FX, 0.37, 0.054, 0.074), (0.165 + FX, 0.37, 0.05, 0.07)]


def eye_open(d, ex, ey, rx, ry, glint=True):
    d.add(d.fac(ex, ey, rx, ry, n=10, amp=0.03), "eye", lift=TINY)
    if glint:
        d.add(d.fac(ex - rx * 0.3, ey + ry * 0.34, rx * 0.42, rx * 0.42, n=7), "white", lift=FLAT, edge=0)
        d.add(d.fac(ex + rx * 0.35, ey - ry * 0.35, rx * 0.2, rx * 0.2, n=6), "white", lift=FLAT, edge=0)


def stroke_eye(d, path, w=0.036):
    d.add(d.cut(ribbon_pts(path, w), amp=0.4, seg=40), "eye", lift=TINY)


def draw_body(d, expr="neutral"):
    mitten(d, -1)                                           # back arm (behind the body)
    B = d.cut(body_pts(), amp=0.6, seg=60)
    d.add(B, "sprig", lift=OBJ)
    # paper fold: a straight-cut darker sheet on the lower right, a pale sheet on the upper left
    d.add(intersect(B, halfplane(0.1, 0.17, 0.52, -0.85)), "sprig2", lift=FLAT, edge=0.0)
    d.add(intersect(B, halfplane(-0.13, 0.56, -0.62, 0.79)), "sprig3", lift=FLAT, edge=0.0)
    mitten(d, 1)                                            # front arm

    big = 1.18 if expr == "happy" else 1.0
    d.add(d.fac(-0.205 + FX, 0.265, 0.062 * big, 0.036 * big, n=8), "blush", lift=TINY, edge=0.5)
    d.add(d.fac(0.265 + FX, 0.268, 0.052 * big, 0.033 * big, n=8), "blush", lift=TINY, edge=0.5)

    mx, my = 0.045 + FX, 0.255
    if expr == "neutral":
        for e in EYES:
            eye_open(d, *e)
        m = [(mx - 0.054, my + 0.004), (mx + 0.054, my + 0.004), (mx + 0.04, my - 0.038), (mx, my - 0.058),
             (mx - 0.04, my - 0.038)]
        d.add(d.cut(m, amp=0.3, seg=60), "mouth", lift=TINY)
        d.add(d.fac(mx + 0.004, my - 0.036, 0.027, 0.017, n=7), "tongue", lift=FLAT, edge=0)
    elif expr == "blink":
        for (ex, ey, rx, ry) in EYES:
            stroke_eye(d, [(ex - rx * 1.05, ey - 0.004), (ex - rx * 0.4, ey - 0.022), (ex + rx * 0.4, ey - 0.022),
                           (ex + rx * 1.05, ey - 0.004)], 0.03)
        m = [(mx - 0.038, my), (mx + 0.038, my), (mx + 0.026, my - 0.026), (mx, my - 0.038), (mx - 0.026, my - 0.026)]
        d.add(d.cut(m, amp=0.3, seg=60), "mouth", lift=TINY)
    elif expr == "happy":
        for (ex, ey, rx, ry) in EYES:
            stroke_eye(d, [(ex - rx * 1.1, ey - 0.03), (ex, ey + 0.035), (ex + rx * 1.1, ey - 0.03)], 0.038)
        m = [(mx - 0.078, my + 0.012), (mx + 0.078, my + 0.012), (mx + 0.062, my - 0.045), (mx + 0.025, my - 0.08),
             (mx - 0.025, my - 0.08), (mx - 0.062, my - 0.045)]
        d.add(d.cut(m, amp=0.4, seg=60), "mouth", lift=TINY)
        d.add(d.fac(mx + 0.008, my - 0.055, 0.042, 0.024, n=8), "tongue", lift=FLAT, edge=0)
    elif expr == "effort":
        for i, (ex, ey, rx, ry) in enumerate(EYES):
            inward = 1 if i == 0 else -1          # brows slant down toward the nose
            E = intersect(d.fac(ex, ey - 0.012, rx, ry * 0.9, n=10), halfplane(ex, ey + ry * 0.08, -inward * 0.32, -1.0))
            d.add(E, "eye", lift=TINY)
            d.add(d.fac(ex - rx * 0.3, ey - ry * 0.22, rx * 0.3, rx * 0.3, n=6), "white", lift=FLAT, edge=0)
            p0 = (ex - rx * 1.25, ey + ry * 0.2 + inward * rx * 0.45 + 0.025)
            p1 = (ex + rx * 1.25, ey + ry * 0.2 - inward * rx * 0.45 + 0.025)
            stroke_eye(d, [p0, p1], 0.032)
        d.add(d.cut([(mx - 0.058, my - 0.058), (mx + 0.058, my - 0.058), (mx + 0.058, my + 0.008),
                     (mx - 0.058, my + 0.008)], amp=0.3, seg=60), "mouth", lift=TINY)
        d.add(d.cut([(mx - 0.044, my - 0.046), (mx + 0.044, my - 0.046), (mx + 0.044, my - 0.004),
                     (mx - 0.044, my - 0.004)], amp=0.2, seg=60), "white", lift=FLAT, edge=0)
        d.add(poly([(mx - 0.044, my - 0.029), (mx + 0.044, my - 0.029), (mx + 0.044, my - 0.021),
                    (mx - 0.044, my - 0.021)]), "mouth", lift=FLAT, edge=0)
        drop = [(0.305, 0.69), (0.335, 0.615), (0.33, 0.585), (0.305, 0.57), (0.28, 0.585), (0.275, 0.615)]
        d.add(d.cut(drop, amp=0.3, seg=60), "ice1", lift=DET)
        d.add(d.fac(0.296, 0.604, 0.009, 0.012, n=6), "white", lift=FLAT, edge=0)
    elif expr == "hurt":
        for i, (ex, ey, rx, ry) in enumerate(EYES):
            s = 1 if i == 0 else -1            # '>' on the left eye, '<' on the right
            stroke_eye(d, [(ex - s * rx * 0.95, ey + ry * 0.62), (ex + s * rx * 0.85, ey),
                           (ex - s * rx * 0.95, ey - ry * 0.62)], 0.036)
        wav = [(mx - 0.065 + 0.13 * t, my - 0.03 + 0.017 * (1 if k % 2 else -1)) for k, t in
               enumerate([j / 6 for j in range(7)])]
        d.add(d.cut(ribbon_pts(wav, 0.026), amp=0.2, seg=60), "mouth", lift=TINY)
        tx, ty = EYES[0][0] - 0.075, EYES[0][1] - 0.1
        tear = [(tx, ty + 0.05), (tx + 0.02, ty + 0.008), (tx + 0.012, ty - 0.012), (tx - 0.012, ty - 0.012),
                (tx - 0.02, ty + 0.008)]
        d.add(d.cut(tear, amp=0.2, seg=60), "ice1", lift=DET)


for _expr in ("neutral", "blink", "happy", "effort", "hurt"):
    _name = "sprig_body" if _expr == "neutral" else "sprig_body_" + _expr

    def _mk(expr):
        def fn(d):
            draw_body(d, expr)
        return fn
    sprite(_name, "sprig", group="sprig_body", canvas=BODY_CANVAS)(_mk(_expr))


def draw_leaf(d):
    """Sprout: a short stem tucked into the head and two big pointed leaves. Origin = rig pivot."""
    stem = ribbon_pts([(0.0, -0.085), (-0.008, 0.0), (0.004, 0.07), (0.012, 0.115)], 0.052, 0.04)
    d.add(d.cut(stem, amp=0.4, seg=40), "sprout2", lift=MID)
    L = d.leaf((0.0, 0.1), (-0.21, 0.245), 0.15, bend=0.1, amp=0.5)
    d.add(L, "sprout2", lift=MID)
    d.add(d.leaf((-0.02, 0.112), (-0.16, 0.21), 0.022, amp=0.2), "sprout", lift=FLAT, edge=0)
    R_ = d.leaf((0.012, 0.105), (0.37, 0.33), 0.2, bend=-0.1, amp=0.5)
    d.add(R_, "sprout", lift=MID)
    # midrib: a thin slit of lighter paper
    d.add(d.leaf((0.04, 0.125), (0.3, 0.29), 0.026, amp=0.2), "sprout3", lift=FLAT, edge=0)


@sprite("sprig_leaf", "sprig")
def sprig_leaf(d):
    draw_leaf(d)


@sprite("sprig_foot", "sprig", pivot="center")
def sprig_foot(d):
    d.add(d.fac(0.0, 0.0, 0.1, 0.056, n=10, amp=0.04), "sprig2", lift=MID)
    d.add(d.fac(-0.02, 0.014, 0.06, 0.03, n=8), "sprig", lift=FLAT, edge=0.6)


def draw_sprig(d, expr="neutral"):
    """Assembled Sprig (portrait / app icon), standing on (0, 0), rig scale 1."""
    with d.at(0.0, 0.05):
        draw_body(d, expr)
    for x in (-0.13, 0.13):
        with d.at(x, 0.03):
            sprig_foot(d)
    with d.at(0.0, 0.05 + 0.9 * (BODY_CANVAS[3] - BODY_CANVAS[1])):
        draw_leaf(d)


@sprite("portrait_sprig", "sprig", kind="icon")
def portrait_sprig(d):
    with d.at(-0.03, -0.42, 0.84):
        draw_sprig(d)
