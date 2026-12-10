"""style_explore/core.py - shared infrastructure for the art-style exploration boards.

Pipeline
  1. A style script builds a Scene: a painter's-order list of flat polygon pieces (lib2d Shapes)
     in world units, each tagged with attributes (colour, object id, role, inks ...).
  2. render_labels() rasterises the whole board in ONE Cycles pass (emission-only, 1 spp,
     pixel-centre sampling) where every piece's emission encodes its index -> an exact
     integer label map at SS x the final resolution.
  3. The style's compositor turns the label map into pixels with numpy (look-up tables per
     piece, outlines, hatching, halftones, paper shadows ...), then downsamples SS x for AA.

Board conventions: 1600 x 900 px, 62 px per world unit, +Y up. Sprites stand on their base
point; the island top is a flat rectangle seen from above with its cliff face hanging below.
"""
import bpy
import math
import os
import sys
import random
from contextlib import contextmanager

import numpy as np
import OpenImageIO as oiio

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER_DIR = os.path.dirname(HERE)
ROOT = os.path.dirname(BLENDER_DIR)
SPRITES_DIR = os.path.join(BLENDER_DIR, "sprites")
for p in (SPRITES_DIR, BLENDER_DIR, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)
import lib2d as L  # noqa: E402  (shape helpers, colour helpers)
from lib2d import (Shape, poly, rect, ellipse, circle, egg, union, stroke, leaf, star,  # noqa: E402,F401
                   catmull, bez, roundpoly, rrect, sparkle_shape, intersect, rgb)

OUT_DIR = os.path.join(BLENDER_DIR, "_build", "style")
TMP_DIR = os.path.join(BLENDER_DIR, "_build", "style", "_tmp")

W, H = 1600, 900
PXU = 62.0                  # final pixels per world unit
SS = 2                      # supersample factor of the label render
CAM = (0.0, -1.0)           # world point at the board centre

# --------------------------------------------------------------------------------------
# shared composition: every board places the same subjects at the same spots
# --------------------------------------------------------------------------------------
MAIN = dict(x0=-5.0, x1=5.0, y0=-3.0, y1=3.0, cliff=1.25, under=2.4)     # 10 x 6 tiles
FROST = dict(x0=6.6, x1=10.0, y0=-1.4, y1=1.2, cliff=0.9, under=1.6)    # small frost islet
# path tiles on the main island: a horizontal lane and a branch up to the kiln
PATH_H = (-5.0, -1.2, 5.0, -0.2)
PATH_V = (1.2, -0.2, 2.2, 3.0)

PLACES = [  # (subject, x, y, scale, flip)  base points; drawn back-to-front by y
    ("tree_oak", -3.55, 1.35, 1.0, False),
    ("tree_oak_small", -1.0, 2.55, 0.78, True),
    ("rock_iron", 0.25, 1.55, 1.0, False),
    ("rock_boulder", -1.65, 0.55, 1.0, False),
    ("kiln", 3.45, 0.95, 1.0, False),
    ("pine_frost", 7.75, 0.25, 1.0, False),
    ("crystal_frost", 9.05, -0.55, 1.0, False),
    ("bush_berry", -3.3, -2.05, 1.0, False),
    ("sprig", 0.55, -0.85, 1.0, False),
    ("glim", 1.45, -0.95, 1.0, False),
    ("wisp", -1.05, -1.75, 1.0, False),
]
DECOS = [  # (kind, x, y, flip)
    ("grass", -4.45, -0.05, False), ("grass", -2.25, -2.65, True), ("grass", -0.35, -2.25, False),
    ("grass", 2.85, -2.2, True), ("grass", 4.35, -1.55, False), ("grass", -0.55, 2.7, True),
    ("grass", 2.75, 2.55, False), ("grass", 4.45, 2.75, True), ("grass", -2.6, 0.2, False),
    ("flower", -1.95, -1.55, False), ("flower", 3.65, -2.55, True), ("flower", -4.4, 2.55, False),
    ("flower", 0.9, 2.45, True), ("flower", 2.6, -1.6, False),
    ("frost", 7.1, -0.9, False), ("frost", 9.6, 0.75, True),
]


def to_px(x, y):
    """world -> final board pixel (col, row-from-top)."""
    return ((x - CAM[0]) * PXU + W / 2, H / 2 - (y - CAM[1]) * PXU)


# --------------------------------------------------------------------------------------
# scene
# --------------------------------------------------------------------------------------
class Scene:
    def __init__(self):
        self.pieces = []        # (Shape in world units, attrs)
        self.objs = []          # per-object dicts
        self.cur = -1
        self._m = [(1.0, 1.0, 0.0, 0.0)]   # (sx, sy, tx, ty)
        L.RES = PXU * SS

    def begin(self, name, **kw):
        d = dict(name=name)
        d.update(kw)
        self.objs.append(d)
        self.cur = len(self.objs) - 1
        return self.cur

    @contextmanager
    def at(self, x=0.0, y=0.0, s=1.0, flip=False, sy=None):
        sx0, sy0, tx0, ty0 = self._m[-1]
        sx = s * (-1 if flip else 1)
        syy = s if sy is None else sy
        self._m.append((sx0 * sx, sy0 * syy, tx0 + sx0 * x, ty0 + sy0 * y))
        old = L.RES
        L.RES = PXU * SS * abs(sx0 * s)
        try:
            yield self
        finally:
            self._m.pop()
            L.RES = old

    def tx(self, shape):
        sx, sy, tx, ty = self._m[-1]
        if (sx, sy, tx, ty) == (1.0, 1.0, 0.0, 0.0):
            return shape
        return shape.map(lambda x, y: (tx + sx * x, ty + sy * y))

    def add(self, shape, col, **kw):
        if shape is None or shape.empty():
            return None
        kw["col"] = col
        kw["obj"] = self.cur
        self.pieces.append((self.tx(shape), kw))
        return len(self.pieces) - 1

    def lut(self, key, default=0.0, dtype=np.float32, fn=None):
        """Per-label array (index 0 = background, piece i -> i+1)."""
        vals = [default]
        for _, a in self.pieces:
            v = fn(a) if fn else a.get(key, default)
            vals.append(v)
        return np.array(vals, dtype=dtype)

    def col_lut(self, key="col", bg="#000000"):
        vals = [rgb(bg)]
        for _, a in self.pieces:
            vals.append(rgb(a.get(key) or bg))
        return np.array(vals, np.float32)

    def obj_lut(self, key, default=0.0, dtype=np.float32):
        vals = [default]
        for _, a in self.pieces:
            o = self.objs[a["obj"]] if a["obj"] >= 0 else {}
            vals.append(o.get(key, default))
        return np.array(vals, dtype=dtype)


# --------------------------------------------------------------------------------------
# Blender label render
# --------------------------------------------------------------------------------------
def _setup():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    cy.device = "CPU"
    cy.samples = 1
    cy.use_adaptive_sampling = False
    cy.use_denoising = False
    cy.max_bounces = 0
    cy.transparent_max_bounces = 0
    try:
        cy.pixel_filter_type = "BOX"
        cy.filter_width = 0.01
    except Exception:
        pass
    sc.render.film_transparent = True
    sc.render.resolution_percentage = 100
    sc.render.dither_intensity = 0.0
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format = "OPEN_EXR"
    sc.render.image_settings.color_depth = "32"
    sc.render.image_settings.color_mode = "RGBA"
    if sc.world is None:
        sc.world = bpy.data.worlds.new("W")
    sc.world.color = (0, 0, 0)
    return sc


def _id_mat():
    m = bpy.data.materials.get("m_id")
    if m:
        return m
    m = bpy.data.materials.new("m_id")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "Col"
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[1].default_value = 1.0
    nt.links.new(at.outputs["Color"], em.inputs[0])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs[0])
    return m


def render_labels(scene, tag="board", ss=SS):
    """One Cycles pass -> int32 label map (H*ss, W*ss); 0 = empty, i+1 = piece i."""
    t0 = time_now()
    sc = _setup()
    verts, faces, cols = [], [], []
    for i, (shape, _) in enumerate(scene.pieces):
        z = i * 0.0004
        lab = i + 1
        c = (float(lab % 256) / 255.0, float((lab // 256) % 256) / 255.0, float(lab // 65536) / 255.0, 1.0)
        for p in shape.convex_parts():
            b = len(verts)
            verts.extend((x, y, z) for x, y in p)
            faces.append(list(range(b, b + len(p))))
            cols.append((c, len(p)))
    me = bpy.data.meshes.new("board")
    me.from_pydata(verts, [], faces)
    ca = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    flat = []
    for c, n in cols:
        flat.extend(c * n)
    ca.data.foreach_set("color", flat)
    me.materials.append(_id_mat())
    ob = bpy.data.objects.new("board", me)
    sc.collection.objects.link(ob)
    sc.render.resolution_x = W * ss
    sc.render.resolution_y = H * ss
    cam = bpy.data.cameras.new("cam")
    cam.type = "ORTHO"
    cam.ortho_scale = W / PXU
    cam.sensor_fit = "HORIZONTAL"
    cam.clip_start = 0.1
    cam.clip_end = 1000.0
    co = bpy.data.objects.new("cam", cam)
    co.location = (CAM[0], CAM[1], 200.0)
    sc.collection.objects.link(co)
    sc.camera = co
    os.makedirs(TMP_DIR, exist_ok=True)
    path = os.path.join(TMP_DIR, "labels_%s.exr" % tag)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    inp = oiio.ImageInput.open(path)
    px = np.array(inp.read_image("float"), dtype=np.float32)
    inp.close()
    a = px[..., 3] > 0.5
    lab = (np.round(px[..., 0] * 255).astype(np.int32) + 256 * np.round(px[..., 1] * 255).astype(np.int32)
           + 65536 * np.round(px[..., 2] * 255).astype(np.int32))
    lab[~a] = 0
    print("[core] %d pieces, %d faces -> labels %s in %.1fs" % (len(scene.pieces), len(faces), lab.shape, time_now() - t0))
    return lab


def time_now():
    import time
    return time.time()


# --------------------------------------------------------------------------------------
# numpy image helpers (all at SS resolution unless noted)
# --------------------------------------------------------------------------------------
def grid(ss=SS):
    """World-space coordinate grids (x, y) for every SS pixel centre."""
    h, w = H * ss, W * ss
    xs = (np.arange(w, dtype=np.float32) + 0.5) / (PXU * ss) - W / (2 * PXU) + CAM[0]
    ys = H / (2 * PXU) + CAM[1] - (np.arange(h, dtype=np.float32) + 0.5) / (PXU * ss)
    return np.meshgrid(xs, ys)


def shift(a, dy, dx, fill=0):
    """out[r, c] = a[r - dy, c - dx] (content moves down by dy rows, right by dx cols)."""
    dy, dx = int(round(dy)), int(round(dx))
    out = np.full_like(a, fill)
    h, w = a.shape[:2]
    ys0, ys1 = max(0, dy), min(h, h + dy)
    xs0, xs1 = max(0, dx), min(w, w + dx)
    if ys1 > ys0 and xs1 > xs0:
        out[ys0:ys1, xs0:xs1] = a[ys0 - dy:ys1 - dy, xs0 - dx:xs1 - dx]
    return out


def box_blur(a, r, axis=None):
    """Box blur radius r (pixels) along both axes (separable, via cumulative sums)."""
    r = int(r)
    if r <= 0:
        return a
    out = a.astype(np.float32)
    for ax in ((0, 1) if axis is None else (axis,)):
        c = np.cumsum(np.pad(out, [(r + 1, r) if i == ax else (0, 0) for i in range(out.ndim)], mode="edge"),
                      axis=ax, dtype=np.float64)
        n = out.shape[ax]
        hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=ax)
        lo = np.take(c, np.arange(0, n), axis=ax)
        out = ((hi - lo) / (2 * r + 1)).astype(np.float32)
    return out


def blur(a, r, passes=3):
    for _ in range(passes):
        a = box_blur(a, max(1, int(round(r / math.sqrt(passes)))))
    return a


def vnoise(h, w, cell, seed=0, octaves=1, persist=0.5, aniso=(1.0, 1.0)):
    """Smooth value noise in [0,1], feature size `cell` pixels; aniso stretches (y, x)."""
    rs = np.random.RandomState(seed)
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        cy = max(1.0, cell * aniso[0] / (2 ** o))
        cx = max(1.0, cell * aniso[1] / (2 ** o))
        gh, gw = int(h / cy) + 3, int(w / cx) + 3
        g = rs.rand(gh, gw).astype(np.float32)
        yy = np.arange(h, dtype=np.float32) / cy
        xx = np.arange(w, dtype=np.float32) / cx
        y0 = yy.astype(np.int32)
        x0 = xx.astype(np.int32)
        fy = yy - y0
        fx = xx - x0
        fy = fy * fy * (3 - 2 * fy)
        fx = fx * fx * (3 - 2 * fx)
        a = g[y0][:, x0]
        b = g[y0][:, x0 + 1]
        c = g[y0 + 1][:, x0]
        d = g[y0 + 1][:, x0 + 1]
        top = a + (b - a) * fx[None, :]
        bot = c + (d - c) * fx[None, :]
        out += amp * (top + (bot - top) * fy[:, None])
        tot += amp
        amp *= persist
    return out / tot


def white_noise(h, w, seed=0):
    return np.random.RandomState(seed).rand(h, w).astype(np.float32)


def dilate_dir(mask, r, vec=(0, 0), steps=None):
    """Dilate a float/bool mask by a disk of radius r swept along vec (dy, dx) pixels."""
    m = mask.astype(np.float32)
    out = np.zeros_like(m)
    vy, vx = vec
    n = steps or max(1, int(math.ceil(math.hypot(vy, vx))))
    ri = int(math.ceil(r))
    offs = set()
    for k in range(n + 1):
        t = k / n
        cy, cx = vy * t, vx * t
        for dy in range(-ri, ri + 1):
            for dx in range(-ri, ri + 1):
                if dy * dy + dx * dx <= r * r + 0.25:
                    offs.add((int(round(cy + dy)), int(round(cx + dx))))
    for dy, dx in offs:
        np.maximum(out, shift(m, dy, dx), out=out)
    return out


def downsample(img, f=SS):
    if f == 1:
        return img
    h, w = img.shape[:2]
    return img.reshape(h // f, f, w // f, f, -1).mean(axis=(1, 3))


def save_png(path, img):
    """img: (H, W, 3) float display-space."""
    out = np.round(np.clip(img[..., :3], 0, 1) * 255.0).astype(np.uint8)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    spec = oiio.ImageSpec(out.shape[1], out.shape[0], 3, "uint8")
    o = oiio.ImageOutput.create(path)
    o.open(path, spec)
    o.write_image(np.ascontiguousarray(out))
    o.close()
    print("[core] wrote", path)


def hexc(c):
    return np.array(rgb(c), np.float32)


# --------------------------------------------------------------------------------------
# geometry helpers shared by the styles
# --------------------------------------------------------------------------------------
def jitter_poly(pts, amp, seed, seg=None, closed=True):
    """Resample a polygon into segments of length `seg` and jitter the new vertices
    perpendicular to the edge -> hand-cut / chiselled edge."""
    r = random.Random(seed)
    out = []
    n = len(pts)
    m = n if closed else n - 1
    for i in range(m):
        ax, ay = pts[i]
        bx, by = pts[(i + 1) % n]
        Ld = math.hypot(bx - ax, by - ay)
        k = max(1, int(Ld / seg)) if seg else 1
        nx, ny = (-(by - ay) / Ld, (bx - ax) / Ld) if Ld > 1e-9 else (0, 0)
        for j in range(k):
            t = j / k
            o = 0.0 if j == 0 else r.uniform(-amp, amp)
            out.append((ax + (bx - ax) * t + nx * o, ay + (by - ay) * t + ny * o))
    if not closed:
        out.append(pts[-1])
    return out


def jpoly(pts, amp, seed, seg=None):
    return poly(jitter_poly(pts, amp, seed, seg))


def facet_ellipse(cx, cy, rx, ry, n, seed=0, amp=0.0, rot=0.0):
    """Low-vertex-count ellipse (scissor / chisel facets)."""
    r = random.Random(seed)
    pts = []
    for i in range(n):
        a = 2 * math.pi * (i + r.uniform(-0.18, 0.18)) / n + math.radians(rot)
        k = 1 + r.uniform(-amp, amp)
        pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    return poly(pts)


def tri(a, b, c):
    return poly([a, b, c])


def place_iter():
    """Subjects + decos merged and sorted back-to-front (higher y first)."""
    items = [(p[0], p[1], p[2], p[3], p[4]) for p in PLACES]
    items += [("deco_" + d[0], d[1], d[2], 1.0, d[3]) for d in DECOS]
    items.sort(key=lambda t: -t[2])
    return items


def board_label(img, text):
    return img
