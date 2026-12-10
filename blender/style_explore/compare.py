"""Contact sheet: the four style boards at half size in a 2x2 grid, each with a label bar.
Labels are Blender text objects rasterised by Cycles into an alpha mask.

Run: Blender -b --factory-startup -P compare.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
import OpenImageIO as oiio  # noqa: E402
import core as C  # noqa: E402

BOARDS = [("style_current.png", "CURRENT  -  rounded blobs, uniform plum outline, soft 2-tone"),
          ("style_A_ink.png", "A  -  Ink & woodcut storybook"),
          ("style_B_paper.png", "B  -  Cut-paper collage"),
          ("style_C_riso.png", "C  -  Risograph / screen-print")]
CW, CH, BAR, GAP = 800, 450, 40, 8
TW, TH = 2 * CW + 3 * GAP, 2 * (CH + BAR) + 3 * GAP


def text_mask():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    sc = C._setup()
    sc.cycles.samples = 16
    sc.cycles.filter_width = 1.0
    m = bpy.data.materials.new("txt")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = (1, 1, 1, 1)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs[0])
    for i, (_, label) in enumerate(BOARDS):
        cx = GAP + (i % 2) * (CW + GAP)
        cy = GAP + (i // 2) * (CH + BAR + GAP)
        cu = bpy.data.curves.new("t%d" % i, "FONT")
        cu.body = label
        cu.size = 21
        ob = bpy.data.objects.new("t%d" % i, cu)
        ob.data.materials.append(m)
        ob.location = (cx + 14, TH - (cy + BAR * 0.7), 0)
        sc.collection.objects.link(ob)
    sc.render.resolution_x = TW
    sc.render.resolution_y = TH
    cam = bpy.data.cameras.new("cam")
    cam.type = "ORTHO"
    cam.ortho_scale = TW
    cam.sensor_fit = "HORIZONTAL"
    co = bpy.data.objects.new("cam", cam)
    co.location = (TW / 2, TH / 2, 100)
    sc.collection.objects.link(co)
    sc.camera = co
    path = os.path.join(C.TMP_DIR, "labels_text.exr")
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    inp = oiio.ImageInput.open(path)
    px = np.array(inp.read_image("float"), np.float32)
    inp.close()
    return np.clip(px[..., 3], 0, 1)


def main():
    sheet = np.ones((TH, TW, 3), np.float32) * C.hexc("#1D1A26")
    for i, (fn, _) in enumerate(BOARDS):
        buf = oiio.ImageBuf(os.path.join(C.OUT_DIR, fn))
        img = np.array(buf.get_pixels(oiio.FLOAT), np.float32)[..., :3]
        half = img.reshape(CH, 2, CW, 2, 3).mean(axis=(1, 3))
        cx = GAP + (i % 2) * (CW + GAP)
        cy = GAP + (i // 2) * (CH + BAR + GAP)
        sheet[cy:cy + BAR, cx:cx + CW] = C.hexc("#2E2A3A")
        sheet[cy + BAR:cy + BAR + CH, cx:cx + CW] = half
    a = text_mask()[..., None]
    sheet = sheet * (1 - a) + C.hexc("#F4EFE4") * a
    C.save_png(os.path.join(C.OUT_DIR, "compare.png"), sheet)


main()
