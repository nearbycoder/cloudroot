"""Items: 256x256 icons (also world drops). Canvas spans [-0.5, 0.5]; items fill ~80%."""
import math
from lib2d import (sprite, circle, ellipse, egg, roundpoly, rrect, rect, poly, union, leaf, leaf_mid, blob,
                   stroke, bez, smooth, arc_pts, above, below, leftof, rightof, halfplane, star,
                   shade, light, mix, sparkle_shape, rng, Shape, ring, sector)


def item(name):
    return sprite(name, "items", kind="icon")


@item("item_wood")
def item_wood(d):
    with d.at(0.0, -0.03, 1.0, rot=16):
        body = rrect(-0.3, -0.155, 0.38, 0.155, [0, 0.13, 0.13, 0])
        d.tone(body, "bark", sh=0.06, hl=0.03)
        dk = shade("bark", 1.3)
        for (y, x0, x1) in ((0.075, -0.18, 0.2), (-0.04, -0.12, 0.3), (0.02, 0.12, 0.33)):
            d.line([(x0, y), (x1, y + 0.006)], w=d.px(5), w1=d.px(2), c=dk)
        # twig + leaf
        d.line(bez((0.1, 0.14), (0.12, 0.22), (0.17, 0.27)), w=0.05, w1=0.035, c="bark", kind="solid")
        lf = leaf((0.165, 0.265), (0.3, 0.33), 0.12, bend=-0.25)
        d.tone(lf, "leaf", sh=0.022, hl=0.01, line=True)
        d.line(leaf_mid((0.165, 0.265), (0.3, 0.33), 0.12, -0.25), w=d.px(4), w1=d.px(1.5), c=light("leaf", 1.2))
        # end grain cap
        cap = ellipse(-0.3, 0.0, 0.1, 0.155)
        d.fill(cap, shade("bark", 0.6), line=True)
        face = ellipse(-0.3, 0.0, 0.078, 0.128)
        d.tone(face, light("plank", 1.6), sh=0.015, hl=0.0, shc=light("plank", 0.8))
        ringc = "plank"
        d.line(arc_pts(-0.3, 0.0, 0.052, 0, 360, ry=0.088), w=d.px(5), c=ringc, closed=True)
        d.line(arc_pts(-0.3, 0.0, 0.025, 0, 360, ry=0.045), w=d.px(5), c=ringc, closed=True)
        d.line([(-0.3, 0.01), (-0.3, 0.12)], w=d.px(4), w1=d.px(1), c=ringc)


from s_nodes import rock_body, nugget, shard, berry, iron_veins  # noqa: E402

INK = "outline"


def facet_col(angle_deg, cols):
    """Pick a tone for a facet whose outward normal points at angle_deg (light from upper-left)."""
    lx, ly = -0.55, 0.835
    v = math.cos(math.radians(angle_deg)) * lx + math.sin(math.radians(angle_deg)) * ly
    if v > 0.55:
        return cols[0]
    if v > -0.1:
        return cols[1]
    if v > -0.6:
        return cols[2]
    return cols[3]


@item("item_glim")
def item_glim(d):
    d.glow(0.0, 0.0, 0.5, "emit_glim", a=0.35)
    R, r = 0.37, 0.2
    n = 8
    outer = [(R * math.cos(math.radians(22.5 + 45 * i)), R * math.sin(math.radians(22.5 + 45 * i))) for i in range(n)]
    inner = [(r * math.cos(math.radians(22.5 + 45 * i)), r * math.sin(math.radians(22.5 + 45 * i))) for i in range(n)]
    gem = roundpoly(outer, 0.05)
    d.fill(gem, "gold_dark", line=True)
    cols = ("#FFF7B8", "emit_glim", "gold", "gold_dark")
    for i in range(n):
        a = 22.5 + 45 * i + 22.5
        f = poly([outer[i], outer[(i + 1) % n], inner[(i + 1) % n], inner[i]]) & gem
        d.fill(f, facet_col(a, cols))
    for i in range(n):
        d.line([inner[i], (outer[i][0] * 0.97, outer[i][1] * 0.97)], w=d.px(4), c="#E8A21E")
    table = poly(inner)
    d.fill(table, "#FFF09A", line=True, lc="#E8A21E")
    d.fill(table & poly([(-0.2, 0.2), (0.05, 0.2), (-0.2, -0.05)]), "#FFFBD6")
    # embossed star on the table
    d.fill(star(0.0, -0.005, 0.1, 0.045, 5, r=0.012), "gold", line=0.7, lc="#E8A21E")
    d.line([(-0.27, 0.12), (-0.13, 0.26)], w=0.035, c="white", kind="solid")
    d.glint(-0.27, 0.27, 0.11)
    d.glint(0.3, -0.26, 0.06)


@item("item_stone")
def item_stone(d):
    with d.at(0.0, -0.33, 1.05):
        sil = [(-0.36, 0.0), (0.34, 0.0), (0.38, 0.3), (0.2, 0.58), (-0.06, 0.64), (-0.3, 0.55), (-0.39, 0.28)]
        ridge = [(-0.42, 0.33), (-0.1, 0.24), (0.2, 0.26), (0.42, 0.34)]
        S, T = rock_body(d, sil, ridge, "rock", top="rock_light", crease=((0.2, 0.26), (0.24, -0.05)), r=0.1)
        dk = shade("rock", 1.5)
        d.line([(-0.16, 0.2), (-0.12, 0.12), (-0.16, 0.05)], w=d.px(5), w1=d.px(2), c=dk)
        d.fill(ellipse(-0.14, 0.47, 0.06, 0.03, rot=10), light("rock_light", 0.8))


@item("item_coal")
def item_coal(d):
    for i, (x, y, r) in enumerate(((0.12, -0.12, 0.2), (-0.17, -0.05, 0.24), (0.06, 0.16, 0.2))):
        nugget(d, x, y, r, "coal", 40 + i, shc="#1B1A21", hlc="#5A5966", glint=False)
        d.line([(x - r * 0.2, y + r * 0.55), (x + r * 0.1, y - 0.0), (x + r * 0.55, y - r * 0.2)], w=d.px(4),
               c="#4A4954")
        d.dot(x - r * 0.4, y + r * 0.35, r * 0.13, "white")
        d.dot(x - r * 0.15, y + r * 0.5, r * 0.06, "white")


@item("item_fiber")
def item_fiber(d):
    cols = ["leaf_dark", "leaf", "leaf_light", "leaf", "leaf_dark", "leaf", "leaf_light"]
    tips = [(-0.33, 0.3), (-0.22, 0.38), (-0.08, 0.42), (0.06, 0.41), (0.19, 0.38), (0.31, 0.31), (0.0, 0.3)]
    for (tx, ty), c in zip(tips, cols):
        d.tone(leaf((tx * 0.15, -0.38), (tx, ty), 0.11, bend=-tx * 0.3, fat=0.45), c, sh=0.02, hl=0.0, line=True)
    for (tx, ty), c in (((-0.15, -0.42), "leaf"), ((0.17, -0.42), "leaf_dark")):
        d.tone(leaf((0.0, -0.1), (tx, ty), 0.09, fat=0.5), c, sh=0.015, hl=0.0, line=True)
    band = rrect(-0.12, -0.16, 0.12, -0.04, 0.03)
    d.tone(band, "rope", sh=0.025, hl=0.0, line=True)
    for x in (-0.06, 0.0, 0.06):
        d.line([(x - 0.01, -0.15), (x + 0.01, -0.05)], w=d.px(4), c=shade("rope", 1.2))
    d.line(bez((0.1, -0.1), (0.22, -0.12), (0.25, -0.24)), w=0.03, c="rope", kind="solid")


@item("item_berry")
def item_berry(d):
    d.line(bez((0.0, 0.18), (0.02, 0.3), (0.1, 0.36)), w=0.035, c="bark", kind="solid")
    lf = leaf((0.04, 0.28), (0.3, 0.36), 0.15, bend=-0.2)
    d.tone(lf, "leaf", sh=0.03, hl=0.012, line=True)
    d.line(leaf_mid((0.04, 0.28), (0.3, 0.36), 0.15, -0.2), w=d.px(4), w1=d.px(1), c=light("leaf", 1.2))
    for (x, y, r) in ((-0.15, -0.02, 0.17), (0.15, 0.0, 0.16), (0.0, -0.22, 0.17)):
        d.tone(circle(x, y, r), "berry", sh=r * 0.3, hl=r * 0.1, line=True)
        d.fill(ellipse(x - r * 0.38, y + r * 0.38, r * 0.25, r * 0.16, rot=40), "white")
        d.dot(x + r * 0.05, y + r * 0.55, r * 0.07, "white")
    for (x, y) in ((-0.15, 0.14), (0.15, 0.15)):
        d.fill(star(x, y, 0.045, 0.02, 5, r=0.006), "leaf_dark")


@item("item_petal")
def item_petal(d):
    p2 = leaf((0.12, -0.3), (0.32, 0.2), 0.3, bend=-0.1, fat=0.7, tip_round=0.35)
    d.tone(p2, "#FFC2D4", sh=0.03, hl=0.0, line=True)
    p1 = leaf((-0.05, -0.36), (-0.12, 0.36), 0.42, bend=0.12, fat=0.75, tip_round=0.4)
    d.tone(p1, "petal_pink", sh=0.05, hl=0.025, line=True)
    for t in (-0.06, 0.0, 0.06):
        d.line(bez((-0.05, -0.3), (-0.08 + t, 0.0), (-0.1 + t * 2.2, 0.22)), w=d.px(5), w1=d.px(1),
               c=light("petal_pink", 1.0))
    d.fill(ellipse(-0.2, 0.12, 0.04, 0.1, rot=-10), "#FFE3EC")


def ore_chunk(d):
    sil = [(-0.38, 0.0), (0.36, 0.0), (0.4, 0.28), (0.24, 0.56), (-0.04, 0.62), (-0.3, 0.55), (-0.41, 0.3)]
    ridge = [(-0.44, 0.34), (-0.1, 0.26), (0.22, 0.27), (0.44, 0.33)]
    return rock_body(d, sil, ridge, "rock", top="rock_light", crease=((0.22, 0.27), (0.27, -0.05)), r=0.1)


@item("item_iron_ore")
def item_iron_ore(d):
    with d.at(0.0, -0.32, 1.05):
        S, T = ore_chunk(d)
        iron_veins(d, S, ([(-0.42, 0.16), (-0.28, 0.12), (-0.18, 0.2), (-0.02, 0.1)],), 0.045)
        for i, (x, y, r) in enumerate(((0.1, 0.13, 0.1), (-0.12, 0.42, 0.09), (0.2, 0.42, 0.07), (-0.27, 0.32, 0.06))):
            nugget(d, x, y, r, "#C9D6E6", 50 + i, clip=S, shc="#8496B4", hlc="#F4F8FF")


@item("item_gold_ore")
def item_gold_ore(d):
    with d.at(0.0, -0.32, 1.05):
        S, T = ore_chunk(d)
        for i, (x, y, r) in enumerate(((0.08, 0.14, 0.11), (-0.18, 0.13, 0.08), (-0.08, 0.43, 0.095), (0.2, 0.42, 0.07))):
            nugget(d, x, y, r, "gold", 60 + i, clip=S, shc="gold_dark", hlc="#FFF1A8")
    d.glint(-0.25, 0.25, 0.08)
    d.glint(0.3, 0.2, 0.05)


@item("item_sand")
def item_sand(d):
    m = blob([(-0.4, -0.3), (-0.3, -0.16), (-0.12, 0.08), (0.0, 0.2), (0.12, 0.1), (0.3, -0.12), (0.4, -0.3)])
    m = (m & above(-0.31)) | rrect(-0.4, -0.33, 0.4, -0.27, 0.03)
    d.tone(m, "sand", sh=0.08, hl=0.035, shc="sand_dark", hlc="#FFF0C4")
    for pts in ([(-0.2, -0.12), (-0.05, -0.08)], [(0.02, -0.2), (0.2, -0.16)], [(-0.06, 0.06), (0.04, 0.04)]):
        d.line(pts, w=d.px(5), w1=d.px(2), c="sand_dark")
    R = rng("sand")
    for i in range(14):
        x, y = R.uniform(-0.3, 0.3), R.uniform(-0.28, 0.05)
        if abs(x) < 0.32 - (y + 0.28) * 0.9:
            d.dot(x, y, R.uniform(0.008, 0.014), R.choice(["sand_dark", "#FFF6D8"]))
    with d.at(0.2, -0.27, 0.85, rot=-12):
        sh = sector(0.0, 0.0, 0.11, 10, 170) | ellipse(0.0, 0.0, 0.05, 0.03)
        d.tone(sh, "#FFD3C4", sh=0.015, hl=0.0, line=True)
        for a in (40, 70, 90, 110, 140):
            d.line([(0, 0), (0.09 * math.cos(math.radians(a)), 0.09 * math.sin(math.radians(a)))], w=d.px(3),
                   c="#E8A99A")


@item("item_sunfruit")
def item_sunfruit(d):
    f = egg(0.0, -0.05, 0.33, 0.3, 0.31)
    d.tone(f, "sunfruit", sh=0.07, hl=0.03, line=True)
    for a in (-40, -20, 0, 20, 40):
        d.line(arc_pts(0.0, -0.05, 0.22, 270 + a - 6, 270 + a + 6), w=d.px(4), c=shade("sunfruit", 0.6))
    d.fill(ellipse(-0.14, 0.1, 0.09, 0.05, rot=35), "#FFD27A")
    d.dot(-0.05, 0.16, 0.02, "white")
    # sun crown
    d.fill(star(0.0, 0.26, 0.11, 0.05, 6, r=0.015), "#FFE066", line=True)
    for (b, t_, bend) in (((0.0, 0.24), (-0.18, 0.38), 0.2), ((0.0, 0.24), (0.2, 0.4), -0.2)):
        d.tone(leaf(b, t_, 0.1, bend), "cactus_light", sh=0.015, hl=0.0, line=True)


@item("item_frost_crystal")
def item_frost_crystal(d):
    d.glow(0.0, 0.0, 0.5, "emit_frost", a=0.3)
    cl, cm, cr = "#E8FAFF", "ice", "#6FBCE8"
    shard(d, -0.17, -0.34, 0.5, 0.1, 18, cl, cm, cr)
    shard(d, 0.18, -0.34, 0.48, 0.1, -18, cl, cm, cr)
    shard(d, 0.0, -0.36, 0.76, 0.14, 0, cl, cm, cr)
    d.glint(-0.26, 0.22, 0.08)
    d.glint(0.28, 0.08, 0.05)


def mushroom(d, x, y, h, capw, caph, cap_col, stem="mushroom_stem", spots=True, spot_col="white", glow=False,
             tilt=0.0):
    with d.at(x, y, rot=tilt):
        st = roundpoly([(-capw * 0.22, 0.0), (capw * 0.22, 0.0), (capw * 0.17, h), (-capw * 0.17, h)],
                       [capw * 0.08, capw * 0.08, 0.0, 0.0])
        d.tone(st, stem, sh=capw * 0.08, hl=0.0, line=True, ldir=(-1, 0.2))
        cap = egg(0.0, h, capw, caph, caph * 0.28, p=2.1)
        d.fill(cap & below(h + 0.001) & ellipse(0.0, h, capw * 0.9, caph * 0.28), shade(stem, 1.2))
        d.tone(cap & above(h - caph * 0.18), cap_col, sh=caph * 0.22, hl=caph * 0.1, line=True)
        if spots:
            for (sx, sy, sr) in ((-0.45, 0.45, 0.17), (0.15, 0.68, 0.14), (0.5, 0.3, 0.12), (-0.1, 0.22, 0.1)):
                s = ellipse(sx * capw, h + sy * caph, sr * capw, sr * capw * 0.8)
                d.fill(s & cap, spot_col)
        d.fill(ellipse(-capw * 0.5, h + caph * 0.62, capw * 0.14, caph * 0.09, rot=35) & cap, "white")


@item("item_mushroom")
def item_mushroom(d):
    mushroom(d, 0.0, -0.4, 0.34, 0.36, 0.34, "mushroom_cap")


@item("item_clay")
def item_clay(d):
    c = blob([(-0.36, -0.22), (-0.3, 0.12), (-0.08, 0.3), (0.22, 0.26), (0.38, 0.02), (0.3, -0.26), (0.0, -0.32)])
    d.tone(c, "clay", sh=0.08, hl=0.035, shc="clay_dark")
    for r in (0.05, 0.1, 0.15):
        d.line(arc_pts(0.06, 0.0, r, 120, 400, ry=r * 0.8), w=d.px(4), c="clay_dark", cap=True)
    d.fill(ellipse(-0.18, 0.12, 0.07, 0.04, rot=30), light("clay", 1.3))


@item("item_glowcap")
def item_glowcap(d):
    d.glow(0.0, 0.05, 0.5, "emit_glowcap", a=0.4)
    mushroom(d, 0.0, -0.38, 0.3, 0.32, 0.32, "emit_glowcap", spot_col="#DFFFF8")
    for (x, y, r) in ((-0.32, 0.25, 0.02), (0.33, 0.3, 0.025), (0.28, -0.1, 0.018)):
        d.dot(x, y, r, "#DFFFF8", kind="over")


@item("item_obsidian")
def item_obsidian(d):
    pts = [(-0.08, -0.38), (0.26, -0.26), (0.34, 0.08), (0.1, 0.4), (-0.26, 0.2), (-0.32, -0.12)]
    S = roundpoly(pts, 0.03)
    d.fill(S, "obsidian", line=True)
    c = (0.0, 0.0)
    cols = ("#8C7AB8", "obsidian_sheen", "#3A2F4C", "obsidian")
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        ang = math.degrees(math.atan2((a[1] + b[1]) / 2, (a[0] + b[0]) / 2))
        f = poly([a, b, (0.03, 0.03)]) & S
        d.fill(f, facet_col(ang, cols))
        d.line([a, (0.03, 0.03)], w=d.px(3), c="#1C1626")
    d.line([(-0.2, 0.14), (0.06, 0.34)], w=0.03, c="#D9CCFF", kind="solid")
    d.glint(-0.22, 0.26, 0.07, "#E7DEFF")


@item("item_ember_core")
def item_ember_core(d):
    d.glow(0.0, 0.0, 0.5, "emit_lava", a=0.5)
    o = circle(0.0, 0.0, 0.3)
    d.tone(o, "emit_lava", sh=0.06, hl=0.0, line=True, shc="#D9431F")
    d.fill(blob([(-0.2, -0.08), (-0.1, 0.18), (0.08, 0.22), (0.2, 0.02), (0.1, -0.2), (-0.1, -0.2)]), "emit_ember")
    d.fill(blob([(-0.1, -0.02), (-0.04, 0.1), (0.06, 0.1), (0.1, -0.02), (0.0, -0.1)]), "#FFF1B0")
    for path in ([(-0.27, -0.1), (-0.16, -0.06)], [(0.18, 0.2), (0.24, 0.1)], [(0.12, -0.22), (0.2, -0.16)]):
        d.line(path, w=d.px(5), c="#B32E14")
    d.fill(ellipse(-0.14, 0.17, 0.05, 0.03, rot=40), "#FFE0B0")
    d.glint(0.27, 0.27, 0.06, "#FFF1B0")
    d.glint(-0.3, -0.26, 0.04, "#FFF1B0")


@item("item_gloom")
def item_gloom(d):
    d.glow(0.0, -0.05, 0.48, "#8A4FD8", a=0.35)
    orb = union(circle(0.0, -0.08, 0.27), poly(bez((-0.22, 0.0), (-0.1, 0.25), (0.12, 0.42)) +
                                               bez((0.12, 0.42), (0.06, 0.2), (0.22, 0.02))))
    d.tone(orb, "gloom", sh=0.05, hl=0.025, hlc="gloom_light", line=True)
    d.line(arc_pts(0.0, -0.08, 0.16, 140, 330), w=d.px(7), w1=d.px(2), c="gloom_light")
    d.line(arc_pts(0.02, -0.04, 0.08, 200, 420), w=d.px(5), w1=d.px(1), c="#6B4C8C")
    d.fill(ellipse(-0.12, 0.02, 0.05, 0.03, rot=30), "#7D5FA3")
    d.dot(-0.08, -0.12, 0.035, "emit_gloom_eye")
    d.dot(0.09, -0.12, 0.035, "emit_gloom_eye")
    d.glint(0.28, -0.25, 0.05, "#FFB3F0")
    d.glint(-0.3, 0.2, 0.04, "#FFB3F0")


@item("item_star_shard")
def item_star_shard(d):
    d.glow(0.0, 0.0, 0.5, "emit_star", a=0.35)
    st = star(0.0, -0.02, 0.38, 0.17, 5, rot=100, r=0.04, ri_r=0.02)
    cut = halfplane(0.18, -0.12, -0.9, 0.35)       # broken corner
    s = st & cut
    d.tone(s, "emit_star", sh=0.06, hl=0.03, hlc="#E3DAFF", shc="#8E78E0", line=True)
    d.line([(-0.06, 0.12), (0.0, 0.3)], w=d.px(5), w1=d.px(1), c="white")
    d.fill(star(-0.02, -0.02, 0.1, 0.045, 5, rot=100, r=0.01), "#E3DAFF")
    d.glint(0.3, 0.3, 0.07)
    d.glint(-0.33, -0.3, 0.05)


def box3(d, x0, y0, w, h, depth, col, top=None, side=None, line=True):
    """Front face + top face + right face (3/4 view box)."""
    dx, dy = depth * 0.45, depth * 0.6
    front = rect(x0, y0, x0 + w, y0 + h)
    topf = poly([(x0, y0 + h), (x0 + w, y0 + h), (x0 + w + dx, y0 + h + dy), (x0 + dx, y0 + h + dy)])
    sidef = poly([(x0 + w, y0), (x0 + w + dx, y0 + dy), (x0 + w + dx, y0 + h + dy), (x0 + w, y0 + h)])
    allp = union(front, topf, sidef)
    if line:
        d.band(allp)
    d.fill(front, col)
    d.fill(topf, top or light(col, 1.2))
    d.fill(sidef, side or shade(col, 1.0))
    return front, topf, sidef


@item("item_brick")
def item_brick(d):
    for (x, y) in ((-0.36, -0.32), (-0.04, -0.32), (-0.22, -0.06)):
        f, t, s = box3(d, x, y, 0.32, 0.18, 0.22, "brick")
        d.line([(x + 0.04, y + 0.04), (x + 0.12, y + 0.04)], w=d.px(4), c=shade("brick", 0.8))
        d.dot(x + 0.24, y + 0.12, 0.012, light("brick", 0.8))
    d.fill(ellipse(-0.08, 0.2, 0.05, 0.02, rot=0), light("brick", 2.0))


def ingot(d, col, top, side, shc=None, stamp=None, y=0.0):
    with d.at(0.0, y):
        front = poly([(-0.38, -0.2), (0.32, -0.2), (0.27, 0.02), (-0.33, 0.02)])
        topf = poly([(-0.33, 0.02), (0.27, 0.02), (0.36, 0.17), (-0.2, 0.17)])
        sidef = poly([(0.32, -0.2), (0.42, -0.06), (0.36, 0.17), (0.27, 0.02)])
        d.band(union(front, topf, sidef))
        d.fill(front, col)
        d.fill(topf, top)
        d.fill(sidef, side)
        d.line([(-0.3, 0.06), (-0.22, 0.13)], w=d.px(6), c="white")
        d.line([(-0.34, -0.06), (-0.33, -0.15)], w=d.px(5), c=light(col, 1.0))
        if stamp:
            d.fill(star(0.03, 0.095, 0.06, 0.028, 5, r=0.008, rot=90).scaled(1.0, 0.6, 0.03, 0.095), stamp)


@item("item_iron_ingot")
def item_iron_ingot(d):
    with d.at(0.0, -0.02, 1.08):
        ingot(d, "iron", "#E2E8EE", "#8D97A3")


@item("item_gold_ingot")
def item_gold_ingot(d):
    with d.at(0.0, -0.02, 1.08):
        ingot(d, "gold", "#FFE58A", "gold_dark", stamp="gold_dark")
    d.glint(0.3, 0.22, 0.06)


@item("item_steel")
def item_steel(d):
    with d.at(0.0, -0.02, 1.08):
        ingot(d, "steel", "#A9BBD3", "#56698A")
        d.line([(-0.1, -0.09), (0.12, -0.09)], w=d.px(5), c="#56698A")


@item("item_glass")
def item_glass(d):
    body = roundpoly([(-0.22, -0.38), (0.22, -0.38), (0.24, 0.02), (0.08, 0.14), (0.08, 0.28), (-0.08, 0.28),
                      (-0.08, 0.14), (-0.24, 0.02)], [0.08, 0.08, 0.12, 0.05, 0.0, 0.0, 0.05, 0.12])
    d.tone(body, "glass", sh=0.05, hl=0.0, shc="#8FD3EE", line=True)
    d.fill(body & below(-0.12) & rect(-0.5, -0.5, 0.5, 0.5), "#9FDDF2")
    d.line([(-0.24, -0.12), (0.24, -0.12)], w=d.px(4), c="#7FC4E0")
    d.line([(-0.15, -0.28), (-0.15, 0.0)], w=0.04, c="white", kind="solid")
    d.dot(-0.15, 0.05, 0.022, "white")
    d.line([(0.15, -0.3), (0.16, -0.2)], w=0.02, c="#E8FAFF", kind="solid")
    cork = rrect(-0.075, 0.26, 0.075, 0.38, 0.025)
    d.tone(cork, "plank", sh=0.02, hl=0.0, line=True)
    d.fill(rect(-0.1, 0.235, 0.1, 0.27), "#8FD3EE", line=True)


@item("item_thread")
def item_thread(d):
    pk = "plank"
    d.tone(ellipse(0.0, -0.3, 0.28, 0.08), pk, sh=0.02, hl=0.0, line=True)
    d.fill(rect(-0.28, -0.32, 0.28, -0.3), pk)
    th = rect(-0.22, -0.28, 0.22, 0.24)
    d.tone(th, "cloth_red", sh=0.06, hl=0.03, line=True, ldir=(-1, 0.15))
    for i in range(9):
        y = -0.24 + i * 0.055
        d.line([(-0.2, y), (0.2, y + 0.02)], w=d.px(4), c=shade("cloth_red", 0.7))
    d.tone(ellipse(0.0, 0.26, 0.28, 0.08), pk, sh=0.0, hl=0.0, line=True)
    d.fill(ellipse(0.0, 0.26, 0.2, 0.05), light(pk, 1.0))
    d.fill(ellipse(0.0, 0.26, 0.06, 0.018), "plank_dark")
    d.line(bez((0.2, -0.05), (0.34, -0.1), (0.3, -0.26), (0.4, -0.36)), w=0.028, c="cloth_red", kind="solid")
    d.line([(-0.15, -0.2), (-0.15, 0.15)], w=0.03, c=light("cloth_red", 1.4), kind="solid")


@item("item_gear")
def item_gear(d):
    n = 8
    pts = []
    for i in range(n):
        a = 360.0 * i / n
        for (da, r) in ((-13, 0.39), (13, 0.39), (19, 0.29), (45 - 19, 0.29)):
            pts.append((r * math.cos(math.radians(a + da)), r * math.sin(math.radians(a + da))))
    g = roundpoly(pts, 0.025)
    d.tone(g, "metal", sh=0.06, hl=0.03, line=True)
    d.fill(ring(0.0, 0.0, 0.2, 0.15), shade("metal", 0.6))
    d.fill(circle(0.0, 0.0, 0.1), "metal_dark", line=True)
    d.fill(circle(0.0, 0.0, 0.055), INK)
    d.dot(-0.2, 0.2, 0.025, "white")


@item("item_jam")
def item_jam(d):
    jar = rrect(-0.27, -0.38, 0.27, 0.18, [0.1, 0.1, 0.06, 0.06])
    d.fill(jar, "glass", line=True)
    d.tone(rrect(-0.23, -0.34, 0.23, 0.1, [0.08, 0.08, 0.03, 0.03]), "jam", sh=0.05, hl=0.0, shc="#8E1F45")
    lab = rrect(-0.17, -0.2, 0.17, -0.02, 0.03)
    d.fill(lab, "ceramic", line=True)
    berry(d, 0.0, -0.11, 0.05)
    d.line([(-0.2, -0.3), (-0.2, 0.05)], w=0.035, c="white", kind="solid")
    lid = rrect(-0.3, 0.14, 0.3, 0.28, 0.04)
    d.tone(lid, "cloth_red", sh=0.03, hl=0.0, line=True)
    for i in range(5):
        x0 = -0.27 + i * 0.12
        d.fill(rect(x0, 0.14, x0 + 0.06, 0.28) & lid, "petal_white")
    d.tone(poly([(-0.3, 0.26), (0.3, 0.26), (0.22, 0.36), (-0.22, 0.36)]), "cloth_red", sh=0.0, hl=0.0, line=True)
    d.line([(-0.3, 0.17), (0.3, 0.17)], w=0.025, c="rope", kind="solid")
    d.line(bez((0.2, 0.17), (0.3, 0.1), (0.34, 0.02)), w=0.02, c="rope", kind="solid")


@item("item_stew")
def item_stew(d):
    for x, ph in ((-0.1, 0.0), (0.08, 1.0)):
        pts = [(x + 0.04 * math.sin(t * 3.0 + ph), 0.12 + t * 0.12) for t in [i / 12 for i in range(13)]]
        d.line(pts, w=0.04, w1=0.01, c="white", kind="over")
    bowl = poly(arc_pts(0.0, -0.02, 0.4, 180, 360, ry=0.36))
    d.tone(bowl, "ceramic_blue", sh=0.07, hl=0.03, line=True)
    d.fill(bowl & rect(-1, -0.24, 1, -0.17), "ceramic")
    rim = ellipse(0.0, -0.02, 0.41, 0.12)
    d.fill(rim, "ceramic", line=True)
    d.tone(ellipse(0.0, -0.01, 0.35, 0.09), "stew", sh=0.02, hl=0.0)
    for (x, y, c) in ((-0.15, 0.0, "sunfruit"), (0.1, 0.02, "sunfruit"), (0.0, -0.04, "leaf"), (0.22, -0.02, "leaf"),
                      (-0.05, 0.04, "#E8C38A")):
        d.fill(rrect(x - 0.035, y - 0.022, x + 0.035, y + 0.022, 0.012), c, line=0.6)
    d.fill(ellipse(-0.25, -0.12, 0.05, 0.025), "#9CC7EE")
