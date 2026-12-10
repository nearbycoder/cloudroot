"""Style C - "Risograph / screen-print".

Four inks only (fluorescent pink, teal, yellow, federal blue) printed on off-white stock.
Every colour is an overprint (yellow+teal = green, pink+yellow = vermilion, blue+pink = plum);
tones below 100% become halftone dots on a per-ink screen angle; shading is a halftone
gradient; each ink drum is slightly misregistered and has uneven, speckled coverage.
Shapes are hard-edged graphic primitives: flat-topped hex canopies, needle pines, slabs.

Run: Blender -b --factory-startup -P style_c_riso.py
"""
import math
import os
import sys
import random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import core as C  # noqa: E402
from core import poly, rect, circle, ellipse, stroke, intersect  # noqa: E402
import lib2d as L  # noqa: E402

INKS = {  # name: (rgb hex, screen angle deg, misregistration (dy, dx) in final px)
    "y": ("#FFE33B", 0.0, (0.0, 0.0)),
    "p": ("#FF4FA8", 15.0, (1.5, -2.0)),
    "t": ("#0E8F91", 75.0, (-1.5, 1.5)),
    "b": ("#3B4F91", 45.0, (2.0, 1.0)),
}
PAPER = "#F5F0E4"
CELL = 4.5   # halftone cell, final px


def ink(**k):
    return {n: float(v) for n, v in k.items()}


def add(S, shape, i, gd=None, gv=None):
    """i / gd / gv: ink densities; gd adds a lower-right diagonal gradient, gv a top->bottom one."""
    return S.add(shape, "#000000", ink=i, gd=gd or {}, gv=gv or {})


GREEN = ink(y=1.0, t=1.0)
GREEN_LT = ink(y=1.0, t=0.5)
GREEN_DK = ink(y=1.0, t=1.0, b=0.5)
FIELD = ink(y=1.0, t=0.38)
FIELD_LT = ink(y=1.0, t=0.22)


def hexagon(cx, cy, w, h, top_w=None, bot_w=None, lean=0.0):
    tw = w * 0.62 if top_w is None else top_w
    bw = w * 0.5 if bot_w is None else bot_w
    return poly([(cx - bw / 2, cy - h / 2), (cx + bw / 2, cy - h / 2), (cx + w / 2, cy), (cx + tw / 2 + lean, cy + h / 2),
                 (cx - tw / 2 + lean, cy + h / 2), (cx - w / 2, cy)])


def ground_shadow(S, w, x=0.06):
    S.begin("shadow")
    add(S, poly([(x - w, 0), (x - w * 0.7, -w * 0.25), (x + w * 0.75, -w * 0.25), (x + w * 1.05, 0), (x + w * 0.7, w * 0.22), (x - w * 0.65, w * 0.22)]),
        ink(b=0.42, t=0.2))


# ======================================================================================
# subjects: hard-edged primitives
# ======================================================================================
def oak(S, seed=1):
    S.begin("oak")
    add(S, poly([(-0.12, 0.0), (0.14, 0.0), (0.08, 1.4), (-0.05, 1.4)]), ink(p=0.75, y=0.6, b=0.55), gd=ink(b=0.4))
    add(S, poly([(0.03, 0.85), (0.4, 1.35), (0.32, 1.42), (0.0, 1.05)]), ink(p=0.75, y=0.6, b=0.55))
    # flat-topped, leaning hexagon crown + offset second slab
    add(S, hexagon(0.05, 1.75, 1.75, 1.0, 1.15, 0.7, 0.18), GREEN, gd=ink(b=0.7))
    add(S, hexagon(-0.3, 2.05, 0.9, 0.5, 0.55, 0.5, 0.06), GREEN_LT)
    add(S, poly([(0.38, 1.27), (0.62, 1.27), (0.92, 1.75), (0.7, 1.75)]), GREEN_DK)
    for (x, y) in [(-0.45, 1.6), (0.25, 1.95), (0.5, 1.55), (-0.1, 1.45)]:
        add(S, poly([(x - 0.05, y), (x, y + 0.08), (x + 0.05, y), (x, y - 0.08)]), ink(y=1.0))


def pine(S):
    S.begin("pine")
    add(S, rect(-0.07, 0.0, 0.09, 0.45), ink(p=0.75, y=0.6, b=0.55))
    for i, (y, hw, h) in enumerate([(0.3, 0.62, 1.05), (0.9, 0.48, 0.95), (1.45, 0.34, 0.85)]):
        x = 0.04 * i
        apex = (x + 0.02, y + h)
        add(S, poly([(x - hw, y), (x + hw, y), apex]), ink(t=1.0, b=0.45), gd=ink(b=0.55))
        add(S, poly([(x - hw, y), (x - 0.02, y + 0.12), apex]), ink(t=1.0, y=0.4))
        # paper-white snow: knock-out zigzag cap
        sy = y + h * 0.55
        sw = hw * 0.45
        add(S, poly([apex, (x - sw, sy), (x - sw * 0.4, sy + 0.06), (x, sy - 0.05), (x + sw * 0.5, sy + 0.05), (x + sw, sy - 0.03)]),
            ink(b=0.12), gd=ink(b=0.3))


def boulder(S):
    S.begin("boulder")
    add(S, poly([(-0.6, 0.0), (-0.66, 0.36), (-0.3, 0.68), (0.25, 0.68), (0.62, 0.34), (0.56, 0.0)]), ink(b=0.65, p=0.12))
    add(S, poly([(-0.66, 0.36), (-0.3, 0.68), (0.25, 0.68), (0.62, 0.34), (0.1, 0.42), (-0.25, 0.42)]), ink(b=0.3, p=0.1))
    add(S, poly([(0.1, 0.42), (0.62, 0.34), (0.56, 0.0), (0.18, 0.0)]), ink(b=0.95, p=0.2))


def iron(S):
    S.begin("iron")
    add(S, poly([(-0.5, 0.0), (-0.5, 0.62), (-0.2, 0.88), (0.3, 0.8), (0.55, 0.5), (0.52, 0.0)]), ink(b=0.85, p=0.25))
    add(S, poly([(-0.5, 0.62), (-0.2, 0.88), (0.3, 0.8), (0.05, 0.6)]), ink(b=0.45, p=0.15))
    for (cx, cy, s) in [(-0.25, 0.42, 0.13), (0.15, 0.62, 0.09), (0.28, 0.22, 0.12), (-0.18, 0.12, 0.08)]:
        add(S, poly([(cx - s, cy - s * 0.6), (cx + s, cy - s * 0.6), (cx + s * 0.3, cy + s)]), ink(p=1.0, y=1.0))


def bush(S):
    S.begin("bush")
    add(S, poly([(-0.72, 0.0), (-0.72, 0.28), (-0.4, 0.58), (0.3, 0.6), (0.72, 0.32), (0.72, 0.0)]), GREEN, gd=ink(b=0.6))
    add(S, poly([(-0.72, 0.28), (-0.4, 0.58), (0.0, 0.59), (-0.35, 0.3)]), GREEN_LT)
    for (bx, by) in [(-0.4, 0.3), (-0.12, 0.44), (0.2, 0.36), (0.45, 0.2), (0.0, 0.16), (-0.3, 0.1)]:
        add(S, circle(bx, by, 0.075), ink(p=1.0))


def crystal(S):
    S.begin("crystal")
    add(S, poly([(-0.5, 0.0), (-0.42, 0.14), (0.4, 0.15), (0.52, 0.0)]), ink(b=0.8, p=0.2))
    for (x, y, w, h, ang) in [(-0.3, 0.05, 0.14, 0.8, 18), (0.03, 0.08, 0.17, 1.25, -3), (0.33, 0.05, 0.13, 0.9, -24),
                              (-0.1, 0.04, 0.09, 0.5, 35), (0.48, 0.0, 0.08, 0.45, -42)]:
        a = math.radians(ang)

        def T(px, py):
            return (x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a))
        add(S, poly([T(-w, 0), T(-w, h * 0.75), T(0, h), T(0, 0)]), ink(t=1.0))
        add(S, poly([T(0, h), T(w, h * 0.75), T(w, 0), T(0, 0)]), ink(t=1.0, b=1.0))
        add(S, poly([T(-w * 0.6, h * 0.15), T(-w * 0.6, h * 0.65), T(-w * 0.25, h * 0.8), T(-w * 0.25, h * 0.2)]), ink(t=0.0))


def kiln(S):
    S.begin("kiln")
    add(S, rect(-0.98, 0.0, 0.98, 0.2), ink(b=0.7, t=0.3))
    add(S, rect(0.3, 0.9, 0.62, 2.0), ink(p=1.0, y=0.85, b=0.3), gd=ink(b=0.4))
    add(S, rect(0.25, 1.95, 0.67, 2.08), ink(b=0.6))
    # pointed-arch dome built from straight segments
    dome = poly([(-0.86, 0.2), (-0.86, 0.75), (-0.62, 1.15), (-0.2, 1.42), (0.0, 1.5), (0.2, 1.42), (0.62, 1.15), (0.86, 0.75), (0.86, 0.2)])
    add(S, dome, ink(p=0.95, y=0.9), gd=ink(b=0.6))
    for k, y in enumerate([0.45, 0.7, 0.95, 1.18]):
        hw = 0.86 if y < 0.75 else (0.86 - (y - 0.75) * 1.35)
        add(S, rect(-hw + 0.05, y, hw - 0.05, y + 0.045), ink(p=1.0, y=0.9, b=0.6))
        for j in range(6):
            x = -hw + (j + 0.5 + 0.5 * (k % 2)) * (2 * hw / 6.5)
            add(S, rect(x, y - 0.205, x + 0.04, y), ink(p=1.0, y=0.9, b=0.6))
    arch = [(-0.34, 0.2), (-0.34, 0.55), (0.0, 0.88), (0.34, 0.55), (0.34, 0.2)]
    add(S, poly([(x * 1.3, 0.2 + (y - 0.2) * 1.12) for x, y in arch]), ink(b=0.35))
    add(S, poly(arch), ink(b=1.0, p=0.7))
    add(S, poly([(-0.26, 0.2), (-0.15, 0.5), (0.0, 0.35), (0.08, 0.7), (0.26, 0.2)]), ink(p=1.0, y=1.0))
    add(S, poly([(-0.12, 0.2), (0.0, 0.42), (0.13, 0.2)]), ink(y=1.0))


def sprig(S):
    S.begin("sprig")
    for fx in (-0.18, 0.16):
        add(S, ellipse(fx, 0.04, 0.1, 0.05), ink(y=0.5, p=0.25))
    body = C.egg(0.0, 0.36, 0.38, 0.36, 0.3, p=2.2)
    add(S, body, ink(y=0.0), gd=ink(p=0.65))
    add(S, rect(-0.02, 0.68, 0.04, 0.88), ink(t=1.0, y=1.0))
    add(S, poly([(0.02, 0.84), (0.16, 1.0), (0.4, 1.03), (0.3, 0.88)]), GREEN)
    add(S, poly([(0.0, 0.84), (-0.12, 0.96), (-0.32, 0.95), (-0.22, 0.84)]), GREEN_LT)
    for ex in (-0.12, 0.14):
        add(S, ellipse(ex, 0.42, 0.045, 0.07), ink(b=1.0))
    add(S, poly([(-0.05, 0.3), (0.06, 0.3), (0.0, 0.25)]), ink(b=1.0, p=0.5))
    add(S, ellipse(-0.24, 0.32, 0.065, 0.035), ink(p=0.8))
    add(S, ellipse(0.26, 0.32, 0.065, 0.035), ink(p=0.8))


def wisp(S):
    S.begin("wisp")
    add(S, poly([(0.0, 0.25), (-0.27, 0.45), (-0.27, 0.72), (-0.1, 1.22), (0.04, 0.96), (0.2, 1.1), (0.27, 0.62), (0.2, 0.38)]),
        ink(t=1.0), gd=ink(b=0.6))
    add(S, poly([(0.0, 0.34), (-0.18, 0.48), (-0.18, 0.7), (-0.06, 0.92), (0.06, 0.8), (0.16, 0.6), (0.12, 0.42)]), ink(t=0.25))
    add(S, ellipse(-0.08, 0.62, 0.035, 0.055), ink(b=1.0))
    add(S, ellipse(0.09, 0.62, 0.035, 0.055), ink(b=1.0))
    for (sx, sy, sr) in [(-0.42, 1.1, 0.08), (0.38, 0.28, 0.06), (0.4, 1.2, 0.05)]:
        add(S, C.star(sx, sy, sr, sr * 0.3, 4, rot=90), ink(p=1.0))


def glim(S):
    S.begin("glim")
    add(S, circle(0.0, 0.18, 0.2), ink(y=1.0, p=1.0))
    add(S, circle(-0.02, 0.2, 0.14), ink(y=1.0))
    add(S, C.star(-0.02, 0.2, 0.09, 0.035, 4, rot=90), ink(p=0.9, y=1.0))


def deco(S, kind, seed):
    r = random.Random(seed)
    if kind == "grass":
        S.begin("grass")
        for i in range(3):
            x = -0.1 + i * 0.1
            hgt = r.uniform(0.16, 0.28)
            add(S, poly([(x - 0.035, 0), (x + 0.035, 0), (x + (i - 1) * 0.06, hgt)]), ink(t=1.0, y=0.6))
    elif kind == "flower":
        S.begin("flower")
        add(S, rect(0.0, 0.0, 0.025, 0.16), ink(t=1.0, y=0.6))
        add(S, circle(0.012, 0.21, 0.075), ink(p=1.0))
        add(S, circle(0.012, 0.21, 0.03), ink(y=1.0))
    elif kind == "frost":
        S.begin("frostdeco")
        for (x, h, a) in [(-0.08, 0.2, 12), (0.04, 0.28, -6), (0.13, 0.15, -25)]:
            add(S, poly([(x - 0.035, 0.0), (x + h * math.sin(math.radians(-a)), h), (x + 0.035, 0.0)]), ink(t=0.6, b=0.3))


SUBJECTS = {"tree_oak": oak, "tree_oak_small": lambda S: oak(S, 3), "pine_frost": pine, "rock_boulder": boulder,
            "rock_iron": iron, "bush_berry": bush, "crystal_frost": crystal, "kiln": kiln, "sprig": sprig,
            "wisp": wisp, "glim": glim}
SHADOW_W = {"tree_oak": 0.5, "tree_oak_small": 0.4, "pine_frost": 0.45, "rock_boulder": 0.6, "rock_iron": 0.55,
            "bush_berry": 0.68, "crystal_frost": 0.45, "kiln": 0.92, "sprig": 0.32, "wisp": 0.2, "glim": 0.18}


def island(S, I, frost=False, seed=0):
    x0, x1, y0, y1, ch, un = I["x0"], I["x1"], I["y0"], I["y1"], I["cliff"], I["under"]
    w = x1 - x0
    r = random.Random(seed)
    S.begin("underside")
    # faceted wedge underside, plum with a halftone fade to the tip
    pts = [(x1, y0 - ch), (x1 - w * 0.12, y0 - ch - un * 0.55), (x0 + w * 0.55, y0 - ch - un), (x0 + w * 0.3, y0 - ch - un * 0.7),
           (x0 + w * 0.08, y0 - ch - un * 0.4), (x0, y0 - ch)]
    add(S, poly(pts), ink(b=1.0, p=0.75), gv=ink(p=-0.6, b=-0.45))
    add(S, poly([(x0 + w * 0.55, y0 - ch - un), (x1 - w * 0.12, y0 - ch - un * 0.55), (x1, y0 - ch), (x0 + w * 0.6, y0 - ch)]), ink(b=1.0, p=1.0, t=0.4),
        gv=ink(p=-0.5))
    S.begin("cliff")
    add(S, rect(x0, y0 - ch, x1, y0 + 0.02), ink(p=0.8, y=0.75, b=0.25), gv=ink(b=0.45))
    for k, yy in enumerate([y0 - ch * 0.4, y0 - ch * 0.75]):
        add(S, rect(x0, yy - 0.1, x1, yy), ink(p=0.9, y=0.7, b=0.75))
    S.begin("top")
    top = rect(x0, y0, x1, y1)
    add(S, top, ink(b=0.1, t=0.12) if frost else FIELD)
    # stripes of lighter halftone across the field (mown rows) -> recede
    if not frost:
        for k in range(int((y1 - y0) / 1.0)):
            yy = y0 + 0.5 + k * 1.0
            add(S, rect(x0, yy, x1, yy + 0.5), FIELD_LT)
    # hard zigzag hem over the cliff
    hem = [(x0, y0 + 0.02)]
    nz = int(w / 0.25)
    for i in range(nz + 1):
        hem.append((x0 + w * i / nz, y0 - (0.16 if i % 2 else 0.0)))
    hem.append((x1, y0 + 0.02))
    add(S, poly(hem), ink(b=0.35, t=0.3) if frost else GREEN_DK)
    if not frost:
        for (px0, py0, px1, py1) in (C.PATH_H, C.PATH_V):
            add(S, rect(px0, py0, px1, py1), ink(y=1.0, p=0.18))
        add(S, rect(C.PATH_H[0], C.PATH_H[1], C.PATH_H[2], C.PATH_H[1] + 0.14), ink(y=0.8, p=0.55, b=0.2))


def cloud(S, cx, cy, w, h, layer=0):
    """Flat-bottomed stepped cloud: paper knock-out with pink halftone underside."""
    S.begin("cloud")
    add(S, poly([(cx - w / 2, cy), (cx + w / 2, cy), (cx + w * 0.38, cy + h * 0.5), (cx + w * 0.15, cy + h * 0.55), (cx + w * 0.05, cy + h),
                 (cx - w * 0.2, cy + h * 0.9), (cx - w * 0.3, cy + h * 0.5)]), ink(p=0.0), gv=ink(p=0.28 + 0.1 * layer, b=0.1))


def build():
    S = C.Scene()
    S.begin("sky")
    add(S, rect(-14, -9, 14, 8), ink(t=0.32, b=0.08), gv=ink(t=-0.42, b=-0.1, p=0.5))
    for (cx, cy, w, h) in [(-9.6, 2.9, 4.0, 1.1), (9.4, 4.4, 3.4, 0.9), (-10.4, -1.7, 2.6, 0.7)]:
        cloud(S, cx, cy, w, h)
    island(S, C.MAIN, False, 11)
    island(S, C.FROST, True, 12)
    for name, x, y, s, flip in C.place_iter():
        if name.startswith("deco_"):
            with S.at(x, y, 1.0, flip):
                deco(S, name[5:], int(x * 100 + y * 7))
            continue
        hover = 0.45 if name == "wisp" else 0.0
        with S.at(x, y, s):
            ground_shadow(S, SHADOW_W[name] * (0.7 if name == "wisp" else 1.0))
        with S.at(x, y + hover, s, flip):
            SUBJECTS[name](S)
    for i, (cx, cy, w, h) in enumerate([(-10.5, -8.0, 6.5, 1.5), (-4.0, -8.3, 6.0, 1.4), (2.6, -8.1, 6.4, 1.6),
                                        (9.4, -8.0, 6.8, 1.5), (7.6, -4.3, 3.0, 0.8)]):
        cloud(S, cx, cy, w, h, 1)
    return S


def composite(S, lab):
    ss = C.SS
    h, w = lab.shape
    gx, gy = C.grid()
    # per-object bbox (for gradients)
    nobj = len(S.objs)
    bb = np.zeros((nobj, 4), np.float32)
    bb[:, 0] = bb[:, 1] = 1e9
    bb[:, 2] = bb[:, 3] = -1e9
    for shape, a in S.pieces:
        x0, y0, x1, y1 = shape.bounds()
        o = a["obj"]
        bb[o] = (min(bb[o, 0], x0), min(bb[o, 1], y0), max(bb[o, 2], x1), max(bb[o, 3], y1))
    sky = [i for i, o in enumerate(S.objs) if o["name"] == "sky"][0]
    bb[sky] = (C.CAM[0] - C.W / 2 / C.PXU, C.CAM[1] - C.H / 2 / C.PXU, C.CAM[0] + C.W / 2 / C.PXU, C.CAM[1] + C.H / 2 / C.PXU)
    objl = S.lut("obj", 0, np.int32)
    paper = C.hexc(PAPER)
    img = np.ones((h, w, 3), np.float32) * paper
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    for ki, (name, (hexcol, ang, mis)) in enumerate(INKS.items()):
        lab_i = C.shift(lab, mis[0] * ss, mis[1] * ss)
        base = S.lut(None, 0.0, fn=lambda a: a["ink"].get(name, 0.0))[lab_i]
        gd = S.lut(None, 0.0, fn=lambda a: a["gd"].get(name, 0.0))[lab_i]
        gv = S.lut(None, 0.0, fn=lambda a: a["gv"].get(name, 0.0))[lab_i]
        ob = objl[lab_i]
        bx0, by0, bx1, by1 = bb[ob, 0], bb[ob, 1], bb[ob, 2], bb[ob, 3]
        gxs = C.shift(gx, mis[0] * ss, mis[1] * ss)
        gys = C.shift(gy, mis[0] * ss, mis[1] * ss)
        u = np.clip((gxs - bx0) / np.maximum(bx1 - bx0, 1e-3), 0, 1)
        v = np.clip((gys - by0) / np.maximum(by1 - by0, 1e-3), 0, 1)
        gdiag = np.clip(0.95 * u + 0.95 * (1 - v) - 0.75, 0, 1)
        cov = base + gd * gdiag + gv * (1 - v)
        cov = np.where(gv < 0, base + gv * (1 - v), cov) if False else cov
        cov = np.clip(cov, 0, 1)
        # halftone screen
        a = math.radians(ang)
        cell = CELL * ss
        su = (xx * math.cos(a) + yy * math.sin(a)) / cell
        sv = (-xx * math.sin(a) + yy * math.cos(a)) / cell
        scr = 0.5 + 0.25 * (np.cos(2 * math.pi * su) + np.cos(2 * math.pi * sv))
        printed = np.where(cov > 0.965, 1.0, (scr < cov * 1.0).astype(np.float32))
        printed *= (cov > 0.02)
        # drum texture: uneven density, speckle voids, rough edge
        dens = 0.84 + 0.16 * C.vnoise(h, w, 60, 100 + ki, octaves=3)
        voids = C.white_noise(h, w, 200 + ki) > 0.035
        fine = C.vnoise(h, w, 2.0, 300 + ki)
        amt = printed * dens * voids * (0.9 + 0.1 * fine)
        inkc = C.hexc(hexcol)
        img = img * (1.0 - amt[..., None] * (1.0 - inkc[None, None, :]))
    g = C.vnoise(h, w, 2.5, 7)
    img = img * (0.97 + 0.03 * g[..., None])
    return C.downsample(np.clip(img, 0, 1))


def main():
    S = build()
    lab = C.render_labels(S, "C")
    img = composite(S, lab)
    C.save_png(os.path.join(C.OUT_DIR, "style_C_riso.png"), img)


main()
