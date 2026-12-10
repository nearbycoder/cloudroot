"""Structures: front facade + a sliver of top, pivot at the bottom centre of the base."""
import math
from lib2d import (sprite, circle, ellipse, egg, roundpoly, rrect, rect, poly, union, leaf, leaf_mid, blob,
                   stroke, bez, smooth, arc_pts, above, below, leftof, rightof, halfplane, star,
                   shade, light, mix, sparkle_shape, rng, Shape, ring, sector)
from s_nodes import shard, nugget, berry
from s_items import box3

INK = "outline"


def struct(name):
    return sprite(name, "structures")


# ------------------------------------------------------------------------------------
# helpers
# ------------------------------------------------------------------------------------
def flame_shape(x, y, w, h, lean=0.0):
    pts = arc_pts(x, y + w, w, 180, 360)
    pts += bez((x + w, y + w), (x + w * 1.05, y + w + h * 0.3), (x + lean + w * 0.2, y + h * 0.75), (x + lean, y + h))[1:]
    pts += bez((x + lean, y + h), (x + lean - w * 0.35, y + h * 0.7), (x - w * 1.05, y + w + h * 0.25), (x - w, y + w))[1:-1]
    return poly(pts)


def fire(d, x, y, s=1.0, line=True):
    d.fill(flame_shape(x - 0.11 * s, y, 0.09 * s, 0.3 * s, -0.04 * s), "emit_lava", line=line)
    d.fill(flame_shape(x + 0.12 * s, y, 0.09 * s, 0.32 * s, 0.05 * s), "emit_lava", line=line)
    d.fill(flame_shape(x, y, 0.15 * s, 0.48 * s, 0.02 * s), "emit_fire", line=line)
    d.fill(flame_shape(x, y + 0.01 * s, 0.1 * s, 0.33 * s, 0.03 * s), "emit_ember")
    d.fill(flame_shape(x, y + 0.02 * s, 0.055 * s, 0.18 * s, 0.01 * s), "#FFF1B0")


def blocks(d, region, x0, y0, x1, y1, bw, bh, col, seed, mortar=None, gap=None, rad=None, tones=None):
    """Chunky masonry: mortar fill + rounded blocks clipped to region."""
    gap = d.px(3) if gap is None else gap
    rad = min(bw, bh) * 0.22 if rad is None else rad
    d.fill(region, mortar or shade(col, 1.5))
    R = rng("blk", seed)
    tones = tones or [col, col, light(col, 0.35), shade(col, 0.3)]
    rows = int(math.ceil((y1 - y0) / bh))
    for r in range(rows):
        yb = y0 + r * bh
        x = x0 - (bw * 0.5 if r % 2 else 0.0) - bw * R.uniform(0.0, 0.2)
        while x < x1:
            w = bw * R.uniform(0.75, 1.2)
            blk = rrect(x + gap, yb + gap, x + w - gap, yb + bh - gap, rad) & region
            if not blk.empty():
                c = R.choice(tones)
                d.tone(blk, c, sh=gap * 1.3, hl=gap * 0.9)
            x += w


def stone_ring(d, x0, x1, y, h, col="stone", seed=0, n=None):
    """Row of rounded stones along the ground (front base)."""
    R = rng("ring", seed)
    n = n or max(3, int((x1 - x0) / (h * 1.5)))
    w = (x1 - x0) / n
    for i in range(n):
        cx = x0 + w * (i + 0.5) + R.uniform(-0.02, 0.02)
        hh = h * R.uniform(0.85, 1.1)
        s = egg(cx, y + hh * 0.45, w * 0.56, hh * 0.55, hh * 0.45, p=2.3)
        d.tone(s, R.choice([col, light(col, 0.3), shade(col, 0.2)]), sh=hh * 0.18, hl=hh * 0.08, line=True)


def log_end(d, x, y, r, col="bark"):
    d.tone(circle(x, y, r), col, sh=r * 0.15, hl=0.0, line=True)
    d.fill(circle(x - r * 0.06, y + r * 0.04, r * 0.74), light("plank", 1.3))
    d.line(arc_pts(x - r * 0.06, y + r * 0.04, r * 0.42, 0, 360), w=d.px(2.5), c="plank", closed=True)
    d.dot(x - r * 0.06, y + r * 0.04, r * 0.1, "plank")


def window(d, x, y, w, h, glow=True, frame="plank_dark", arch=False):
    r = [0.02, 0.02, w * 0.5 if arch else 0.02, w * 0.5 if arch else 0.02]
    fr = rrect(x - w / 2 - 0.035, y - h / 2 - 0.035, x + w / 2 + 0.035, y + h / 2 + 0.035,
               [v + 0.03 for v in r])
    d.fill(fr, frame, line=True)
    gl = rrect(x - w / 2, y - h / 2, x + w / 2, y + h / 2, r)
    d.fill(gl, "glow_warm" if glow else "#5A6E8C")
    d.fill(gl & below(y - h * 0.15), "emit_ember" if glow else "#4A5A78")
    d.line([(x, y - h / 2), (x, y + h / 2)], w=d.px(3), c=frame)
    d.line([(x - w / 2, y), (x + w / 2, y)], w=d.px(3), c=frame)
    d.fill(gl & poly([(x - w / 2, y + h * 0.1), (x - w * 0.1, y + h / 2 + 0.01), (x - w / 2, y + h / 2 + 0.01)]),
           "#FFF6D0")


def coin(d, x, y, r, line=True):
    d.tone(circle(x, y, r), "gold", sh=r * 0.18, hl=r * 0.08, shc="gold_dark", line=line)
    d.line(arc_pts(x, y, r * 0.72, 0, 360), w=max(d.px(3), r * 0.08), c="gold_dark", closed=True)
    d.fill(star(x, y, r * 0.42, r * 0.19, 5, r=r * 0.04), "gold_dark")
    d.fill(star(x - r * 0.03, y + r * 0.03, r * 0.36, r * 0.16, 5, r=r * 0.04), "#FFE58A")
    d.dot(x - r * 0.5, y + r * 0.45, r * 0.12, "white")


# ------------------------------------------------------------------------------------
# kiln
# ------------------------------------------------------------------------------------
@struct("kiln")
def kiln(d):
    # firewood pile (left)
    for (x, y, r) in ((-0.86, 0.11, 0.1), (-0.66, 0.11, 0.1), (-0.76, 0.28, 0.1)):
        log_end(d, x, y, r)
    # chimney behind dome
    ch = rrect(0.16, 1.0, 0.42, 1.78, 0.03)
    blocks(d, ch, 0.16, 1.0, 0.42, 1.78, 0.13, 0.1, "brick", 3, gap=d.px(2.5))
    d.band(ch)
    rim = rrect(0.12, 1.74, 0.46, 1.88, 0.04)
    d.tone(rim, "brick", sh=0.03, hl=0.015, line=True)
    d.fill(rrect(0.19, 1.83, 0.39, 1.88, 0.02), "#3A2228")
    # dome
    dome = egg(0.0, 0.12, 0.76, 1.12, 0.12, p=2.15) & above(0.08)
    d.tone(dome, "clay", sh=0.13, hl=0.05, shc="clay_dark", line=True)
    for i, yy in enumerate((0.42, 0.72, 0.98)):
        rx = 0.76 * math.sqrt(max(0.0, 1 - ((yy - 0.12) / 1.12) ** 2.15))
        d.line(bez((-rx + 0.02, yy), (0.0, yy - 0.07), (rx - 0.02, yy)), w=d.px(4), c="clay_dark")
    d.fill(ellipse(-0.36, 0.95, 0.1, 0.05, rot=35), light("clay", 1.4))
    # mouth with stone arch
    arch_o = rrect(-0.36, 0.08, 0.36, 0.76, [0, 0, 0.36, 0.36])
    blocks(d, arch_o, -0.36, 0.08, 0.36, 0.76, 0.14, 0.12, "stone", 5, gap=d.px(2.5))
    d.band(arch_o)
    mouth = rrect(-0.24, 0.12, 0.24, 0.62, [0, 0, 0.24, 0.24])
    d.fill(mouth, "#4A2620", line=True)
    d.fill(mouth & ellipse(0.0, 0.12, 0.3, 0.32), "#8E2E1A")
    fire(d, 0.0, 0.13, 0.85, line=False)
    d.glow(0.0, 0.3, 0.42, "emit_fire", a=0.35, kind="over")
    # base stones
    stone_ring(d, -0.82, 0.86, 0.0, 0.14, "stone", seed=2, n=9)
    # loose bricks (right)
    with d.at(0.66, 0.02):
        box3(d, 0.0, 0.0, 0.2, 0.1, 0.1, "brick")
        box3(d, 0.05, 0.1, 0.2, 0.1, 0.1, "brick")


# ------------------------------------------------------------------------------------
# mint
# ------------------------------------------------------------------------------------
@struct("mint")
def mint(d):
    # screw press (right, behind)
    px_ = 0.82
    d.tone(rrect(px_ - 0.12, 0.0, px_ + 0.12, 0.36, 0.04), "stone_dark", sh=0.03, hl=0.0, line=True)
    d.fill(rect(px_ - 0.025, 0.36, px_ + 0.025, 0.9), "metal", line=True)
    for y in (0.45, 0.55, 0.65, 0.75):
        d.line([(px_ - 0.03, y), (px_ + 0.03, y + 0.03)], w=d.px(3), c="metal_dark")
    d.fill(ellipse(px_, 0.92, 0.16, 0.045), "metal_dark", line=True)
    d.fill(ellipse(px_, 0.935, 0.12, 0.03), "metal")
    d.fill(rrect(px_ - 0.1, 0.3, px_ + 0.1, 0.38, 0.02), "gold", line=True)
    # foundation + walls
    d.tone(rrect(-0.78, 0.0, 0.78, 0.13, 0.03), "stone_dark", sh=0.03, hl=0.0, line=True)
    wall = rect(-0.66, 0.12, 0.66, 0.98)
    blocks(d, wall, -0.66, 0.12, 0.66, 0.98, 0.22, 0.14, "stone", 11)
    d.band(wall)
    # roof shadow on wall
    d.fill(wall & above(0.88), shade("stone", 1.6))
    # roof (front gable) with tiles
    outer = roundpoly([(-0.92, 0.84), (0.0, 1.86), (0.92, 0.84), (0.8, 0.76), (0.0, 1.66), (-0.8, 0.76)], 0.04)
    gable = poly([(-0.66, 0.9), (0.0, 1.62), (0.66, 0.9)])
    d.fill(gable, "stone", line=True)
    d.fill(gable & below(0.98), shade("stone", 1.6))
    coin(d, 0.0, 1.2, 0.2)
    rc = "ceramic_blue"
    d.tone(outer, rc, sh=0.05, hl=0.025, line=True)
    for t in (0.25, 0.5, 0.75):
        for sgn in (-1, 1):
            x0, y0 = sgn * (0.86 - 0.86 * t), 0.8 + 0.96 * t
            d.line([(x0 - sgn * 0.04, y0 - 0.07), (x0 + sgn * 0.08, y0 - 0.02)], w=d.px(3), c=shade(rc, 1.2))
    d.tone(circle(0.0, 1.84, 0.06), "gold", sh=0.015, hl=0.008, shc="gold_dark", line=True)
    # door + windows
    door = rrect(-0.18, 0.12, 0.18, 0.66, [0, 0, 0.18, 0.18])
    d.fill(rrect(-0.22, 0.12, 0.22, 0.7, [0, 0, 0.22, 0.22]), "stone_dark", line=True)
    d.tone(door, "plank", sh=0.03, hl=0.0, line=True)
    for x in (-0.06, 0.06):
        d.line([(x, 0.14), (x, 0.6)], w=d.px(3), c="plank_dark")
    d.dot(0.11, 0.36, 0.022, "gold")
    window(d, -0.44, 0.56, 0.2, 0.2)
    window(d, 0.44, 0.56, 0.2, 0.2)
    # coins pile (left)
    for (x, y) in ((-0.82, 0.03), (-0.72, 0.03), (-0.77, 0.08), (-0.62, 0.03)):
        d.tone(ellipse(x, y + 0.02, 0.07, 0.03), "gold", sh=0.012, hl=0.0, shc="gold_dark", line=True)
    d.glint(-0.82, 0.24, 0.05)


# ------------------------------------------------------------------------------------
# workbench
# ------------------------------------------------------------------------------------
@struct("workbench")
def workbench(d):
    pk, pkd = "plank", "plank_dark"
    # back board with hanging tools
    board = rrect(-0.78, 0.7, 0.62, 1.5, 0.03)
    d.tone(board, shade(pk, 0.4), sh=0.0, hl=0.0, line=True)
    for x in (-0.43, -0.08, 0.27):
        d.line([(x, 0.74), (x, 1.46)], w=d.px(3), c=pkd)
    for x in (-0.7, 0.54):
        d.dot(x, 1.42, 0.02, "metal_dark")
    # saw
    with d.at(-0.55, 1.36, rot=-8):
        blade = poly([(-0.02, 0.0), (0.42, -0.02), (0.42, -0.14), (0.0, -0.2)])
        d.tone(blade, "iron", sh=0.02, hl=0.0, line=True)
        for i in range(10):
            x = 0.02 + i * 0.04
            d.fill(poly([(x, -0.185 + i * 0.002), (x + 0.04, -0.19 + i * 0.002), (x + 0.02, -0.225)]), "iron", line=0.6)
        d.tone(rrect(-0.16, -0.17, 0.02, 0.02, 0.05), "cloth_red", sh=0.02, hl=0.0, line=True)
        d.fill(rrect(-0.12, -0.12, -0.04, -0.03, 0.02), INK)
    # wrench
    with d.at(0.12, 1.08, rot=20):
        d.fill(rrect(-0.025, 0.0, 0.025, 0.3, 0.02), "metal", line=True)
        d.fill(ring(0.0, 0.33, 0.07, 0.035, -60, 240), "metal", line=True)
    # tabletop (sliver of top + front edge)
    top = poly([(-0.92, 0.82), (0.92, 0.82), (0.84, 0.95), (-0.84, 0.95)])
    d.fill(top, light(pk, 1.0), line=True)
    for x in (-0.5, 0.0, 0.5):
        d.line([(x, 0.84), (x * 0.95, 0.93)], w=d.px(2.5), c=pk)
    front = rect(-0.94, 0.68, 0.94, 0.84)
    d.tone(front, pk, sh=0.03, hl=0.0, line=True)
    # legs + shelf
    for x in (-0.82, 0.82):
        d.tone(rect(x - 0.07, 0.0, x + 0.07, 0.68), pk, sh=0.03, hl=0.0, line=True, ldir=(-1, 0.1))
    shelf = rect(-0.75, 0.2, 0.75, 0.3)
    d.tone(shelf, shade(pk, 0.4), sh=0.02, hl=0.0, line=True)
    # stuff on the shelf
    box3(d, -0.6, 0.3, 0.26, 0.16, 0.1, "plank_dark")
    log_end(d, 0.3, 0.38, 0.08)
    log_end(d, 0.46, 0.38, 0.08)
    # vice (right end)
    vx = 0.68
    d.tone(rrect(vx - 0.12, 0.95, vx + 0.12, 1.1, 0.02), "metal", sh=0.02, hl=0.01, line=True)
    d.tone(rrect(vx - 0.08, 1.1, vx + 0.08, 1.2, 0.02), "metal_dark", sh=0.015, hl=0.0, line=True)
    d.fill(rect(vx + 0.12, 1.0, vx + 0.24, 1.03), "metal_dark", line=True)
    d.dot(vx + 0.25, 1.015, 0.03, "metal", kind="solid")
    # hammer on top
    with d.at(-0.25, 0.99, rot=-12):
        d.fill(rrect(-0.28, -0.025, 0.1, 0.025, 0.02), "bark", line=True)
        d.tone(rrect(0.08, -0.07, 0.2, 0.07, 0.02), "metal", sh=0.02, hl=0.0, line=True)
    # plank + nails
    d.tone(rrect(-0.78, 0.95, -0.42, 1.0, 0.01), light(pk, 0.6), sh=0.0, hl=0.0, line=True)
    for x in (0.12, 0.2, 0.28):
        d.fill(rect(x - 0.008, 0.95, x + 0.008, 1.02), "metal_dark")
        d.fill(rect(x - 0.02, 1.01, x + 0.02, 1.025), "metal_dark")


# ------------------------------------------------------------------------------------
# cookpot
# ------------------------------------------------------------------------------------
@struct("cookpot")
def cookpot(d):
    # back stones, logs, fire
    stone_ring(d, -0.7, 0.7, 0.12, 0.14, "rock", seed=5, n=6)
    for (a, b) in (((-0.46, 0.06), (0.32, 0.22)), ((0.46, 0.06), (-0.32, 0.22))):
        d.fill(stroke([a, b], 0.1), "bark", line=True)
        d.dot(a[0], a[1], 0.035, light("plank", 1.2))
    fire(d, -0.2, 0.1, 0.8)
    fire(d, 0.22, 0.1, 0.75)
    fire(d, 0.0, 0.08, 1.05)
    # pot
    pc = "#4D5566"
    py = 0.1
    body = egg(0.0, 0.72 + py, 0.62, 0.2, 0.46, p=2.3) & below(0.92 + py)
    for sgn in (-1, 1):
        d.fill(ring(sgn * 0.62, 0.75 + py, 0.1, 0.055, 90 if sgn > 0 else 90, -90 if sgn > 0 else 270), "metal_dark",
               line=True)
    d.tone(body, pc, sh=0.1, hl=0.04, hlc="#6B7588", shc="#353B4C", line=True)
    d.fill(ellipse(-0.36, 0.62 + py, 0.05, 0.12, rot=-15), "#7E889B")
    rim = ellipse(0.0, 0.92 + py, 0.66, 0.14)
    d.tone(rim, pc, sh=0.02, hl=0.0, line=True)
    stew = ellipse(0.0, 0.93 + py, 0.56, 0.1)
    d.tone(stew, "stew", sh=0.025, hl=0.0, shc=shade("stew", 1.0))
    for (x, y, c) in ((-0.25, 0.93, "sunfruit"), (0.12, 0.95, "leaf"), (0.3, 0.91, "sunfruit"), (-0.05, 0.9, "#E8C38A")):
        d.fill(rrect(x - 0.045, y + py - 0.025, x + 0.045, y + py + 0.025, 0.015), c, line=0.7)
    for (x, y, r) in ((-0.1, 0.97, 0.025), (0.2, 0.97, 0.018)):
        d.fill(ring(x, y + py, r, r * 0.55), light("stew", 1.2))
    # ladle
    d.fill(stroke([(0.18, 0.92 + py), (0.52, 1.42 + py)], 0.05), "plank", line=True)
    # steam
    for x, ph in ((-0.28, 0.0), (-0.02, 1.2), (0.24, 2.0)):
        pts = [(x + 0.04 * math.sin(t * 5.0 + ph), 1.08 + py + t * 0.3) for t in [i / 14 for i in range(15)]]
        d.line(pts, w=0.05, w1=0.01, c="white", kind="over")
    # front stones (gap in the middle shows the fire)
    stone_ring(d, -0.88, -0.3, 0.0, 0.16, "rock_light", seed=4, n=3)
    stone_ring(d, 0.3, 0.88, 0.0, 0.16, "rock_light", seed=6, n=3)


# ------------------------------------------------------------------------------------
# loom
# ------------------------------------------------------------------------------------
@struct("loom")
def loom(d):
    pk, pkd = "plank", "plank_dark"
    # posts
    for x in (-0.82, 0.82):
        d.tone(rect(x - 0.06, 0.0, x + 0.06, 1.62), pk, sh=0.03, hl=0.0, line=True, ldir=(-1, 0.1))
        d.tone(circle(x, 1.66, 0.075), pk, sh=0.02, hl=0.0, line=True)
    for (y0, y1) in ((1.42, 1.54), (0.36, 0.46)):
        d.tone(rect(-0.82, y0, 0.82, y1), pk, sh=0.025, hl=0.0, line=True)
    # warp threads over a pale backing (open threads would merge into outline)
    d.fill(rect(-0.76, 0.46, 0.76, 1.42), "#F3EBDD", line=True)
    d.fill(rect(-0.76, 1.32, 0.76, 1.42), "#E2D6C2")
    for i in range(15):
        x = -0.68 + i * (1.36 / 14)
        d.line([(x, 0.46), (x, 1.42)], w=d.px(3), c="#C9B79A", kind="solid")
    # woven cloth (stripes)
    cloth = rect(-0.72, 0.46, 0.72, 1.0)
    d.band(cloth)
    stripes = ["cloth_blue", "cloth_yellow", "cloth_red", "petal_white", "cloth_blue", "cloth_yellow", "cloth_red"]
    for i, c in enumerate(stripes):
        y0 = 0.46 + i * (0.54 / len(stripes))
        d.fill(rect(-0.72, y0, 0.72, y0 + 0.54 / len(stripes) + 0.002), c)
    # heddle bar + shuttle
    d.tone(rect(-0.8, 1.06, 0.8, 1.13), pkd, sh=0.015, hl=0.0, line=True)
    with d.at(0.15, 1.0):
        d.tone(poly([(-0.26, 0.0), (-0.12, 0.05), (0.12, 0.05), (0.26, 0.0), (0.12, -0.05), (-0.12, -0.05)]),
               "plank_dark", sh=0.012, hl=0.0, line=True)
        d.fill(rect(-0.06, -0.02, 0.06, 0.02), "cloth_red")
    # cloth roll at the bottom
    roll = rrect(-0.74, 0.2, 0.74, 0.36, 0.08)
    d.tone(roll, "cloth_red", sh=0.03, hl=0.015, line=True)
    for x in (-0.5, -0.2, 0.1, 0.4):
        d.line([(x, 0.22), (x + 0.04, 0.34)], w=d.px(3), c=shade("cloth_red", 0.8))
    # spools on the ground
    for (x, c) in ((-0.96, "cloth_blue"), (0.96, "cloth_yellow")):
        d.tone(rrect(x - 0.06, 0.0, x + 0.06, 0.04, 0.01), pk, sh=0.0, hl=0.0, line=True)
        d.tone(rect(x - 0.045, 0.04, x + 0.045, 0.16), c, sh=0.015, hl=0.0, line=True)
        d.tone(rrect(x - 0.06, 0.16, x + 0.06, 0.2, 0.01), pk, sh=0.0, hl=0.0, line=True)


# ------------------------------------------------------------------------------------
# market
# ------------------------------------------------------------------------------------
@struct("market")
def market(d):
    pk, pkd = "plank", "plank_dark"
    for x in (-0.86, 0.86):
        d.tone(rect(x - 0.05, 0.0, x + 0.05, 1.7), pk, sh=0.025, hl=0.0, line=True, ldir=(-1, 0.1))
    # counter
    counter = rect(-0.8, 0.0, 0.8, 0.72)
    d.tone(counter, pk, sh=0.04, hl=0.0, line=True)
    for x in (-0.4, 0.0, 0.4):
        d.line([(x, 0.03), (x, 0.66)], w=d.px(3), c=pkd)
    top = poly([(-0.9, 0.7), (0.9, 0.7), (0.84, 0.82), (-0.84, 0.82)])
    d.fill(top, light(pk, 0.9), line=True)
    d.tone(rect(-0.92, 0.64, 0.92, 0.72), pkd, sh=0.0, hl=0.0, line=True)
    # sign
    sg = rrect(-0.24, 0.24, 0.24, 0.52, 0.04)
    d.tone(sg, "cloth", sh=0.02, hl=0.0, line=True)
    coin(d, 0.0, 0.38, 0.09)
    # crates with goods
    for (x, goods) in ((-0.5, "berry"), (0.0, "sunfruit"), (0.48, "item")):
        box3(d, x - 0.2, 0.8, 0.38, 0.18, 0.08, pkd)
        d.line([(x - 0.2, 0.89), (x + 0.18, 0.89)], w=d.px(3), c=shade(pkd, 0.8))
        if goods == "berry":
            for (dx_, dy_) in ((-0.1, 1.03), (0.0, 1.05), (0.1, 1.03), (-0.05, 1.1), (0.05, 1.1)):
                berry(d, x + dx_, dy_, 0.05)
        elif goods == "sunfruit":
            for (dx_, dy_) in ((-0.09, 1.04), (0.09, 1.04), (0.0, 1.12)):
                d.tone(circle(x + dx_, dy_, 0.075), "sunfruit", sh=0.02, hl=0.0, line=True)
                d.dot(x + dx_ - 0.025, dy_ + 0.025, 0.012, "white")
        else:
            for (dx_, dy_) in ((-0.1, 1.04), (0.1, 1.04), (0.0, 1.1)):
                d.tone(egg(x + dx_, dy_, 0.07, 0.07, 0.05), "#8EC9F0", sh=0.02, hl=0.0, line=True)
    # canopy: sliver of top + striped scalloped valance
    roof = poly([(-1.02, 1.72), (1.02, 1.72), (0.86, 2.18), (-0.86, 2.18)])
    d.band(roof)
    n = 8
    for i in range(n):
        xa, xb = -1.02 + i * 2.04 / n, -1.02 + (i + 1) * 2.04 / n
        xa2, xb2 = -0.86 + i * 1.72 / n, -0.86 + (i + 1) * 1.72 / n
        c = "cloth_red" if i % 2 == 0 else "petal_white"
        d.fill(poly([(xa, 1.72), (xb, 1.72), (xb2, 2.18), (xa2, 2.18)]), c)
    d.fill(roof & above(2.08), "#FFFFFF", a=0.18)
    val = []
    for i in range(n):
        xa = -1.02 + i * 2.04 / n
        val.append(rect(xa, 1.6, xa + 2.04 / n, 1.74) | circle(xa + 1.02 / n, 1.6, 1.02 / n))
    d.band(union(*val))
    for i, v in enumerate(val):
        c = "cloth_red" if i % 2 == 0 else "petal_white"
        d.tone(v, c, sh=0.03, hl=0.0)


# ------------------------------------------------------------------------------------
# lantern (1x1 footprint)
# ------------------------------------------------------------------------------------
@struct("lantern")
def lantern(d):
    with d.at(0.12, 0.0):   # post centred on the tile / pivot
        d.glow(0.12, 1.05, 0.5, "glow_warm", a=0.45)
        d.tone(egg(-0.12, 0.03, 0.17, 0.08, 0.03), "rock_light", sh=0.03, hl=0.0, line=True)
        post = rect(-0.17, 0.0, -0.07, 1.42)
        d.tone(post, "bark", sh=0.03, hl=0.0, line=True, ldir=(-1, 0.1))
        arm = stroke(bez((-0.12, 1.36), (-0.1, 1.48), (0.06, 1.5), (0.18, 1.44)), 0.06)
        d.fill(arm, "bark", line=True)
        d.tone(circle(-0.12, 1.45, 0.06), "bark", sh=0.015, hl=0.0, line=True)
        d.line([(0.15, 1.44), (0.15, 1.3)], w=d.px(3), c="metal_dark", kind="solid")
        # lantern body
        cx, cy = 0.15, 1.08
        d.tone(poly([(cx - 0.1, cy + 0.17), (cx + 0.1, cy + 0.17), (cx + 0.05, cy + 0.24), (cx - 0.05, cy + 0.24)]),
               "metal_dark", sh=0.015, hl=0.0, line=True)
        glass = rrect(cx - 0.09, cy - 0.15, cx + 0.09, cy + 0.17, 0.03)
        d.fill(glass, "metal_dark", line=True)
        d.fill(rrect(cx - 0.065, cy - 0.12, cx + 0.065, cy + 0.14, 0.02), "glow_warm")
        d.fill(flame_shape(cx, cy - 0.1, 0.035, 0.15), "emit_ember")
        d.fill(flame_shape(cx, cy - 0.09, 0.02, 0.09), "#FFF6D0")
        d.line([(cx, cy - 0.12), (cx, cy + 0.14)], w=d.px(3), c="metal_dark")
        d.tone(rrect(cx - 0.11, cy - 0.2, cx + 0.11, cy - 0.14, 0.02), "metal_dark", sh=0.0, hl=0.0, line=True)
        d.dot(cx - 0.045, cy + 0.09, 0.015, "white")


# ------------------------------------------------------------------------------------
# drone hut
# ------------------------------------------------------------------------------------
@struct("drone_hut")
def drone_hut(d):
    straw = "#E6C56E"
    # landing pad on a post (left)
    d.tone(rect(-0.74, 0.0, -0.66, 0.5), "plank", sh=0.02, hl=0.0, line=True)
    pad = ellipse(-0.7, 0.52, 0.28, 0.1)
    d.tone(ellipse(-0.7, 0.5, 0.28, 0.1) | rect(-0.98, 0.44, -0.42, 0.52), "metal_dark", sh=0.0, hl=0.0, line=True)
    d.fill(pad, "metal", line=True)
    d.fill(ring(-0.7, 0.52, 0.19, 0.15, ry_scale=0.35), "emit_wisp")
    d.fill(rect(-0.73, 0.49, -0.67, 0.55), "emit_wisp")
    # antenna
    d.line([(0.25, 1.4), (0.32, 1.9)], w=0.03, c="metal_dark", kind="solid")
    d.tone(circle(0.325, 1.92, 0.05), "berry", sh=0.012, hl=0.0, line=True)
    d.dot(0.31, 1.935, 0.012, "white")
    # hive body
    body = egg(0.05, 0.12, 0.72, 1.35, 0.12, p=2.0) & above(0.06)
    d.tone(body, straw, sh=0.12, hl=0.05, line=True)
    for i in range(6):
        yy = 0.26 + i * 0.2
        rx = 0.72 * math.sqrt(max(0.0, 1 - ((yy - 0.12) / 1.35) ** 2))
        d.line(bez((0.05 - rx + 0.02, yy), (0.05, yy - 0.08), (0.05 + rx - 0.02, yy)), w=d.px(4), c=shade(straw, 0.9))
    # sprout on top
    with d.at(0.05, 1.42, 0.9):
        d.line(bez((0.0, 0.0), (0.0, 0.06), (0.01, 0.12)), w=0.04, c=shade("sprig_leaf", 0.9), kind="solid")
        d.tone(leaf((0.0, 0.1), (-0.16, 0.2), 0.11, 0.2), "sprig_leaf", sh=0.02, hl=0.0, line=True)
        d.tone(leaf((0.01, 0.1), (0.17, 0.24), 0.13, -0.2), "sprig_leaf", sh=0.02, hl=0.0, line=True)
    # round door + porch
    d.tone(rrect(-0.28, 0.0, 0.38, 0.08, 0.03), "plank", sh=0.02, hl=0.0, line=True)
    d.fill(rrect(-0.22, 0.08, 0.32, 0.66, [0, 0, 0.27, 0.27]), shade("plank", 0.5), line=True)
    d.fill(rrect(-0.15, 0.08, 0.25, 0.58, [0, 0, 0.2, 0.2]), "#3B2A36")
    d.fill(rrect(-0.15, 0.08, 0.25, 0.58, [0, 0, 0.2, 0.2]) & rightof(0.12), "#2E2030")
    # little window glow + flag
    d.fill(circle(0.42, 0.9, 0.08), "plank_dark", line=True)
    d.fill(circle(0.42, 0.9, 0.055), "glow_warm")
    d.line([(-0.42, 0.7), (-0.42, 1.08)], w=0.025, c="plank_dark", kind="solid")
    d.fill(poly([(-0.42, 1.08), (-0.2, 1.02), (-0.42, 0.95)]), "cloth_yellow", line=True)


# ------------------------------------------------------------------------------------
# vault
# ------------------------------------------------------------------------------------
@struct("vault")
def vault(d):
    st = "stone"
    front = rect(-0.82, 0.0, 0.82, 1.32)
    topf = poly([(-0.82, 1.32), (0.82, 1.32), (0.7, 1.6), (-0.7, 1.6)])
    d.band(union(front, topf))
    blocks(d, front, -0.82, 0.0, 0.82, 1.32, 0.3, 0.22, st, 21)
    d.fill(topf, light(st, 0.9))
    d.fill(topf & poly([(-0.7, 1.6), (-0.82, 1.32), (-0.3, 1.32), (-0.3, 1.6)]), light(st, 1.4))
    d.line([(-0.82, 1.32), (0.82, 1.32)], w=d.px(3), c=shade(st, 1.3))
    # metal bands
    for y in (0.12, 1.18):
        d.tone(rect(-0.84, y - 0.05, 0.84, y + 0.05), "metal", sh=0.02, hl=0.01, line=True)
        for x in (-0.6, -0.3, 0.3, 0.6):
            d.dot(x, y, 0.018, "metal_dark")
    # gold corners
    for (x, y) in ((-0.82, 0.0), (0.82, 0.0), (-0.82, 1.32), (0.82, 1.32), (-0.7, 1.6), (0.7, 1.6)):
        d.tone(rrect(x - 0.08, y - 0.06, x + 0.08, y + 0.08, 0.025), "gold", sh=0.02, hl=0.01, shc="gold_dark", line=True)
    # round door
    cx, cy = 0.0, 0.66
    d.tone(circle(cx, cy, 0.44), "gold", sh=0.06, hl=0.03, shc="gold_dark", line=True)
    d.tone(circle(cx, cy, 0.34), "steel", sh=0.05, hl=0.02, line=True)
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        d.dot(cx + 0.39 * math.cos(a), cy + 0.39 * math.sin(a), 0.02, "gold_dark")
    for k in range(3):
        a = math.radians(90 + 120 * k)
        d.line([(cx, cy), (cx + 0.22 * math.cos(a), cy + 0.22 * math.sin(a))], w=0.04, c="metal_dark", kind="solid")
        d.tone(circle(cx + 0.22 * math.cos(a), cy + 0.22 * math.sin(a), 0.04), "gold", sh=0.01, hl=0.0,
               shc="gold_dark", line=True)
    d.tone(circle(cx, cy, 0.08), "gold", sh=0.02, hl=0.01, shc="gold_dark", line=True)
    d.dot(cx - 0.2, cy + 0.2, 0.025, "white")
    # coins at the base
    for (x, y) in ((0.62, 0.02), (0.74, 0.02), (0.68, 0.07)):
        d.tone(ellipse(x, y + 0.02, 0.07, 0.03), "gold", sh=0.012, hl=0.0, shc="gold_dark", line=True)
    d.glint(0.5, 1.45, 0.06)


# ------------------------------------------------------------------------------------
# star shrine
# ------------------------------------------------------------------------------------
STAR_L = "#E3DAFF"
STAR_D = "#8E78E0"


def plinth(d, cx, y, rx, h, ry, col="stone"):
    """Round stone tier: front band + top ellipse."""
    s = rect(cx - rx, y, cx + rx, y + h) | ellipse(cx, y, rx, ry)
    d.tone(s, col, sh=0.05, hl=0.0, line=True)
    top = ellipse(cx, y + h, rx, ry)
    d.tone(top, light(col, 0.9), sh=0.0, hl=0.02, line=True)
    return top


@struct("star_shrine")
def star_shrine(d):
    d.glow(0.0, 1.92, 0.62, "emit_star", a=0.45)
    plinth(d, 0.0, 0.1, 0.92, 0.14, 0.2, "stone_dark")
    plinth(d, 0.0, 0.3, 0.7, 0.14, 0.16, "stone")
    # side pillars with orbs
    for x in (-0.78, 0.78):
        p = rrect(x - 0.07, 0.12, x + 0.07, 0.72, 0.02)
        d.tone(p, "stone", sh=0.03, hl=0.0, line=True, ldir=(-1, 0.1))
        d.tone(rrect(x - 0.1, 0.7, x + 0.1, 0.78, 0.02), "stone_dark", sh=0.0, hl=0.0, line=True)
        d.tone(circle(x, 0.86, 0.085), "emit_star", sh=0.025, hl=0.012, hlc=STAR_L, shc=STAR_D, line=True)
        d.dot(x - 0.03, 0.89, 0.018, "white")
    # pedestal
    col = roundpoly([(-0.2, 0.42), (0.2, 0.42), (0.13, 1.08), (-0.13, 1.08)], 0.03)
    d.tone(col, "stone", sh=0.05, hl=0.02, line=True, ldir=(-1, 0.2))
    for y in (0.6, 0.85):
        d.line([(-0.18, y), (0.18, y)], w=d.px(3), c="stone_dark")
    bowl = poly(arc_pts(0.0, 1.22, 0.34, 180, 360, ry=0.18))
    d.tone(bowl | rect(-0.34, 1.2, 0.34, 1.23), "stone", sh=0.04, hl=0.0, line=True)
    d.tone(ellipse(0.0, 1.22, 0.34, 0.08), light("stone", 0.8), sh=0.0, hl=0.0, line=True)
    d.fill(ellipse(0.0, 1.225, 0.26, 0.05), "emit_star")
    d.fill(ellipse(-0.04, 1.235, 0.14, 0.025), STAR_L)
    # floating star
    with d.at(0.0, 1.88, rot=-8):
        s = star(0.0, 0.0, 0.36, 0.17, 5, r=0.05, ri_r=0.03)
        d.tone(s, "emit_star", sh=0.06, hl=0.03, hlc=STAR_L, shc=STAR_D, line=True)
        d.fill(star(-0.02, 0.02, 0.12, 0.055, 5, r=0.015), STAR_L)
        d.dot(-0.12, 0.13, 0.025, "white")
    d.glint(-0.45, 2.15, 0.07)
    d.glint(0.46, 1.62, 0.05)
    d.glint(0.4, 2.3, 0.04, STAR_L)


# ------------------------------------------------------------------------------------
# beacon
# ------------------------------------------------------------------------------------
@struct("beacon")
def beacon(d):
    BC = "emit_beacon"
    BL, BD = "#E6FEFF", "#4FCFE0"
    d.glow(0.0, 2.9, 0.72, BC, a=0.5)
    # base tiers
    plinth(d, 0.0, 0.08, 1.02, 0.16, 0.22, "stone_dark")
    plinth(d, 0.0, 0.3, 0.82, 0.16, 0.18, "stone")
    # crystals around the base
    for (x, h, t) in ((-0.88, 0.32, 14), (0.9, 0.3, -14), (-0.6, 0.22, 6), (0.62, 0.24, -8)):
        shard(d, x, 0.06, h, 0.06, t, BL, BC, BD)
    # tower
    tw = roundpoly([(-0.5, 0.44), (0.5, 0.44), (0.32, 2.3), (-0.32, 2.3)], 0.03)
    blocks(d, tw, -0.6, 0.44, 0.6, 2.3, 0.26, 0.2, "stone", 31)
    d.band(tw)
    d.fill(tw & poly([(0.18, 0.44), (0.6, 0.44), (0.6, 2.3), (0.12, 2.3)]), shade("stone", 0.8), a=0.55)
    # gold bands
    for (y, hw) in ((0.92, 0.46), (1.6, 0.39), (2.24, 0.35)):
        d.tone(rrect(-hw, y - 0.05, hw, y + 0.05, 0.02), "gold", sh=0.02, hl=0.01, shc="gold_dark", line=True)
    # glowing slits
    for (x, y) in ((0.0, 0.68), (0.0, 1.27), (-0.22, 1.27), (0.22, 1.27), (0.0, 1.92)):
        d.fill(rrect(x - 0.045, y - 0.13, x + 0.045, y + 0.13, 0.045), "#2E5560", line=True)
        d.fill(rrect(x - 0.03, y - 0.11, x + 0.03, y + 0.11, 0.03), BC)
    # crown
    crown = roundpoly([(-0.5, 2.28), (0.5, 2.28), (0.42, 2.46), (-0.42, 2.46)], 0.03)
    d.tone(crown, "gold", sh=0.04, hl=0.02, shc="gold_dark", line=True)
    for sgn in (-1, 1):
        prong = stroke(bez((sgn * 0.38, 2.44), (sgn * 0.52, 2.7), (sgn * 0.4, 2.95), (sgn * 0.24, 3.12)), 0.09, 0.05)
        d.tone(prong, "gold", sh=0.02, hl=0.0, shc="gold_dark", line=True)
    # crystal heart
    with d.at(0.0, 2.42):
        heart = roundpoly([(0.0, 0.0), (0.3, 0.42), (0.0, 0.98), (-0.3, 0.42)], [0.04, 0.05, 0.04, 0.05])
        d.fill(heart, BD, line=True)
        d.fill(heart & poly([(0.0, -0.1), (-0.5, 0.42), (0.0, 1.1), (0.02, 1.1), (0.02, -0.1)]), BC)
        d.fill(heart & poly([(-0.5, 0.42), (0.0, 1.1), (0.0, 0.58)]), BL)
        d.fill(heart & poly([(0.0, 0.58), (0.5, 0.42), (0.0, 1.1)]), "#B8FBFF")
        d.line([(-0.16, 0.42), (-0.06, 0.74)], w=0.035, c="white", kind="solid")
    for sgn in (-1, 1):
        d.tone(circle(sgn * 0.4, 2.46, 0.06), "gold", sh=0.015, hl=0.0, shc="gold_dark", line=True)
    d.glint(-0.56, 3.1, 0.09)
    d.glint(0.6, 2.72, 0.07)
    d.glint(0.36, 3.32, 0.05, BL)
