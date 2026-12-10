"""Current style reference board: the shipped sprites (game/Assets/Resources/Sprites, PPU 160, pivots
from sprite_manifest.json) placed on the same composition as the exploration boards, over an island
drawn to match Ground2D.shader (checkered grass, path, rounded corners, plum outline, soil cliff).

Run: Blender -b --factory-startup -P style_current.py
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import OpenImageIO as oiio  # noqa: E402
import core as C  # noqa: E402
from core import poly, rect, rrect, ellipse, circle  # noqa: E402

SPR = os.path.join(C.ROOT, "game", "Assets", "Resources", "Sprites")
MAN = json.load(open(os.path.join(C.ROOT, "game", "Assets", "Art", "sprite_manifest.json")))["sprites"]
OUTL = "#2E2340"
G = dict(grassA="#7BC74D", grassB="#71BE46", lip="#9EDB6B", path="#D9B98A", pathB="#CFB080",
         soilA="#9B6B43", soilB="#6E4A2F", snowA="#F3F7FF", snowB="#DCE7F7", sky_top="#5FB8F2", sky_bot="#BDEBFF")

SPRITE_OF = {"tree_oak": "tree_oak", "tree_oak_small": "tree_oak_b", "pine_frost": "pine_frost", "rock_boulder": "rock_boulder",
             "rock_iron": "rock_iron", "bush_berry": "bush_berry", "crystal_frost": "crystal_frost", "kiln": "kiln",
             "wisp": "wisp", "glim": "item_glim"}
DECO_OF = {"grass": ["deco_meadow", "deco_meadow_b"], "flower": ["deco_meadow_flower", "deco_meadow_flower_b"],
           "frost": ["deco_frost", "deco_frost_b"]}
SHADOW_W = {"tree_oak": 0.5, "tree_oak_small": 0.4, "pine_frost": 0.45, "rock_boulder": 0.6, "rock_iron": 0.55,
            "bush_berry": 0.65, "crystal_frost": 0.45, "kiln": 0.9, "sprig": 0.32, "wisp": 0.2, "glim": 0.18}

_cache = {}


def load(name, scale_px):
    """Sprite as premultiplied float RGBA resized by scale_px (final px per sprite px)."""
    key = (name, round(scale_px, 4))
    if key in _cache:
        return _cache[key]
    buf = oiio.ImageBuf(os.path.join(SPR, name + ".png"))
    spec = buf.spec()
    w, h = max(1, int(round(spec.width * scale_px))), max(1, int(round(spec.height * scale_px)))
    out = oiio.ImageBufAlgo.resize(buf, roi=oiio.ROI(0, w, 0, h, 0, 1, 0, 4))
    a = np.array(out.get_pixels(oiio.FLOAT), np.float32)   # OIIO associates alpha on read
    _cache[key] = a
    return a


def paste(img, name, x, y, units_scale=1.0, flip=False, hover=0.0):
    m = MAN[name]
    f = C.PXU / m["ppu"] * units_scale
    a = load(name, f)
    if flip:
        a = a[:, ::-1]
    h, w = a.shape[:2]
    px, py = m["pivot"]
    if flip:
        px = 1 - px
    bx, by = C.to_px(x, y + hover)
    X = int(round(bx - px * w))
    Y = int(round(by - (1 - py) * h))
    H, W = img.shape[:2]
    x0, y0, x1, y1 = max(0, X), max(0, Y), min(W, X + w), min(H, Y + h)
    if x1 <= x0 or y1 <= y0:
        return
    src = a[y0 - Y:y1 - Y, x0 - X:x1 - X]
    dst = img[y0:y1, x0:x1]
    img[y0:y1, x0:x1] = src[..., :3] + dst * (1 - src[..., 3:4])


def soft_shadow(img, x, y, w):
    H, W = img.shape[:2]
    cx, cy = C.to_px(x + 0.05, y)
    rx, ry = w * C.PXU, w * C.PXU * 0.32
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    x0, x1 = int(max(0, cx - rx - 2)), int(min(W, cx + rx + 2))
    y0, y1 = int(max(0, cy - ry - 2)), int(min(H, cy + ry + 2))
    d = ((xs[y0:y1, x0:x1] - cx) / rx) ** 2 + ((ys[y0:y1, x0:x1] - cy) / ry) ** 2
    a = np.clip((1 - d) * 3, 0, 1) * 0.22
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a[..., None]) + C.hexc(OUTL) * a[..., None]


def island(S, I, frost):
    x0, x1, y0, y1, ch = I["x0"], I["x1"], I["y0"], I["y1"], I["cliff"]
    w = x1 - x0
    S.begin("island")
    # cliff: soil band with a wavy bottom edge
    pts = [(x0, y0 + 0.5), (x1, y0 + 0.5)]
    n = 24
    for i in range(n + 1):
        x = x1 - w * i / n
        pts.append((x, y0 - ch + 0.12 * math.sin(i * 1.7) - 0.05 * math.cos(i * 0.9)))
    S.add(rrect(x0, y0 - ch * 0.6, x1, y0 + 0.5, 0.7) | poly([(x0 + 0.05, y0), (x1 - 0.05, y0)] + pts[2:]), G["soilA"], role="soil")
    S.add(rrect(x0, y0, x1, y1, 0.9), G["snowA"] if frost else G["grassA"], role="top")
    S.add(rrect(x0 + 0.15, y0 - 0.1, x1 - 0.15, y0 + 0.05, 0.1), G["lip"] if not frost else G["snowB"], role="lip")
    S.add(rrect(x0, y0, x1, y1, 0.9) & rect(x0, y0 + 0.03, x1, y1), G["snowA"] if frost else G["grassA"], role="top")
    if not frost:
        for (px0, py0, px1, py1) in (C.PATH_H, C.PATH_V):
            S.add(rrect(x0, y0, x1, y1, 0.9) & rect(px0, py0, px1, py1), G["path"], role="path")


def main():
    S = C.Scene()
    S.begin("sky")
    S.add(rect(-14, -9, 14, 8), G["sky_bot"], role="sky")
    island(S, C.MAIN, False)
    island(S, C.FROST, True)
    lab = C.render_labels(S, "cur")
    h, w = lab.shape
    col = S.col_lut()[lab]
    role = np.array([""] + [a.get("role", "") for _, a in S.pieces])[lab]
    gx, gy = C.grid()
    # sky gradient
    t = np.clip((gy + 8.0) / 15.0, 0, 1)[..., None]
    sky = C.hexc(G["sky_bot"]) * (1 - t) + C.hexc(G["sky_top"]) * t
    img = np.where((role == "sky")[..., None], sky, col)
    # checker grass (Ground2D: tile parity) + speckle, path checker
    chk = (np.floor(gx + 0.0).astype(np.int32) + np.floor(gy).astype(np.int32)) % 2 == 1
    top = role == "top"
    frost_side = gx > 6.0
    alt = np.where(frost_side[..., None], C.hexc(G["snowB"]), C.hexc(G["grassB"]))
    img = np.where((top & chk)[..., None], alt, img)
    img = np.where(((role == "path") & chk)[..., None], C.hexc(G["pathB"]), img)
    # soil gradient down the cliff
    soil = role == "soil"
    ts = np.clip((gy - (-3.0)) / -1.4, 0, 1)[..., None]
    img = np.where(soil[..., None], C.hexc(G["soilA"]) * (1 - ts) + C.hexc(G["soilB"]) * ts, img)
    sp = C.vnoise(h, w, 30, 3)
    img = np.where((top | soil)[..., None], img * (0.97 + 0.06 * sp[..., None]), img)
    # plum outline around the islands
    land = (role != "sky")
    ring = (C.dilate_dir(land, 3.0 * C.SS) > 0.5) & ~land
    img = np.where(ring[..., None], C.hexc(OUTL), img)
    img = C.downsample(img)
    img = np.ascontiguousarray(img[..., :3])

    # clouds behind, then roots under the cliffs
    for (nm, x, y, s) in [("cloud_a", -9.6, 3.4, 1.0), ("cloud_b", 9.4, 4.8, 0.9), ("cloud_puff", -10.4, -1.4, 1.0)]:
        paste(img, nm, x, y, s)
    for k, x in enumerate([-3.8, -1.3, 1.4, 3.7, 7.6, 9.1]):
        paste(img, "roots_%s" % "abc"[k % 3], x, -3.0 - 1.15 if x < 6 else -1.4 - 0.82, 1.0)
    items = C.place_iter()
    for name, x, y, s, flip in items:
        if name.startswith("deco_"):
            k = name[5:]
            paste(img, DECO_OF[k][int(abs(x * 10)) % 2], x, y, 1.0, flip)
            continue
        hover = 0.35 if name == "wisp" else 0.0
        soft_shadow(img, x, y, SHADOW_W[name] * s)
        if name == "sprig":
            r = 1.15
            for fx in (-0.13, 0.13):
                paste(img, "sprig_foot", x + fx * r, y + 0.03 * r, r)
            paste(img, "sprig_body", x, y + 0.05 * r, r)
            paste(img, "sprig_leaf", x, y + (0.05 + 127 / 160 * 0.9) * r, r)
            continue
        if name == "glim":
            paste(img, "item_glim", x, y + 0.22, 0.45)
            continue
        paste(img, SPRITE_OF[name], x, y, s, flip, hover)
    # cloud sea in front
    for (nm, x, y, s) in [("cloud_a", -10.5, -7.2, 1.1), ("cloud_b", -5.0, -7.6, 1.1), ("cloud_a", 0.5, -7.8, 1.15),
                          ("cloud_b", 5.6, -7.4, 1.1), ("cloud_a", 10.6, -7.6, 1.1), ("cloud_puff", 7.4, -4.1, 1.0)]:
        paste(img, nm, x, y, s)
    C.save_png(os.path.join(C.OUT_DIR, "style_current.png"), img)


main()
