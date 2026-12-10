"""Creatures: wisp, gloomling, drone, birds. Chibi proportions, big glossy eyes."""
import math
from lib2d import (sprite, circle, ellipse, egg, roundpoly, rrect, rect, poly, union, leaf, leaf_mid, blob,
                   stroke, bez, smooth, arc_pts, above, below, star, shade, light, Shape, halfplane)

INK = "outline"


def eyes(d, pts, col="eye", hl=True, iris=None):
    for (ex, ey, rx, ry) in pts:
        e = ellipse(ex, ey, rx, ry)
        d.fill(e, col)
        if iris:
            d.fill(e & ellipse(ex + rx * 0.05, ey - ry * 0.4, rx * 0.85, ry * 0.55), iris)
        if hl:
            d.dot(ex - rx * 0.3, ey + ry * 0.34, rx * 0.42, "white")
            d.dot(ex + rx * 0.36, ey - ry * 0.3, rx * 0.19, "white")


# ------------------------------------------------------------------------------------
# wisp: smiling flame/teardrop spirit with a curly tip
# ------------------------------------------------------------------------------------
W_BASE, W_SH, W_HL, W_CORE = "emit_wisp", "#5CC8E6", "#E6FCFF", "#D2FAFF"


@sprite("wisp", "creatures")
def wisp(d):
    d.glow(0.0, 0.32, 0.46, "emit_wisp", a=0.45)
    # little waving arms (behind)
    for sgn, rot in ((-1, 35), (1, -30)):
        a = ellipse(sgn * 0.27, 0.22, 0.058, 0.04, rot=rot)
        d.tone(a, W_BASE, sh=0.015, hl=0.0, shc=W_SH, line=True)
    curl = stroke(bez((0.02, 0.6), (0.02, 0.74), (0.13, 0.8), (0.21, 0.73)), 0.1, 0.03)
    body = blob([(0.0, 0.012), (0.2, 0.055), (0.275, 0.22), (0.23, 0.4), (0.12, 0.53), (0.035, 0.66), (-0.08, 0.53),
                 (-0.21, 0.42), (-0.275, 0.24), (-0.2, 0.06)])
    S = union(body, curl)
    d.tone(S, W_BASE, sh=0.06, hl=0.028, shc=W_SH, hlc=W_HL)
    d.fill(body & ellipse(0.01, 0.17, 0.17, 0.12), W_CORE)
    d.fill(ellipse(-0.14, 0.46, 0.04, 0.022, rot=55), "white")
    # face
    eyes(d, [(-0.075, 0.27, 0.052, 0.068), (0.098, 0.27, 0.049, 0.065)], iris="#3B6E9E")
    d.fill(ellipse(-0.15, 0.19, 0.045, 0.026), "sprig_cheek")
    d.fill(ellipse(0.175, 0.19, 0.04, 0.025), "sprig_cheek")
    m = poly(bez((-0.0, 0.2), (0.012, 0.14), (0.048, 0.2)))
    d.fill(m, "mouth")
    d.fill(m & ellipse(0.025, 0.16, 0.02, 0.016), "tongue")
    for (x, y, r) in ((-0.3, 0.55, 0.03), (0.3, 0.45, 0.022), (-0.22, 0.72, 0.018)):
        d.glint(x, y, r, "white")


# ------------------------------------------------------------------------------------
# gloomling: mischievous round blob, glowing eyes, toothy grin, stubby horns
# ------------------------------------------------------------------------------------
G_BASE, G_SH, G_HL = "gloom_light", "gloom", "#6E5091"
G_EYE = "emit_gloom_eye"


@sprite("gloomling", "creatures")
def gloomling(d):
    # horns
    for sgn in (-1, 1):
        h = roundpoly([(sgn * 0.08, 0.52), (sgn * 0.27, 0.5), (sgn * 0.3, 0.74)], [0.02, 0.03, 0.035])
        d.tone(h, "#2B1D3A", sh=0.02, hl=0.012, hlc="#4A3560", line=True)
    # stubby feet + arms
    for sgn in (-1, 1):
        d.tone(egg(sgn * 0.16, 0.035, 0.085, 0.05, 0.03), G_BASE, sh=0.015, hl=0.0, shc=G_SH, line=True)
    body = egg(0.0, 0.3, 0.38, 0.33, 0.27, p=2.25)
    d.tone(body, G_BASE, sh=0.075, hl=0.03, shc=G_SH, hlc=G_HL)
    d.fill(ellipse(-0.22, 0.5, 0.06, 0.03, rot=35), "#8C6BB0")
    for sgn in (-1, 1):
        d.tone(ellipse(sgn * 0.37, 0.2, 0.06, 0.045, rot=sgn * -30), G_BASE, sh=0.015, hl=0.0, shc=G_SH, line=True)
    # glowing eyes with mischievous brows
    for (ex, ey, rx, ry, sgn) in ((-0.13, 0.35, 0.085, 0.09, 1), (0.14, 0.35, 0.08, 0.088, -1)):
        d.glow(ex, ey, rx * 2.0, G_EYE, a=0.35, kind="over")
        e = ellipse(ex, ey, rx, ry) & halfplane(ex, ey + ry * 0.4, -sgn * 0.5, -1.0)
        d.fill(e, G_EYE, line=0.8, lc="#1A1024")
        d.fill(e & ellipse(ex, ey - ry * 0.3, rx * 0.6, ry * 0.5), "#FFB3F0")
        d.fill(ellipse(ex + 0.022, ey - 0.012, rx * 0.36, ry * 0.42), "#1A1024")
        d.dot(ex - rx * 0.35, ey + ry * 0.1, rx * 0.22, "white")
    # toothy grin
    mouth = poly(bez((-0.17, 0.2), (-0.08, 0.06), (0.1, 0.06), (0.19, 0.21)) +
                 bez((0.19, 0.21), (0.05, 0.15), (-0.05, 0.15), (-0.17, 0.2))[1:-1])
    d.fill(mouth, "#1A1024")
    for (x, y) in ((-0.1, 0.165), (0.12, 0.165)):
        d.fill(poly([(x - 0.032, y + 0.012), (x + 0.032, y + 0.012), (x, y - 0.05)]) & mouth.moved(0, 0) | Shape(),
               "white")
    d.fill(mouth & ellipse(0.02, 0.07, 0.06, 0.03), "#C2549E")
    d.fill(ellipse(-0.24, 0.24, 0.045, 0.024), "#9A4F9E")
    d.fill(ellipse(0.26, 0.24, 0.042, 0.023), "#9A4F9E")


# ------------------------------------------------------------------------------------
# drone: round copper bot, big single eye-screen, leaf propeller
# ------------------------------------------------------------------------------------
CU, CU_SH, CU_HL = "#D58A4E", "#A65F3A", "#F2B57A"


@sprite("drone", "creatures")
def drone(d):
    # propeller mast + leaf rotor
    d.fill(stroke([(0.0, 0.38), (0.0, 0.47)], 0.035), "metal_dark", line=True)
    for tip, bend in (((-0.32, 0.5), 0.18), ((0.32, 0.5), -0.18)):
        lf = leaf((0.0, 0.48), tip, 0.1, bend=bend, fat=0.55)
        d.tone(lf, "sprig_leaf", sh=0.018, hl=0.008, line=True)
        d.line(leaf_mid((0.0, 0.48), tip, 0.1, bend), w=d.px(2.5), w1=d.px(1), c=light("sprig_leaf", 1.0))
    d.tone(ellipse(0.0, 0.485, 0.045, 0.03), CU, sh=0.01, hl=0.0, shc=CU_SH, line=True)
    # little feet / thrusters
    for sgn in (-1, 1):
        d.tone(rrect(sgn * 0.11 - 0.045, 0.0, sgn * 0.11 + 0.045, 0.07, 0.02), "metal_dark", sh=0.01, hl=0.0, line=True)
    # side bolts / ears
    for sgn in (-1, 1):
        d.tone(circle(sgn * 0.22, 0.22, 0.045), "metal", sh=0.012, hl=0.006, line=True)
    body = egg(0.0, 0.22, 0.215, 0.19, 0.18, p=2.15)
    d.tone(body, CU, sh=0.05, hl=0.022, shc=CU_SH, hlc=CU_HL, line=True)
    d.line(arc_pts(0.0, 0.22, 0.2, 200, 340, ry=0.1), w=d.px(3), c=CU_SH)
    for (x, y) in ((-0.15, 0.1), (0.15, 0.1)):
        d.dot(x, y, 0.012, CU_SH)
    # leaf badge
    d.tone(leaf((-0.13, 0.34), (-0.05, 0.38), 0.05, -0.2), "sprig_leaf", sh=0.008, hl=0.0, line=0.6)
    # eye screen
    scr = rrect(-0.14, 0.15, 0.15, 0.32, 0.06)
    d.fill(scr, "#2B2B33", line=True)
    d.fill(scr & ellipse(0.0, 0.14, 0.2, 0.06), "#3C3F52")
    d.glow(0.01, 0.235, 0.12, "emit_wisp", a=0.4, kind="over")
    d.fill(ellipse(0.01, 0.235, 0.058, 0.062), "emit_wisp")
    d.fill(ellipse(0.016, 0.228, 0.03, 0.034), "#2E6E86")
    d.dot(-0.012, 0.258, 0.017, "white")
    d.dot(0.032, 0.21, 0.008, "white")
    d.fill(ellipse(-0.08, 0.29, 0.03, 0.012, rot=20), "#5B6078")


# ------------------------------------------------------------------------------------
# birds: chubby white bird, side view (wings up / down share one canvas)
# ------------------------------------------------------------------------------------
B_BASE, B_SH = "#FFFFFF", "#D9E2F5"


def bird(d, up):
    # far wing peeks out behind
    if up:
        d.tone(leaf((-0.02, 0.05), (0.05, 0.2), 0.08, -0.2, fat=0.6), B_BASE, sh=0.012, hl=0.0, shc=B_SH, line=True)
    # tail
    tail = poly([(-0.1, 0.02), (-0.22, 0.07), (-0.2, 0.0), (-0.23, -0.04), (-0.1, -0.03)])
    d.tone(roundpoly(tail.polys[0], 0.012), B_BASE, sh=0.012, hl=0.0, shc=B_SH, line=True)
    body = union(ellipse(-0.01, -0.005, 0.15, 0.105), circle(0.085, 0.04, 0.085))
    d.tone(body, B_BASE, sh=0.03, hl=0.0, shc=B_SH, line=True)
    # beak
    d.tone(roundpoly([(0.155, 0.06), (0.215, 0.035), (0.155, 0.015)], 0.008), "beak", sh=0.008, hl=0.0, line=True)
    # eye + blush
    d.fill(ellipse(0.11, 0.065, 0.02, 0.024), "eye")
    d.dot(0.104, 0.073, 0.008, "white")
    d.fill(ellipse(0.105, 0.025, 0.022, 0.012), "#FFC2CA")
    # near wing
    if up:
        w = leaf((-0.04, 0.03), (-0.12, 0.2), 0.11, 0.25, fat=0.6, tip_round=0.2)
    else:
        w = leaf((-0.03, 0.02), (-0.13, -0.11), 0.11, -0.25, fat=0.6, tip_round=0.2)
    d.tone(w, B_BASE, sh=0.015, hl=0.0, shc=B_SH, line=True)


@sprite("bird_a", "creatures", pivot="center", group="bird")
def bird_a(d):
    bird(d, True)


@sprite("bird_b", "creatures", pivot="center", group="bird")
def bird_b(d):
    bird(d, False)
