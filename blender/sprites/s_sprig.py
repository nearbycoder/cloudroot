"""Sprig, the player: chibi mochi body (+ expression frames), sprout, foot, portrait.

All body frames share one canvas / pivot (trim group "sprig_body").
"""
import math
from lib2d import (sprite, egg, ellipse, circle, leaf, leaf_mid, stroke, bez, above, below,
                   shade, light, rect, rrect, poly, union, Shape, halfplane, arc_pts, nseg)

BODY = "sprig_body"
BODY_SH = "#EBCDC3"      # cream shadow, nudged toward lavender-rose
BODY_HL = "#FFFDF6"
FOOT = "sprig_foot"
LEAF = "sprig_leaf"
EYE = "eye"
IRIS = "#3F8F66"         # leafy iris ring
IRIS_LO = "#7FD39A"
INK = "outline"
FACE_X = 0.045           # face turned slightly right


def mochi(cx=0.0, cy=0.335, rx=0.355, ry_top=0.35, ry_bot=0.315):
    """Round top, softly flattened bottom (mochi/bean)."""
    n = nseg(max(rx, ry_top))
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        ca, sa = math.cos(a), math.sin(a)
        if sa >= 0:
            x, y = rx * ca, ry_top * sa
        else:
            e = 2.0 / 3.0
            x = rx * math.copysign(abs(ca) ** e, ca)
            y = ry_bot * math.copysign(abs(sa) ** e, sa)
        pts.append((cx + x, cy + y))
    return Shape([pts])


EYES = [(-0.09 + FACE_X, 0.335, 0.074, 0.094), (0.17 + FACE_X, 0.335, 0.067, 0.09)]


def eye_open(d, ex, ey, rx, ry):
    e = ellipse(ex, ey, rx, ry)
    d.fill(e, EYE)
    d.fill(e & ellipse(ex + rx * 0.05, ey - ry * 0.32, rx * 0.86, ry * 0.62), IRIS)
    d.fill(e & ellipse(ex + rx * 0.08, ey - ry * 0.62, rx * 0.55, ry * 0.3), IRIS_LO)
    d.fill(ellipse(ex + rx * 0.05, ey + ry * 0.02, rx * 0.5, ry * 0.52), EYE)
    d.dot(ex - rx * 0.3, ey + ry * 0.36, rx * 0.42, "white")
    d.dot(ex + rx * 0.38, ey - ry * 0.3, rx * 0.19, "white")


def arm(d, side):
    """Stubby arm with a mitten hand. side=-1 left (behind), +1 right (front)."""
    sx = side
    x0, y0 = sx * 0.3, 0.19
    hx, hy = sx * 0.41, 0.125
    a = stroke([(x0, y0), (hx, hy)], 0.1, 0.11)
    mit = ellipse(hx, hy, 0.072, 0.064, rot=-25 * sx) | circle(hx + sx * 0.012, hy + 0.055, 0.03)
    d.band(a | mit)
    d.tone(a | mit, BODY, sh=0.028, hl=0.012, shc=BODY_SH, hlc=BODY_HL)
    d.line(bez((hx - sx * 0.045, hy + 0.035), (hx - sx * 0.02, hy + 0.02), (hx - sx * 0.035, hy - 0.0)),
           w=d.px(2.5), c=shade(BODY, 1.6))


def draw_body(d, expr="neutral"):
    arm(d, -1)
    b = mochi()
    d.tone(b, BODY, sh=0.095, hl=0.04, shc=BODY_SH, hlc=BODY_HL)
    # soft belly highlight + top shine
    d.fill(b & ellipse(-0.01 + FACE_X, 0.14, 0.16, 0.06), BODY_HL)
    d.fill(ellipse(-0.19, 0.57, 0.085, 0.045, rot=35), "white")
    d.dot(-0.095, 0.625, 0.018, "white")
    arm(d, 1)

    # cheeks
    cheek = "sprig_cheek"
    big = 1.15 if expr in ("happy",) else 1.0
    d.fill(ellipse(-0.215 + FACE_X, 0.232, 0.07 * big, 0.04 * big), cheek)
    d.fill(ellipse(0.238 + FACE_X, 0.235, 0.054 * big, 0.036 * big), cheek)
    d.dot(-0.24 + FACE_X, 0.245, 0.013, "#FFD3D6")
    d.dot(0.222 + FACE_X, 0.247, 0.011, "#FFD3D6")

    mx, my = 0.04 + FACE_X, 0.245
    lw_eye = 0.032
    if expr == "neutral":
        for e in EYES:
            eye_open(d, *e)
        m = poly(bez((mx - 0.042, my), (mx, my - 0.085), (mx + 0.042, my)))
        d.fill(m, "mouth")
        d.fill(m & ellipse(mx + 0.006, my - 0.062, 0.03, 0.024), "tongue")
    elif expr == "blink":
        for (ex, ey, rx, ry) in EYES:
            d.line(bez((ex - rx * 1.0, ey + 0.0), (ex, ey - 0.062), (ex + rx * 1.0, ey + 0.0)), w=lw_eye, c=EYE,
                   kind="solid")
        m = poly(bez((mx - 0.036, my), (mx, my - 0.07), (mx + 0.036, my)))
        d.fill(m, "mouth")
    elif expr == "happy":
        for (ex, ey, rx, ry) in EYES:
            d.line(bez((ex - rx * 1.0, ey - 0.03), (ex, ey + 0.07), (ex + rx * 1.0, ey - 0.03)), w=lw_eye, c=EYE,
                   kind="solid")
        m = poly(bez((mx - 0.075, my + 0.01), (mx - 0.06, my - 0.13), (mx + 0.06, my - 0.13), (mx + 0.075, my + 0.01)))
        d.fill(m, "mouth")
        d.fill(m & ellipse(mx + 0.01, my - 0.1, 0.05, 0.04), "tongue")
        d.fill(m & rect(mx - 0.06, my - 0.015, mx + 0.06, my + 0.02), "white")
    elif expr == "effort":
        for i, (ex, ey, rx, ry) in enumerate(EYES):
            inward = 1 if i == 0 else -1        # brow slants down toward the nose
            lid = halfplane(ex, ey + ry * 0.05, -inward * 0.35, -1.0)
            e = ellipse(ex, ey - 0.01, rx, ry * 0.88) & lid
            d.fill(e, EYE)
            d.fill(e & ellipse(ex + rx * 0.05, ey - ry * 0.6, rx * 0.8, ry * 0.42), IRIS)
            d.dot(ex - rx * 0.32, ey - ry * 0.28, rx * 0.28, "white")
            p0 = (ex - rx * 1.15, ey + ry * 0.05 + inward * rx * 0.4 + 0.02)
            p1 = (ex + rx * 1.15, ey + ry * 0.05 - inward * rx * 0.4 + 0.02)
            d.line([p0, p1], w=0.03, c=EYE, kind="solid")
        teeth = rrect(mx - 0.048, my - 0.05, mx + 0.048, my + 0.002, 0.018)
        d.fill(teeth, "white", line=0.8, lc="mouth")
        d.line([(mx - 0.044, my - 0.024), (mx + 0.044, my - 0.024)], w=d.px(2), c="mouth")
        # sweat drop
        sd = Shape([arc_pts(0.27, 0.6, 0.032, 180, 360) +
                    bez((0.302, 0.6), (0.3, 0.63), (0.27, 0.68))[1:] +
                    bez((0.27, 0.68), (0.24, 0.63), (0.238, 0.6))[1:-1]])
        d.fill(sd, "#8FD8FF", line=0.9)
        d.dot(0.26, 0.6, 0.009, "white")
    elif expr == "hurt":
        for i, (ex, ey, rx, ry) in enumerate(EYES):
            s = 1 if i == 0 else -1            # '>' on the left eye, '<' on the right
            pts = [(ex - s * rx * 0.85, ey + ry * 0.62), (ex + s * rx * 0.85, ey), (ex - s * rx * 0.85, ey - ry * 0.62)]
            d.line(pts, w=lw_eye, c=EYE, kind="solid")
        wav = [(mx - 0.06 + 0.12 * t, my - 0.03 + 0.016 * math.sin(t * math.pi * 3)) for t in
               [k / 24 for k in range(25)]]
        d.line(wav, w=0.022, c="mouth", kind="solid")
        # tear
        d.fill(ellipse(EYES[0][0] - 0.07, EYES[0][1] - 0.1, 0.018, 0.026), "#8FD8FF", line=0.8)


def draw_leaf(d):
    stem_c = shade(LEAF, 0.9)
    path = bez((0.0, -0.01), (-0.012, 0.05), (0.016, 0.08), (0.006, 0.12))
    d.line(path, w=0.056, w1=0.046, c=stem_c, kind="solid")
    for base, tip, w, bend in (((0.0, 0.105), (-0.19, 0.25), 0.16, 0.2),
                               ((0.012, 0.11), (0.19, 0.345), 0.195, -0.18)):
        lf = leaf(base, tip, w, bend=bend, fat=0.58)
        d.tone(lf, LEAF, sh=0.026, hl=0.014, line=True)
        d.line(leaf_mid(base, tip, w, bend, t0=0.12, t1=0.74), w=0.015, w1=0.006,
               c=light(LEAF, 1.0), kind="solid")


for _expr in ("neutral", "blink", "happy", "effort", "hurt"):
    _name = "sprig_body" if _expr == "neutral" else "sprig_body_" + _expr

    def _mk(expr):
        def fn(d):
            draw_body(d, expr)
        return fn
    sprite(_name, "sprig", group="sprig_body")(_mk(_expr))


@sprite("sprig_leaf", "sprig")
def sprig_leaf(d):
    draw_leaf(d)


@sprite("sprig_foot", "sprig", pivot="center")
def sprig_foot(d):
    f = egg(0.0, 0.0, 0.1, 0.055, 0.045)
    d.tone(f, FOOT, sh=0.022, hl=0.012, shc=shade(FOOT, 0.8))
    d.dot(-0.045, 0.024, 0.013, "#FFF8EA")


def draw_leaf_on_head(d):
    with d.at(-0.02, 0.645):
        draw_leaf(d)


def draw_sprig(d, expr="neutral"):
    draw_leaf_on_head(d)
    draw_body(d, expr)


@sprite("portrait_sprig", "sprig", kind="icon")
def portrait_sprig(d):
    with d.at(0.0, -0.44, 0.88):
        draw_sprig(d)
