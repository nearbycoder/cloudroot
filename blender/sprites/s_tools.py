"""Tools held by Sprig: combined pick-axe heads, pointing straight up, pivot at the handle bottom."""
import math
from lib2d import (sprite, circle, ellipse, egg, roundpoly, rrect, rect, poly, union, leaf, leaf_mid, blob,
                   stroke, bez, smooth, arc_pts, above, below, star, shade, light, Shape)

INK = "outline"


def tool(name):
    return sprite(name, "tools")


def pick_shape():
    top = bez((-0.035, 0.545), (-0.105, 0.54), (-0.168, 0.405))
    bot = bez((-0.168, 0.405), (-0.11, 0.47), (-0.035, 0.455))
    return poly(top + bot[1:])


def axe_shape():
    top = bez((0.035, 0.548), (0.08, 0.56), (0.128, 0.592))
    edge = bez((0.128, 0.592), (0.19, 0.5), (0.142, 0.39))
    bot = bez((0.142, 0.39), (0.09, 0.432), (0.035, 0.445))
    return poly(top + edge[1:] + bot[1:])


def handle(d, col, knobby=False):
    h = rrect(-0.026, 0.0, 0.026, 0.5, 0.024)
    d.tone(h, col, sh=0.02, hl=0.008, line=True, ldir=(-1, 0.2))
    d.line([(-0.008, 0.04), (-0.008, 0.4)], w=d.px(2), c=light(col, 1.0))
    if knobby:
        d.tone(ellipse(0.027, 0.24, 0.02, 0.014, rot=30), col, sh=0.006, hl=0.0, line=True)
    d.tone(rrect(-0.032, 0.0, 0.032, 0.05, 0.018), shade(col, 0.8), sh=0.0, hl=0.0, line=True)


def head(d, col, shc, hlc, edge, collar, collar_sh=None):
    for s in (pick_shape(), axe_shape()):
        d.tone(s, col, sh=0.018, hl=0.009, shc=shc, hlc=hlc, line=True)
    # bright cutting edges
    d.line(bez((0.131, 0.575), (0.17, 0.5), (0.14, 0.405)), w=d.px(3), c=edge, kind="line")
    d.line(bez((-0.06, 0.53), (-0.11, 0.52), (-0.15, 0.44)), w=d.px(2.5), w1=d.px(1), c=edge, kind="line")
    c = rrect(-0.048, 0.425, 0.048, 0.57, 0.022)
    d.tone(c, collar, sh=0.016, hl=0.008, shc=collar_sh, line=True)


@tool("tool_twig")
def tool_twig(d):
    handle(d, "bark", knobby=True)
    lf = leaf((0.02, 0.3), (0.1, 0.36), 0.045, -0.2)
    d.tone(lf, "leaf", sh=0.008, hl=0.0, line=True)
    rk = roundpoly([(-0.16, 0.44), (-0.05, 0.4), (0.12, 0.42), (0.165, 0.5), (0.1, 0.585), (-0.06, 0.58),
                    (-0.15, 0.53)], 0.035)
    d.tone(rk, "rock", sh=0.022, hl=0.01, hlc="rock_light", line=True)
    d.fill(rk & above(0.53), "rock_light")
    d.line([(0.04, 0.47), (0.07, 0.52)], w=d.px(2.5), c="rock_dark")
    tw = rrect(-0.045, 0.42, 0.045, 0.6, 0.02)
    d.tone(tw, "rope", sh=0.012, hl=0.0, line=True)
    for y in (0.45, 0.49, 0.53, 0.57):
        d.line([(-0.04, y - 0.012), (0.04, y + 0.012)], w=d.px(2), c=shade("rope", 1.1))


@tool("tool_iron")
def tool_iron(d):
    handle(d, "plank")
    head(d, "iron", "#8D97A3", "#E8EEF3", "#FFFFFF", "metal_dark")


@tool("tool_frost")
def tool_frost(d):
    handle(d, "#9DB3C9")
    head(d, "ice", "#6FBCE8", "#E8FAFF", "#FFFFFF", "steel")
    d.tone(roundpoly([(-0.02, 0.57), (0.0, 0.62), (0.02, 0.57)], 0.004), "ice", sh=0.0, hl=0.0, line=True)
    d.glint(-0.11, 0.56, 0.03)


@tool("tool_obsidian")
def tool_obsidian(d):
    handle(d, "ash")
    head(d, "obsidian_sheen", "obsidian", "#8C7AB8", "#D9CCFF", "obsidian", collar_sh="#1C1626")


@tool("tool_star")
def tool_star(d):
    d.glow(0.0, 0.5, 0.2, "emit_star", a=0.45)
    handle(d, "plank_dark")
    head(d, "gold", "gold_dark", "#FFF1A8", "#FFFFFF", "gold", collar_sh="gold_dark")
    s = star(0.0, 0.5, 0.075, 0.035, 5, r=0.01)
    d.tone(s, "emit_star", sh=0.012, hl=0.006, hlc="#E3DAFF", shc="#8E78E0", line=True)
    d.glint(0.12, 0.62, 0.03, "#E3DAFF")
