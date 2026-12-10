"""Contact sheet: every sprite on mid-grass, world sprites at true scale (PPU 160) standing on a
1-unit grid next to an assembled Sprig, icons/UI at 50%, FX at 100%. Labels are Blender text
objects (OpenImageIO here has no FreeType). Output: blender/_build/sheet2d.png
"""
import os
import math
import bpy
import numpy as np
import OpenImageIO as oiio

import lib2d

SHEET = os.path.join(lib2d.BLENDER_DIR, "_build", "sheet2d.png")
BG = "#47A85A"          # paper meadow grass
W = 2700
GAP = 26
LABEL_H = 30
HEAD_H = 54

SECTIONS = [
    ("Sprig (assembled + parts)", ["sprig"], "world", 1.0),
    ("Resource nodes", ["nodes"], "world", 1.0),
    ("Structures", ["structures"], "world", 1.0),
    ("Tools", ["tools"], "world", 1.0),
    ("Creatures", ["creatures"], "world", 1.0),
    ("Decorations", ["deco"], "world", 1.0),
    ("Island details", ["env"], "world", 1.0),
    ("Sky", ["sky"], "world", 1.0),
    ("Items (50%)", ["items"], "icon", 0.5),
    ("UI icons (50%)", ["ui"], "icon", 0.5),
    ("Island icons (50%)", ["islands"], "icon", 0.5),
    ("FX (100%)", ["fx"], "icon", 1.0),
]


def _load(name):
    path = os.path.join(lib2d.OUT_DIR, name + ".png")
    cfg = oiio.ImageSpec()
    cfg.attribute("oiio:UnassociatedAlpha", 1)          # read straight alpha as stored
    inp = oiio.ImageInput.open(path, cfg)
    px = np.array(inp.read_image("float"), dtype=np.float32)
    inp.close()
    a = px[..., 3:4]
    return np.concatenate([px[..., :3] * a, a], 2)          # premultiplied


def _scale(img, s):
    if abs(s - 1.0) < 1e-6:
        return img
    h, w = img.shape[:2]
    nh, nw = max(1, int(round(h * s))), max(1, int(round(w * s)))
    src = oiio.ImageBuf(oiio.ImageSpec(w, h, 4, "float"))
    src.set_pixels(oiio.ROI(0, w, 0, h, 0, 1, 0, 4), img)
    dst = oiio.ImageBufAlgo.resize(src, roi=oiio.ROI(0, nw, 0, nh, 0, 1, 0, 4))
    return np.array(dst.get_pixels(oiio.FLOAT), dtype=np.float32).reshape(nh, nw, 4)


def _paste(canvas, img, x, y):
    """Premultiplied over at integer top-left (x, y)."""
    H, Wc = canvas.shape[:2]
    h, w = img.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(Wc, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    src = img[y0 - y:y1 - y, x0 - x:x1 - x]
    dst = canvas[y0:y1, x0:x1]
    canvas[y0:y1, x0:x1] = src + dst * (1.0 - src[..., 3:4])


def _sprig_ref(M, cache):
    """Assembled Sprig exactly as Player.cs rigs it (rig scale 1): body at y 0.05, feet at
    (+-0.13, 0.03) in front of the body, leaf on top at 0.05 + 0.9 * body sprite height."""
    if "sprig_body" not in M:
        return []
    bodyH = M["sprig_body"]["h"] / M["sprig_body"]["ppu"]
    parts = []
    for (n, wx, wy) in (("sprig_body", 0.0, 0.05), ("sprig_foot", -0.13, 0.03), ("sprig_foot", 0.13, 0.03),
                        ("sprig_leaf", 0.0, 0.05 + 0.9 * bodyH)):
        if n not in M:
            return []
        e = M[n]
        img = cache(n)
        dx = int(round(wx * 160 - e["pivot"][0] * e["w"]))
        dy = int(round(-wy * 160 - (1 - e["pivot"][1]) * e["h"]))
        parts.append((img, dx, dy))
    return parts


def _render_labels(labels, Wpx, Hpx):
    lib2d._clear_scene()
    for cu in list(bpy.data.curves):
        bpy.data.curves.remove(cu)
    sc = lib2d._setup_scene()
    sc.cycles.samples = 6
    sc.render.resolution_x = Wpx
    sc.render.resolution_y = Hpx
    for i, (text, x, y, size, col) in enumerate(labels):
        cu = bpy.data.curves.new("t%d" % i, "FONT")
        cu.body = text
        cu.size = size
        cu.align_x = "CENTER" if size < 30 else "LEFT"
        ob = bpy.data.objects.new("t%d" % i, cu)
        ob.location = (x, Hpx - y, 0.0)
        cu.materials.append(lib2d._mat(lib2d._hex(col), 1.0))
        sc.collection.objects.link(ob)
    cam = bpy.data.cameras.new("cam")
    cam.type = "ORTHO"
    cam.ortho_scale = max(Wpx, Hpx)
    cam.clip_end = 1000
    co = bpy.data.objects.new("cam", cam)
    co.location = (Wpx / 2, Hpx / 2, 100)
    sc.collection.objects.link(co)
    sc.camera = co
    path = os.path.join(lib2d.BUILD_DIR, "_labels.exr")
    os.makedirs(lib2d.BUILD_DIR, exist_ok=True)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    inp = oiio.ImageInput.open(path)
    px = np.array(inp.read_image("float"), dtype=np.float32)
    inp.close()
    return px


def build():
    M = lib2d.load_manifest()["sprites"]
    store = {}

    def cache(n):
        if n not in store:
            store[n] = _load(n)
        return store[n]

    cats = {}
    for n in lib2d.ORDER:
        if n in M:
            cats.setdefault(lib2d.SPRITES[n]["cat"], []).append(n)

    # ---- layout pass ----
    placements = []          # (name, img, x, y_top)
    labels = []
    grids = []               # (x0, x1, baseline)
    y = 20
    ref = _sprig_ref(M, cache)
    for title, catlist, mode, scale in SECTIONS:
        names = [n for c in catlist for n in cats.get(c, [])]
        if not names:
            continue
        labels.append((title, 24, y + 38, 34, "white"))
        y += HEAD_H
        items = []
        if mode == "world" and ref:
            items.append(("__sprig__", None))
        items += [(n, None) for n in names]
        # rows
        row, x = [], 24
        rows = []
        for n, _ in items:
            if n == "__sprig__":
                w = 180
            else:
                w = max(int(round(M[n]["w"] * scale)), 150 if mode == "world" else 0)
            if row and x + w > W - 24:
                rows.append(row)
                row, x = [], 24
            row.append((n, x, w))
            x += w + GAP
        if row:
            rows.append(row)
        for row in rows:
            if mode == "world":
                above = max(160 if n == "__sprig__" else M[n]["h"] * (1 - M[n]["pivot"][1]) for n, _, _ in row)
                below = max(0 if n == "__sprig__" else M[n]["h"] * M[n]["pivot"][1] for n, _, _ in row)
                above, below = int(math.ceil(above)), int(math.ceil(below))
                base = y + above
                grids.append((24, row[-1][1] + row[-1][2], base, above))
                for n, x0, w in row:
                    if n == "__sprig__":
                        for img, dx, dy in ref:
                            placements.append((img, x0 + 90 + dx, base + dy))
                        labels.append(("Sprig (ref)", x0 + 90, base + below + 22, 17, "outline"))
                        continue
                    e = M[n]
                    img = cache(n)
                    gx = x0 + int(round(e["pivot"][0] * e["w"]))      # ground point x
                    xs = x0 + (w - e["w"]) // 2
                    gx = xs + int(round(e["pivot"][0] * e["w"]))
                    placements.append((img, xs, base - int(round((1 - e["pivot"][1]) * e["h"]))))
                    labels.append((n, x0 + w // 2, base + below + 22, 17, "outline"))
                    placements.append(("pivot", gx, base))
                y = base + below + LABEL_H + 18
            else:
                hmax = max(int(round(M[n]["h"] * scale)) for n, _, _ in row)
                for n, x0, w in row:
                    img = _scale(cache(n), scale)
                    placements.append((img, x0, y + (hmax - img.shape[0]) // 2))
                    labels.append((n, x0 + w // 2, y + hmax + 22, 17 if w > 100 else 13, "outline"))
                y += hmax + LABEL_H + 18
        y += 16
    H = y + 20

    # ---- compose ----
    bg = np.array(lib2d.rgb(BG), np.float32)
    canvas = np.zeros((H, W, 4), np.float32)
    canvas[..., :3] = bg
    canvas[..., 3] = 1.0
    gc = np.array(lib2d.rgb("grass3"), np.float32)
    for (x0, x1, base, above) in grids:
        for k in range(0, int(above // 160) + 2):
            yy = base - k * 160
            if 0 <= yy < H:
                canvas[yy:yy + 2, x0:x1, :3] = canvas[yy:yy + 2, x0:x1, :3] * 0.6 + gc * 0.4
        top = max(0, base - (int(above // 160) + 1) * 160)
        for xx in range(x0, x1, 160):
            canvas[top:base, xx:xx + 2, :3] = canvas[top:base, xx:xx + 2, :3] * 0.6 + gc * 0.4
    for p in placements:
        if isinstance(p[0], str):
            continue
        img, x, yt = p
        _paste(canvas, img, int(x), int(yt))
    for p in placements:            # pivot markers (small red cross on the ground point)
        if not isinstance(p[0], str):
            continue
        _, gx, gy = p
        canvas[gy - 1:gy + 1, gx - 5:gx + 5, :3] = (0.9, 0.15, 0.2)
        canvas[gy - 5:gy + 5, gx - 1:gx + 1, :3] = (0.9, 0.15, 0.2)
    lab = _render_labels(labels, W, H)
    canvas = lab + canvas * (1.0 - lab[..., 3:4])
    lib2d.write_png_opaque(SHEET, canvas)
    print("SHEET", SHEET, "%dx%d" % (W, H))
