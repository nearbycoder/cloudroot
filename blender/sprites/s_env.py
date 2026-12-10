"""Environment: bridge, sky clouds, FX, island roots, decorations."""
import math
from lib2d import (sprite, circle, ellipse, egg, roundpoly, rrect, rect, poly, union, leaf, leaf_mid, blob,
                   stroke, bez, smooth, arc_pts, above, below, leftof, rightof, halfplane, star,
                   shade, light, mix, sparkle_shape, rng, Shape, ring, sector)

INK = "outline"


# ------------------------------------------------------------------------------------
# bridge
# ------------------------------------------------------------------------------------
@sprite("bridge_plank", "env", pivot="center")
def bridge_plank(d):
    p = rrect(-0.565, -0.135, 0.565, 0.135, 0.05)
    d.tone(p, "plank", sh=0.035, hl=0.018, ldir=(-0.25, 1.0))
    dk = "plank_dark"
    d.line(smooth([(-0.44, 0.02), (-0.2, -0.005), (0.05, 0.03), (0.3, 0.0), (0.45, 0.02)]), w=d.px(3), c=dk)
    d.line(smooth([(-0.3, -0.06), (-0.1, -0.07), (0.12, -0.05)]), w=d.px(2.5), w1=d.px(1), c=dk)
    d.line(smooth([(0.1, 0.075), (0.3, 0.07), (0.42, 0.08)]), w=d.px(2.5), w1=d.px(1), c=dk)
    d.fill(ellipse(0.2, -0.02, 0.035, 0.022), dk)
    for x in (-0.5, 0.5):
        for y in (-0.06, 0.06):
            d.dot(x, y, 0.016, "metal_dark")
            d.dot(x - 0.005, y + 0.005, 0.006, "iron")


@sprite("bridge_post", "env")
def bridge_post(d):
    post = rrect(-0.065, 0.0, 0.065, 0.42, [0.02, 0.02, 0.06, 0.06])
    d.tone(post, "bark", sh=0.03, hl=0.012, ldir=(-1.0, 0.3))
    d.fill(ellipse(0.0, 0.405, 0.05, 0.022), light("plank", 1.0))
    d.line([(-0.02, 0.06), (-0.025, 0.2)], w=d.px(2.5), c=shade("bark", 1.3))
    for y in (0.26, 0.31):
        d.fill(rrect(-0.08, y - 0.026, 0.08, y + 0.026, 0.024), "rope", line=True, lc=shade("rope", 1.6))
        d.line([(-0.05, y - 0.02), (-0.02, y + 0.02)], w=d.px(2), c=shade("rope", 1.0))
        d.line([(0.02, y - 0.02), (0.05, y + 0.02)], w=d.px(2), c=shade("rope", 1.0))


# ------------------------------------------------------------------------------------
# clouds (no outline; white top, lavender-blue underside, deeper bottom)
# ------------------------------------------------------------------------------------
CLOUD_W, CLOUD_M, CLOUD_L = "#FFFFFF", "#D9E2F5", "#C3CCEB"


def cloud(d, bumps, base, k1, k2, kind="solid"):
    S = union(*[circle(x, y, r) for x, y, r in bumps], rrect(*base))
    d.fill(S, CLOUD_L, kind=kind)
    mid = S & S.moved(-0.15 * k1, k1)
    d.fill(mid, CLOUD_M, kind=kind)
    top = S & S.moved(-0.25 * k2, k2)
    d.fill(top, CLOUD_W, kind=kind)
    return S


@sprite("cloud_a", "sky", kind="soft", pivot="center")
def cloud_a(d):
    cloud(d, [(-1.45, -0.28, 0.48), (-0.82, 0.04, 0.6), (-0.08, 0.2, 0.68), (0.72, 0.04, 0.6), (1.4, -0.26, 0.5)],
          (-1.92, -0.86, 1.92, -0.2, 0.34), 0.13, 0.33)


@sprite("cloud_b", "sky", kind="soft", pivot="center")
def cloud_b(d):
    cloud(d, [(-1.12, -0.22, 0.42), (-0.5, 0.08, 0.55), (0.22, 0.14, 0.58), (0.98, -0.18, 0.44)],
          (-1.52, -0.72, 1.52, -0.16, 0.3), 0.11, 0.28)


@sprite("cloud_c", "sky", kind="soft", pivot="center")
def cloud_c(d):
    cloud(d, [(-0.74, -0.18, 0.36), (-0.15, 0.08, 0.48), (0.5, -0.06, 0.4)],
          (-1.12, -0.58, 1.12, -0.12, 0.26), 0.09, 0.22)


@sprite("cloud_puff", "sky", kind="soft", pivot="center")
def cloud_puff(d):
    cloud(d, [(-0.28, -0.08, 0.3), (0.05, 0.1, 0.34), (0.32, -0.1, 0.26)],
          (-0.56, -0.43, 0.56, -0.08, 0.2), 0.07, 0.17)


# ------------------------------------------------------------------------------------
# FX (128x128, white / greyscale for tinting, no outline)
# ------------------------------------------------------------------------------------
def fx(name):
    return sprite(name, "fx", kind="fx")


@fx("fx_star")
def fx_star(d):
    d.fill(sparkle_shape(0.0, 0.0, 0.46, thin=0.22), "#FFFFFF")
    d.fill(sparkle_shape(0.0, 0.0, 0.2, thin=0.3), "#FFFFFF")
    d.fill(circle(0.0, 0.0, 0.07), "#FFFFFF")


@fx("fx_puff")
def fx_puff(d):
    S = union(circle(-0.16, -0.08, 0.26), circle(0.1, 0.06, 0.3), circle(0.2, -0.14, 0.22), circle(-0.02, -0.18, 0.24))
    d.fill(S, "#E4E4E4")
    d.fill(S & S.moved(-0.03, 0.08), "#FFFFFF")


@fx("fx_chip")
def fx_chip(d):
    S = roundpoly([(-0.34, -0.2), (0.12, -0.36), (0.38, -0.06), (0.22, 0.32), (-0.24, 0.3)], 0.1)
    d.fill(S, "#C8C8C8")
    d.fill(S & S.moved(-0.07, 0.1), "#FFFFFF")


@fx("fx_leaf")
def fx_leaf(d):
    b, t = (-0.3, -0.34), (0.32, 0.36)
    d.fill(leaf(b, t, 0.46, bend=-0.08, fat=0.55), "#FFFFFF")
    d.line(leaf_mid(b, t, 0.46, -0.08, t0=0.0, t1=0.8), w=0.045, w1=0.015, c="#CFCFCF", kind="solid")


@fx("fx_ring")
def fx_ring(d):
    d.fill(ring(0.0, 0.0, 0.46, 0.39), "#FFFFFF")


# ------------------------------------------------------------------------------------
# decorations: 4px outline in a darker shade of their own colour (they recede)
# ------------------------------------------------------------------------------------
def deco(name, base):
    return sprite(name, "deco", kind="deco", ocol=shade(base, 2.4))


def tuft(d, col, blades, w=0.05):
    for (x, h, lean, c) in blades:
        d.fill(stroke(bez((x, 0.0), (x + lean * 0.15, h * 0.55), (x + lean, h)), w, 0.0), c or col)


@deco("deco_meadow", "grass")
def deco_meadow(d):
    g = "grass_dark"
    tuft(d, g, [(-0.1, 0.18, -0.08, None), (-0.04, 0.26, -0.03, "leaf"), (0.02, 0.22, 0.04, None),
                (0.08, 0.17, 0.09, "leaf")], 0.055)


@deco("deco_meadow_b", "grass")
def deco_meadow_b(d):
    tuft(d, "grass_dark", [(-0.12, 0.13, -0.06, None), (-0.06, 0.2, -0.02, "leaf"), (0.06, 0.15, 0.05, None)], 0.05)
    for (x, y) in ((0.03, 0.08), (0.11, 0.1), (0.07, 0.15)):
        d.fill(circle(x, y, 0.035), "leaf_light")
    d.dot(0.07, 0.11, 0.012, "leaf")


@deco("deco_meadow_flower", "petal_white")
def deco_meadow_flower(d):
    tuft(d, "grass_dark", [(-0.06, 0.12, -0.05, None), (0.06, 0.1, 0.05, None)], 0.045)
    for (x, y, c) in ((-0.05, 0.17, "petal_white"), (0.07, 0.13, "petal_white")):
        d.fill(stroke([(x, 0.0), (x, y)], 0.022), "leaf")
        for k in range(5):
            a = math.radians(90 + 72 * k)
            d.fill(circle(x + 0.03 * math.cos(a), y + 0.03 * math.sin(a), 0.027), c)
        d.fill(circle(x, y, 0.018), "petal_yellow")


@deco("deco_meadow_flower_b", "petal_pink")
def deco_meadow_flower_b(d):
    tuft(d, "grass_dark", [(-0.07, 0.1, -0.05, None), (0.0, 0.14, 0.0, None), (0.07, 0.1, 0.05, None)], 0.045)
    for (x, y, c) in ((-0.07, 0.15, "petal_pink"), (0.02, 0.2, "petal_yellow"), (0.09, 0.13, "petal_pink")):
        d.fill(stroke([(x, 0.0), (x, y)], 0.02), "leaf")
        d.fill(union(*[circle(x + 0.022 * math.cos(math.radians(90 * k + 45)),
                              y + 0.022 * math.sin(math.radians(90 * k + 45)), 0.022) for k in range(4)]), c)
        d.fill(circle(x, y, 0.012), "#FF9F40" if c != "petal_yellow" else "#FFF8EE")


@deco("deco_frost", "snow")
def deco_frost(d):
    tuft(d, "pine", [(-0.08, 0.14, -0.05, None), (0.0, 0.18, 0.0, "pine_light"), (0.08, 0.13, 0.05, None)], 0.045)
    m = union(circle(-0.07, 0.03, 0.07), circle(0.03, 0.05, 0.09), circle(0.11, 0.02, 0.06)) & above(0.0)
    d.fill(m, "snow_alt")
    d.fill(m & m.moved(-0.02, 0.03), "snow")
    tuft(d, "pine", [(-0.05, 0.16, -0.06, "pine_light"), (0.07, 0.14, 0.06, None)], 0.035)


@deco("deco_frost_b", "ice")
def deco_frost_b(d):
    for (x, h, w, t) in ((-0.08, 0.16, 0.035, 18), (0.06, 0.13, 0.03, -20), (0.0, 0.24, 0.045, 0)):
        with d.at(x, 0.0, rot=t):
            s = roundpoly([(-w, 0.0), (-w, h * 0.7), (0.0, h), (w, h * 0.7), (w, 0.0)], [0, w * 0.2, w * 0.15, w * 0.2, 0])
            d.fill(s, "#7FC9EE")
            d.fill(s & leftof(w * 0.2), "ice")
            d.fill(s & leftof(-w * 0.4), "#E8FAFF")


@deco("deco_dunes", "dry_grass")
def deco_dunes(d):
    tuft(d, "dry_grass", [(-0.09, 0.15, -0.1, None), (-0.03, 0.24, -0.04, light("dry_grass", 0.8)),
                          (0.03, 0.2, 0.05, None), (0.09, 0.14, 0.1, shade("dry_grass", 0.4))], 0.04)


@deco("deco_dunes_b", "#FFD3C4")
def deco_dunes_b(d):
    sh = sector(0.0, 0.02, 0.14, 15, 165) | ellipse(0.0, 0.02, 0.06, 0.035)
    d.fill(sh, "#F5B8A6")
    d.fill(sh & sh.moved(-0.01, 0.02), "#FFD3C4")
    for a in (35, 60, 90, 120, 145):
        d.fill(stroke([(0.0, 0.03), (0.12 * math.cos(math.radians(a)), 0.02 + 0.12 * math.sin(math.radians(a)))],
                      0.012, 0.006), "#E39A88")


@deco("deco_mire", "moss")
def deco_mire(d):
    m = union(circle(-0.08, 0.06, 0.08), circle(0.04, 0.09, 0.1), circle(0.12, 0.05, 0.07)) & above(0.0)
    d.fill(m, shade("moss", 0.6))
    d.fill(m & m.moved(-0.02, 0.03), "moss")
    d.fill(m & m.moved(-0.04, 0.06), light("moss", 0.8))
    for (x, y) in ((-0.06, 0.1), (0.04, 0.15), (0.12, 0.08)):
        d.dot(x, y, 0.012, light("moss", 1.6))


@deco("deco_mire_b", "mire_grass")
def deco_mire_b(d):
    pad = ellipse(0.0, 0.05, 0.2, 0.07) & poly([(0, 0.05), (0.3, 0.12), (0.3, 0.5), (-0.3, 0.5), (-0.3, -0.5),
                                                  (0.3, -0.5), (0.3, 0.07)])
    d.fill(ellipse(0.0, 0.045, 0.2, 0.07), "mire_grass")
    d.fill(ellipse(-0.015, 0.06, 0.18, 0.055), light("mire_grass", 0.8))
    d.fill(poly([(0.0, 0.05), (0.22, 0.08), (0.22, 0.12)]), shade("mire_grass", 0.8))
    for k in range(5):
        a = 90 + (k - 2) * 32
        d.fill(leaf((-0.04, 0.08), (-0.04 + 0.1 * math.cos(math.radians(a)), 0.08 + 0.1 * math.sin(math.radians(a))),
                    0.05, fat=0.6), "petal_pink")
    d.fill(circle(-0.04, 0.1, 0.02), "petal_yellow")


@deco("deco_ember", "ash")
def deco_ember(d):
    tuft(d, "ash", [(-0.08, 0.13, -0.08, None), (-0.02, 0.19, -0.02, light("ash", 0.8)), (0.05, 0.15, 0.06, None),
                    (0.1, 0.1, 0.1, shade("ash", 0.4))], 0.04)


@deco("deco_ember_b", "basalt")
def deco_ember_b(d):
    d.glow(0.0, 0.07, 0.16, "emit_lava", a=0.35, kind="aura")
    p = roundpoly([(-0.12, 0.0), (0.12, 0.0), (0.13, 0.08), (0.03, 0.14), (-0.1, 0.11)], 0.04)
    d.fill(p, "basalt")
    d.fill(p & p.moved(-0.015, 0.025), "ash")
    d.fill(stroke([(-0.06, 0.03), (-0.01, 0.07), (0.05, 0.05), (0.09, 0.09)], 0.022), "emit_lava")
    d.fill(stroke([(-0.06, 0.03), (-0.01, 0.07), (0.05, 0.05), (0.09, 0.09)], 0.009), "emit_ember")


@deco("pebble", "rock")
def pebble(d):
    p = roundpoly([(-0.11, 0.0), (0.1, 0.0), (0.12, 0.07), (0.02, 0.12), (-0.09, 0.09)], 0.04)
    d.fill(p, "rock")
    d.fill(p & above(0.06), "rock_light")


@deco("pebble_b", "rock")
def pebble_b(d):
    for (x, s_) in ((-0.07, 1.0), (0.08, 0.7)):
        p = roundpoly([(x - 0.08 * s_, 0.0), (x + 0.08 * s_, 0.0), (x + 0.07 * s_, 0.07 * s_), (x - 0.06 * s_, 0.09 * s_)],
                      0.03 * s_)
        d.fill(p, "rock_dark" if s_ < 1 else "rock")
        d.fill(p & above(0.055 * s_), "rock_light")


# ------------------------------------------------------------------------------------
# island roots: hang below the cliff edge, pivot at the top centre
# ------------------------------------------------------------------------------------
def roots(d, seed, clump_w, clump_h, strands):
    R = rng("roots", seed)
    pts = [(-clump_w, 0.12), (clump_w, 0.12), (clump_w, -0.02)]
    n = 6
    for i in range(n + 1):
        t = i / n
        x = clump_w * (1 - 2 * t)
        y = -clump_h * (0.55 + 0.45 * math.sin(math.pi * t)) + R.uniform(-0.03, 0.03)
        pts.append((x * (0.85 + 0.15 * math.sin(math.pi * t)), y))
    pts.append((-clump_w, -0.02))
    earth = blob(pts, alpha=0.5)
    for (x0, y1, wid, sway) in strands:
        y0 = -clump_h * 0.55
        path = smooth([(x0, y0), (x0 + sway * 0.6, y0 + (y1 - y0) * 0.35), (x0 - sway * 0.3, y0 + (y1 - y0) * 0.7),
                       (x0 + sway * 0.5, y1)])
        d.fill(stroke(path, wid * 0.75, 0.0), "soil_dark", line=True, lc=OUT_ROOT)
        # rootlets
        k = len(path) // 2
        px_, py_ = path[k]
        side = 1 if sway >= 0 else -1
        twig = smooth([(px_, py_), (px_ + side * 0.06, py_ - 0.05), (px_ + side * 0.08, py_ - 0.12)])
        d.fill(stroke(twig, wid * 0.4, 0.0), "soil_dark", line=True, lc=OUT_ROOT)
        d.fill(stroke([(x - wid * 0.12, y) for x, y in path[:len(path) // 2]], wid * 0.22, 0.004), "soil")
    d.tone(earth, "soil", sh=0.06, hl=0.035, shc="soil_dark", hlc=light("soil", 1.2))
    for (x, y, r) in ((-clump_w * 0.4, -clump_h * 0.35, 0.03), (clump_w * 0.3, -clump_h * 0.62, 0.025)):
        d.tone(ellipse(x, y, r * 1.3, r), "rock", sh=r * 0.3, hl=0.0, line=0.8)
    for (x0, x1, y) in ((-clump_w * 0.7, clump_w * 0.1, -0.08), (-clump_w * 0.1, clump_w * 0.6, -0.2)):
        d.line([(x0, y), (x1, y + 0.01)], w=d.px(3), c=shade("soil", 0.9))


OUT_ROOT = "outline"


@sprite("roots_a", "env", pivot="top")
def roots_a(d):
    roots(d, 1, 0.27, 0.4, [(-0.14, -0.88, 0.05, -0.06), (0.05, -0.98, 0.06, 0.07), (0.18, -0.7, 0.04, 0.05)])


@sprite("roots_b", "env", pivot="top")
def roots_b(d):
    roots(d, 2, 0.25, 0.34, [(-0.1, -0.75, 0.05, 0.08), (0.12, -0.92, 0.055, -0.05)])


@sprite("roots_c", "env", pivot="top")
def roots_c(d):
    roots(d, 3, 0.28, 0.46, [(-0.18, -0.7, 0.04, -0.05), (-0.02, -0.96, 0.06, 0.04), (0.16, -0.82, 0.045, 0.08)])
