"""Tools held by Sprig, in cut paper: combined pick + axe heads pointing up, pivot at the handle bottom.

~0.72 tall. A tighter outer shadow than the world default (they are held against Sprig).
tool_star carries a soft glow.
"""
from lib2d import sprite, poly, intersect, halfplane, below, above, rightof, ribbon_pts, FLAT, TINY, DET, MID, OBJ

TOOL_OSH = (5.0, 2.4, 0.3)


def tool(name):
    return sprite(name, "tools", osh=TOOL_OSH)


PICK = [(-0.045, 0.56), (-0.12, 0.548), (-0.2, 0.4), (-0.11, 0.468), (-0.045, 0.452)]
AXE = [(0.045, 0.556), (0.132, 0.6), (0.196, 0.5), (0.152, 0.382), (0.045, 0.44)]


def handle(d, col, col2, knobby=False):
    H = d.cut([(-0.03, 0.0), (0.03, 0.0), (0.027, 0.52), (-0.027, 0.52)], amp=0.4, seg=30)
    d.add(H, col, lift=MID)
    d.add(intersect(H, rightof(0.006)), col2, lift=FLAT, edge=0)
    if knobby:
        d.add(d.cut([(0.02, 0.22), (0.07, 0.27), (0.06, 0.29), (0.02, 0.26)], amp=0.2), col, lift=TINY)
    d.add(d.cut([(-0.036, 0.0), (0.036, 0.0), (0.034, 0.055), (-0.034, 0.055)], amp=0.2), col2, lift=TINY)


def heads(d, col, dark, edge, collar, collar2):
    for pts, cut in ((PICK, halfplane(-0.1, 0.49, 0.35, -1.0)), (AXE, halfplane(0.1, 0.47, -0.2, -1.0))):
        S = d.cut(pts, amp=0.3, seg=40)
        d.add(S, col, lift=DET)
        d.add(intersect(S, cut), dark, lift=FLAT, edge=0)
    # bright cutting edges
    d.add(d.cut(ribbon_pts([(0.14, 0.58), (0.182, 0.5), (0.145, 0.4)], 0.014, 0.008), amp=0.1), edge, lift=FLAT,
          edge=0)
    d.add(d.cut(ribbon_pts([(-0.1, 0.535), (-0.15, 0.49), (-0.19, 0.415)], 0.012, 0.004), amp=0.1), edge, lift=FLAT,
          edge=0)
    C = d.cut([(-0.05, 0.42), (0.05, 0.42), (0.052, 0.585), (-0.052, 0.585)], amp=0.2)
    d.add(C, collar, lift=TINY)
    d.add(intersect(C, rightof(0.012)), collar2, lift=FLAT, edge=0)


@tool("tool_twig")
def tool_twig(d):
    handle(d, "bark", "bark2", knobby=True)
    d.add(d.leaf((0.03, 0.3), (0.12, 0.37), 0.05, bend=-0.1, amp=0.2), "leaf3", lift=TINY)
    rk = [(-0.17, 0.44), (-0.05, 0.4), (0.12, 0.42), (0.17, 0.5), (0.1, 0.59), (-0.06, 0.585), (-0.16, 0.53)]
    S = d.cut(rk, amp=0.3, seg=40)
    d.add(S, "rock2", lift=DET)
    d.add(intersect(S, above(0.53)), "rock3", lift=FLAT)
    d.add(intersect(S, halfplane(0.08, 0.47, 1.0, -0.4)), "rock4", lift=FLAT, edge=0)
    T = d.cut([(-0.048, 0.42), (0.048, 0.42), (0.048, 0.6), (-0.048, 0.6)], amp=0.2)
    d.add(T, "rope", lift=TINY)
    for y in (0.45, 0.495, 0.54, 0.585):
        d.add(intersect(poly([(-0.06, y - 0.016), (0.06, y + 0.008), (0.06, y + 0.022), (-0.06, y - 0.002)]), T), "rope2",
              lift=FLAT, edge=0)


@tool("tool_iron")
def tool_iron(d):
    handle(d, "plank1", "plank2")
    heads(d, "metal1", "metal2", "metal3", "metal4", "metal4")


@tool("tool_frost")
def tool_frost(d):
    handle(d, "frock2", "frock1")
    heads(d, "ice1", "ice2", "ice3", "steel2", "steel2")
    d.add(d.cut([(-0.025, 0.58), (0.0, 0.66), (0.025, 0.58)], amp=0.1), "ice1", lift=TINY)
    d.add(d.star(-0.12, 0.6, 0.03, 0.008, 4, 90.0, amp=0.02), "white", lift=TINY)


@tool("tool_obsidian")
def tool_obsidian(d):
    handle(d, "char3", "char1")
    heads(d, "obs2", "obs1", "obs4", "obs1", "obs1")
    d.add(poly([(-0.04, 0.53), (-0.11, 0.52), (-0.08, 0.5)]), "obs3", lift=FLAT, edge=0)


@tool("tool_star")
def tool_star(d):
    d.glow(0.0, 0.5, 0.22, "star1", a=0.45)
    handle(d, "plank2", "bark2")
    heads(d, "gold", "gold2", "gold3", "gold2", "gold2")
    st = d.star(0.0, 0.505, 0.08, 0.037, 5, 90.0, amp=0.05)
    d.add(st, "star1", lift=TINY, glow=("star1", 0.05, 0.5))
    d.add(intersect(st, halfplane(0.0, 0.505, 0.8, -0.6)), "star2", lift=FLAT, edge=0)
    d.add(d.star(0.13, 0.64, 0.032, 0.008, 4, 90.0, amp=0.02), "star3", lift=TINY)
