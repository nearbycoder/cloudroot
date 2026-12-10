"""Seamlessly tileable greyscale paper-fibre texture for the engine's world-space grain overlay.

    blender -b --factory-startup -P blender/sprites/build_sprites.py -- grain

512 x 512, mean ~0.5 (mid grey). Built only from periodic operations so it tiles with no seams:
fibres are splatted with wrap-around coordinates, every blur / band-pass is done in the
frequency domain (FFT => circular), mottling is filtered white noise. No flecks or specks
larger than a couple of pixels. Output: game/Assets/Art/Textures/paper_grain.png (RGB grey).
"""
import math
import os
import numpy as np
import OpenImageIO as oiio

import lib2d

N = 512
OUT = os.path.join(lib2d.ROOT, "game", "Assets", "Art", "Textures", "paper_grain.png")


def _freq():
    f = np.fft.fftfreq(N)
    fy, fx = np.meshgrid(f, f, indexing="ij")
    return fx, fy


def _gauss(img, sigma):
    """Circular gaussian blur (sigma in px)."""
    fx, fy = _freq()
    k = np.exp(-2.0 * (math.pi * sigma) ** 2 * (fx * fx + fy * fy))
    return np.real(np.fft.ifft2(np.fft.fft2(img) * k))


def _band(rs, sigma_lo, sigma_hi=None):
    """Periodic noise with features ~sigma_lo px (optionally minus larger scales), unit std."""
    w = rs.standard_normal((N, N))
    a = _gauss(w, sigma_lo)
    if sigma_hi:
        a = a - _gauss(w, sigma_hi)
    return (a - a.mean()) / (a.std() + 1e-9)


def _fibres(rs, count, len_rng, amp_rng, width=0.6, curl=0.02, bias=None):
    acc = np.zeros((N, N), np.float64)
    for _ in range(count):
        x, y = rs.uniform(0, N), rs.uniform(0, N)
        ang = rs.uniform(0, math.pi) if bias is None else bias + rs.normal(0, 0.5)
        L = rs.uniform(*len_rng)
        amp = rs.uniform(*amp_rng) * (1 if rs.rand() < 0.62 else -0.8)   # mostly light fibres
        steps = max(2, int(L * 2))
        dang = rs.normal(0, curl)
        xs, ys, ws = [], [], []
        for s in range(steps):
            t = s / (steps - 1)
            xs.append(x)
            ys.append(y)
            ws.append(amp * math.sin(math.pi * t) ** 0.5)      # fibres fade at both ends
            x += math.cos(ang) * 0.5
            y += math.sin(ang) * 0.5
            ang += dang
        xs, ys, ws = np.array(xs), np.array(ys), np.array(ws)
        x0, y0 = np.floor(xs).astype(int), np.floor(ys).astype(int)
        fx, fy = xs - x0, ys - y0
        for dx, dy, wt in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
            np.add.at(acc, ((y0 + dy) % N, (x0 + dx) % N), ws * wt * 0.5)
    return _gauss(acc, width)


def build():
    rs = np.random.RandomState(20261210)
    mottle = _band(rs, 22.0) * 0.55 + _band(rs, 7.0, 22.0) * 0.45     # soft cloudy unevenness
    fine = _band(rs, 0.7, 3.0)                                         # tooth of the sheet
    fib_long = _fibres(rs, 2200, (12, 60), (0.5, 1.0), 0.55, 0.0035)
    fib_short = _fibres(rs, 9000, (3, 12), (0.3, 0.8), 0.5, 0.012)
    fib = fib_long + fib_short * 0.6
    fib = (fib - fib.mean()) / (fib.std() + 1e-9)
    g = 0.5 + 0.034 * mottle + 0.03 * fib + 0.018 * fine
    g = g - g.mean() + 0.5
    g = np.clip(g, 0.0, 1.0)
    out = np.round(g * 255.0).astype(np.uint8)
    out = np.ascontiguousarray(np.dstack([out, out, out]))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = os.path.join(os.path.dirname(OUT), ".paper_grain.tmp.png")
    spec = oiio.ImageSpec(N, N, 3, "uint8")
    o = oiio.ImageOutput.create(tmp)
    o.open(tmp, spec)
    o.write_image(out)
    o.close()
    os.replace(tmp, OUT)
    print("GRAIN %s mean=%.4f std=%.4f min=%d max=%d" % (OUT, g.mean(), g.std(), out.min(), out.max()))
    return OUT
