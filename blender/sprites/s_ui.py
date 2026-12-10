"""UI icons (256x256, 10px plum outline), island icons and the app icon."""
import math
from lib2d import (sprite, circle, ellipse, egg, roundpoly, rrect, rect, poly, union, leaf, leaf_mid, blob,
                   stroke, bez, smooth, arc_pts, above, below, leftof, rightof, halfplane, star,
                   shade, light, mix, sparkle_shape, rng, Shape, ring, sector, OUTLINE, outline_of)

INK = "outline"


def ui(name):
    return sprite(name, "ui", kind="icon")


def heart_shape():
    lobes = union(circle(-0.185, 0.1, 0.215), circle(0.185, 0.1, 0.215))
    tip = roundpoly([(-0.39, 0.06), (0.0, -0.38), (0.39, 0.06), (0.0, 0.2)], [0.0, 0.07, 0.0, 0.0])
    return outline_of(union(lobes, tip & below(0.12)), 0.0, 0.0)


def heart_fill(d, S):
    d.tone(S, "berry", sh=0.07, hl=0.03, hlc="#FF7A86", shc="#C12357")
    d.fill(ellipse(-0.22, 0.17, 0.085, 0.05, rot=40) & S, "white")
    d.dot(-0.1, 0.24, 0.022, "white")


@ui("ui_heart")
def ui_heart(d):
    heart_fill(d, heart_shape())


@ui("ui_heart_half")
def ui_heart_half(d):
    S = heart_shape()
    d.fill(S & rightof(0.0), OUTLINE, a=0.35)
    heart_fill(d, S & leftof(0.0))
    d.line([(0.0, -0.33), (0.0, 0.13)], w=d.px(5), c=INK)


@ui("ui_heart_empty")
def ui_heart_empty(d):
    d.fill(heart_shape(), OUTLINE, a=0.35)


@ui("ui_bolt")
def ui_bolt(d):
    pts = [(-0.04, 0.43), (0.23, 0.43), (0.07, 0.09), (0.25, 0.09), (-0.12, -0.43), (-0.03, -0.05), (-0.23, -0.05)]
    S = roundpoly(pts, [0.035, 0.035, 0.015, 0.035, 0.04, 0.015, 0.035])
    d.tone(S, "petal_yellow", sh=0.05, hl=0.025, shc="#F0A92E", hlc="#FFF2A6")
    d.line([(-0.02, 0.36), (-0.14, 0.04)], w=0.03, c="white", kind="solid")


@ui("ui_hammer")
def ui_hammer(d):
    with d.at(0.02, -0.02, rot=-38):
        h = rrect(-0.05, -0.44, 0.05, 0.22, 0.045)
        d.tone(h, "plank", sh=0.025, hl=0.012, line=True, ldir=(-1, 0.3))
        d.line([(-0.015, -0.38), (-0.015, 0.1)], w=d.px(4), c=light("plank", 1.2))
        d.tone(rrect(-0.07, 0.12, 0.07, 0.2, 0.02), "rope", sh=0.015, hl=0.0, line=True)
        head = rrect(-0.28, 0.17, 0.27, 0.38, [0.04, 0.08, 0.08, 0.04])
        d.tone(head, "metal", sh=0.05, hl=0.025, line=True)
        d.fill(rrect(-0.28, 0.17, -0.2, 0.38, 0.03), "metal_dark", line=True)
        d.line([(-0.12, 0.33), (0.18, 0.33)], w=d.px(5), c="#C9D3DD")


@ui("ui_star")
def ui_star(d):
    S = star(0.0, -0.03, 0.44, 0.2, 5, r=0.06, ri_r=0.03)
    d.tone(S, "gold", sh=0.07, hl=0.035, shc="gold_dark", hlc="#FFE88A")
    d.fill(ellipse(-0.11, 0.1, 0.06, 0.035, rot=30), "white")
    d.dot(-0.03, 0.16, 0.018, "white")


@ui("ui_bag")
def ui_bag(d):
    bc = "#C98B52"
    neck = roundpoly([(-0.17, 0.08), (0.17, 0.08), (0.12, 0.24), (-0.12, 0.24)], 0.02)
    body = egg(0.0, -0.12, 0.33, 0.24, 0.27, p=2.2) | neck
    d.tone(body, bc, sh=0.07, hl=0.03, line=True)
    frill = union(*[circle(x, 0.29, 0.07) for x in (-0.13, -0.045, 0.045, 0.13)])
    d.tone(frill, light(bc, 0.6), sh=0.02, hl=0.0, line=True)
    d.fill(rrect(-0.19, 0.13, 0.19, 0.2, 0.035), "cloth_red", line=True)
    for sgn in (-1, 1):
        lp = ellipse(sgn * 0.09, 0.2, 0.08, 0.05, rot=sgn * 25)
        d.fill(lp, "cloth_red", line=True)
        d.fill(ellipse(sgn * 0.09, 0.2, 0.035, 0.018, rot=sgn * 25), shade("cloth_red", 1.4))
    d.fill(circle(0.0, 0.165, 0.045), "cloth_red", line=True)
    d.fill(stroke(bez((-0.03, 0.14), (-0.08, 0.05), (-0.06, -0.02)), 0.035, 0.03), "cloth_red", line=True)
    # leaf patch
    lf = leaf((-0.06, -0.2), (0.12, -0.02), 0.13, bend=-0.15)
    d.tone(lf, "leaf", sh=0.02, hl=0.0, line=True)
    d.line(leaf_mid((-0.06, -0.2), (0.12, -0.02), 0.13, -0.15), w=d.px(4), w1=d.px(1), c=light("leaf", 1.2))
    d.line(arc_pts(0.0, -0.12, 0.24, 200, 250), w=d.px(5), c=shade(bc, 1.1))


@ui("ui_map")
def ui_map(d):
    xs = [-0.42, -0.14, 0.14, 0.42]
    off = [0.05, -0.05, 0.05, -0.05]
    panels = []
    for i in range(3):
        panels.append(poly([(xs[i], -0.3 + off[i]), (xs[i + 1], -0.3 + off[i + 1]), (xs[i + 1], 0.3 + off[i + 1]),
                            (xs[i], 0.3 + off[i])]))
    allp = union(*panels)
    d.band(allp)
    for i, p in enumerate(panels):
        d.fill(p, "#F6E9C9" if i % 2 == 0 else "#E5D2A6")
    # land + water
    d.fill(blob([(-0.36, 0.12), (-0.22, 0.24), (-0.05, 0.2), (0.02, 0.05), (-0.12, -0.05), (-0.3, -0.02)]) & allp,
           "#9DD47A")
    d.fill(blob([(0.12, -0.2), (0.26, -0.1), (0.36, -0.2), (0.3, -0.3), (0.16, -0.3)]) & allp, "#9DD47A")
    d.fill(ellipse(0.24, 0.17, 0.1, 0.06) & allp, "#8FCBF0")
    for i in range(7):
        t = i / 6
        x = -0.28 + 0.48 * t
        y = 0.02 - 0.18 * math.sin(t * math.pi * 0.9) + 0.04 * t
        d.dot(x, y, 0.016, "cloth_red")
    for sgn in (-1, 1):
        d.line([(0.22 - 0.04, -0.2 + sgn * 0.04), (0.22 + 0.04, -0.2 - sgn * 0.04)], w=0.03, c="cloth_red",
               kind="solid")
    for i in (1, 2):
        d.line([(xs[i], -0.3 + off[i]), (xs[i], 0.3 + off[i])], w=d.px(4), c="#C9B184")


@ui("ui_gear")
def ui_gear(d):
    n = 8
    pts = []
    for i in range(n):
        a = 360.0 * i / n
        for (da, r) in ((-12, 0.42), (12, 0.42), (18, 0.31), (45 - 18, 0.31)):
            pts.append((r * math.cos(math.radians(a + da)), r * math.sin(math.radians(a + da))))
    g = roundpoly(pts, 0.03)
    d.tone(g, "metal", sh=0.07, hl=0.03, hlc="#C3CDD8")
    d.fill(ring(0.0, 0.0, 0.22, 0.16), shade("metal", 0.6))
    d.fill(circle(0.0, 0.0, 0.12), "metal_dark", line=True)
    d.fill(circle(0.0, 0.0, 0.065), INK)
    d.dot(-0.22, 0.22, 0.03, "white")


# ------------------------------------------------------------------------------------
# island icons: tiny floating island of each biome with its signature feature
# ------------------------------------------------------------------------------------
BIOMES = {
    #           top,           lip,           cliff,          cliff_dark
    "meadow": ("grass", "grass_dark", "soil", "soil_dark"),
    "frost": ("snow", "snow_shade", "frost_rock", "frost_rock_dark"),
    "dunes": ("sand", "sand_dark", "sandstone", "sandstone_dark"),
    "mire": ("mire_grass", "mire_grass_alt", "mire_soil", "mire_soil_dark"),
    "ember": ("ash", "ash_alt", "basalt", "charcoal"),
}


def island(d, biome):
    top, lip, cl, cld = BIOMES[biome]
    y0 = -0.1
    cliff = blob([(-0.37, y0), (-0.3, y0 - 0.14), (-0.18, y0 - 0.26), (-0.04, y0 - 0.34), (0.08, y0 - 0.31),
                  (0.22, y0 - 0.22), (0.32, y0 - 0.12), (0.37, y0)])
    for (x, y1, sw) in ((-0.14, y0 - 0.38, -0.03), (0.12, y0 - 0.36, 0.03)):
        d.fill(stroke(smooth([(x, y0 - 0.2), (x + sw, (y0 - 0.2 + y1) / 2), (x - sw * 0.5, y1)]), 0.035, 0.0),
               "soil_dark", line=True)
    d.tone(cliff, cl, sh=0.06, hl=0.025, shc=cld, line=True)
    d.line(smooth([(-0.28, y0 - 0.12), (-0.05, y0 - 0.15), (0.2, y0 - 0.12)]), w=d.px(5), c=cld)
    d.line(smooth([(-0.12, y0 - 0.24), (0.06, y0 - 0.25)]), w=d.px(5), c=cld)
    disc = ellipse(0.0, y0 + 0.01, 0.4, 0.13)
    d.fill(disc.moved(0.0, -0.035), lip, line=True)
    d.tone(disc, top, sh=0.025, hl=0.012, line=True)


def feature(d, biome):
    import s_nodes as N
    if biome == "meadow":
        with d.at(0.02, -0.08, 0.24):
            N.tree_oak(d)
        with d.at(-0.24, -0.1, 0.3):
            N.flowers(d)
    elif biome == "frost":
        with d.at(0.02, -0.08, 0.24):
            N.pine_frost(d)
        with d.at(-0.24, -0.1, 0.3):
            N.crystal_frost(d)
    elif biome == "dunes":
        with d.at(0.04, -0.08, 0.36):
            N.cactus(d)
        with d.at(-0.22, -0.1, 0.32):
            N.rock_sandstone(d)
    elif biome == "mire":
        with d.at(0.04, -0.08, 0.36):
            N.mushroom_giant(d)
        with d.at(-0.24, -0.1, 0.34):
            N.glowshroom(d)
    elif biome == "ember":
        with d.at(0.06, -0.08, 0.25):
            N.tree_charred(d)
        with d.at(-0.2, -0.1, 0.34):
            N.ember_vent(d)


def _island_icon(biome):
    def fn(d):
        island(d, biome)
        feature(d, biome)
    return fn


for _b in BIOMES:
    sprite("icon_island_" + _b, "islands", kind="icon")(_island_icon(_b))


# ------------------------------------------------------------------------------------
# app icon (1024 opaque)
# ------------------------------------------------------------------------------------
@sprite("app_icon", "app", kind="app")
def app_icon(d):
    import s_env
    import s_sprig
    import s_items
    d.vgrad(-0.5, -0.5, 0.5, 0.5, "#4FAEF0", "#C4EEFF", kind="bg")
    with d.at(-0.27, 0.3, 0.13):
        s_env.cloud(d, [(-1.12, -0.22, 0.42), (-0.5, 0.08, 0.55), (0.22, 0.14, 0.58), (0.98, -0.18, 0.44)],
                    (-1.52, -0.72, 1.52, -0.16, 0.3), 0.11, 0.28, kind="bg")
    with d.at(0.36, -0.06, 0.15):
        s_env.cloud(d, [(-0.74, -0.18, 0.36), (-0.15, 0.08, 0.48), (0.5, -0.06, 0.4)],
                    (-1.12, -0.58, 1.12, -0.12, 0.26), 0.09, 0.22, kind="bg")
    with d.at(-0.4, -0.2, 0.1):
        s_env.cloud(d, [(-0.74, -0.18, 0.36), (-0.15, 0.08, 0.48), (0.5, -0.06, 0.4)],
                    (-1.12, -0.58, 1.12, -0.12, 0.26), 0.09, 0.22, kind="bg")
    with d.at(0.0, -0.595, 0.9):
        s_sprig.draw_sprig(d, "happy")
    with d.at(0.31, 0.31, 0.3, rot=-12):
        s_items.item_glim(d)
    d.glint(-0.33, 0.06, 0.04)
    d.glint(0.16, 0.42, 0.03)
