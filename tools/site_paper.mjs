// Cuts the website's paper art as SVG: the five biome islands, the day and night sky strips and the
// torn edge that every paper sheet on the page uses. It follows the same recipe as the game's shaders
// (Ground2D, SkySea): scissor-cut edges are piecewise-linear jitter, the island top is an octagon with
// lighter torn scraps, a pinking-shear hem, two clay strata and a stepped plum keel underneath.
//
//   node tools/site_paper.mjs site/img        (tools/site_assets.sh runs this for you)
import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const out = process.argv[2] || 'site/img';
mkdirSync(out, { recursive: true });

// Same colours as Island.Pal(): top, scraps, hem, path, pebble, clay band, clay base, keel, keel inner, accent.
const PAL = {
  meadow: ['#47A85A', '#68BE5C', '#2F8A4C', '#E2A967', '#C98A4E', '#D2693C', '#A84C34', '#5E3A5A', '#43294A', '#FFD447'],
  frost: ['#EEF6FB', '#D6E8F4', '#BFD8EA', '#C9DCEC', '#A9C3DA', '#8DB4D6', '#6189B5', '#3F4F86', '#2D3866', '#9FE8FF'],
  dunes: ['#F2C879', '#F8DA98', '#D9A24F', '#E08A5C', '#C26D45', '#E57C4E', '#B5533A', '#7A3B5E', '#58294A', '#FFD447'],
  mire: ['#4F8F6C', '#6BAA72', '#3A6E55', '#9C82AE', '#7C6394', '#8B6A9C', '#64487A', '#3B2A50', '#29203B', '#7BF2D9'],
  ember: ['#57505E', '#6A6170', '#3B3542', '#8C6B5C', '#6E5246', '#B8452F', '#7A2C27', '#2E2633', '#1E1924', '#FF8A3D'],
};
const SHADOW = '#3A3560';

function rng(seed) { // mulberry32
  let a = seed >>> 0;
  return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
const f = n => +n.toFixed(1);
const pts = a => a.map(p => `${f(p[0])},${f(p[1])}`).join(' ');

// Scissor-cut a polyline: every edge is split into short snips that wobble sideways a little.
function cut(poly, r, seg = 16, amp = 1.6, closed = true) {
  const res = [];
  const n = closed ? poly.length : poly.length - 1;
  for (let i = 0; i < n; i++) {
    const a = poly[i], b = poly[(i + 1) % poly.length];
    const dx = b[0] - a[0], dy = b[1] - a[1], len = Math.hypot(dx, dy);
    const k = Math.max(1, Math.round(len / seg));
    const nx = -dy / len, ny = dx / len;
    for (let j = 0; j < k; j++) {
      const t = j / k, o = j === 0 ? 0 : (r() * 2 - 1) * amp;
      res.push([a[0] + dx * t + nx * o, a[1] + dy * t + ny * o]);
    }
  }
  if (!closed) res.push(poly[poly.length - 1]);
  return res;
}

// --------------------------------------------------------------------------------- islands
// Top: octagon, half-size 100, chamfer 33 (the game's 1.8 / 5.5). Walls hang under the south-facing edges.
function island(name, seed, opt = {}) {
  const P = PAL[name], r = rng(seed);
  const H = 100, C = 33, WALL = 24, BAND = 14;
  const top = [[-H + C, -H], [H - C, -H], [H, -H + C], [H, H - C], [H - C, H], [-H + C, H], [-H, H - C], [-H, -H + C]];
  const south = [[-H, H - C], [-H + C, H], [H - C, H], [H, H - C]];
  const down = (poly, d) => poly.map(p => [p[0], p[1] + d]);
  const wall = (y0, y1) => [...south.map(p => [p[0], p[1] + y0]), ...down(south, y1).reverse()];

  // keel: a stepped V under the walls, 0 at the ends, deepest near the middle (7 snips)
  const keel = (x0, x1, y, depth, rr) => {
    const p = [[x0, y]];
    for (let i = 1; i <= 7; i++) {
      const t = i / 8, x = x0 + (x1 - x0) * t;
      const bell = Math.pow(Math.sin(Math.PI * t), 0.75);
      p.push([x + (rr() - 0.5) * 6, y + depth * bell * (0.72 + rr() * 0.35)]);
    }
    p.push([x1, y]);
    return p;
  };
  const wallBottom = H + WALL;
  const outerKeel = [[-H, H - C + WALL], ...keel(-H + C * 0.4, H - C * 0.4, wallBottom, opt.keel || 62, r), [H, H - C + WALL]];
  const innerKeel = keel(-H * 0.62, H * 0.62, wallBottom - 1, (opt.keel || 62) * 0.66, r);

  const topCut = cut(top, r, 15, 1.7);
  const silhouette = [...cut(top.slice(0, 4), r, 22, 1.2, false), ...cut(outerKeel.slice().reverse(), r, 30, 1.2, false), ...cut(top.slice(6), r, 22, 1.2, false)];

  let svg = '';
  // soft drop shadow on the sky, down and to the right like the game's DropShadow slab
  svg += `<polygon points="${pts(silhouette.map(p => [p[0] + 14, p[1] + 24]))}" fill="${SHADOW}" opacity=".26" filter="url(#soft)"/>`;
  // keel (outer, then the darker inner fold with its own shadow)
  svg += `<polygon points="${pts(cut(outerKeel, r, 18, 1.3))}" fill="${P[7]}"/>`;
  svg += `<polygon points="${pts(cut(innerKeel, r, 16, 1.2))}" fill="${SHADOW}" opacity=".25" transform="translate(3 4)"/>`;
  svg += `<polygon points="${pts(cut(innerKeel, r, 16, 1.2))}" fill="${P[8]}"/>`;
  // clay strata: base, then the band with a jittered lower edge and its shadow
  svg += `<polygon points="${pts(cut(wall(0, WALL + 2), r, 14, 1.4))}" fill="${P[6]}"/>`;
  const band = wall(0, BAND);
  svg += `<polygon points="${pts(cut(band, r, 12, 1.8).map(p => [p[0], p[1] + 2.5]))}" fill="${SHADOW}" opacity=".22"/>`;
  svg += `<polygon points="${pts(cut(band, r, 12, 1.8))}" fill="${P[5]}"/>`;
  // pinking-shear hem just under the top's south edges
  const zig = [];
  const hemTop = south.map(p => [p[0], p[1] - 2]);
  for (let i = 0; i < hemTop.length - 1; i++) {
    const a = hemTop[i], b = hemTop[i + 1], len = Math.hypot(b[0] - a[0], b[1] - a[1]), k = Math.round(len / 7);
    for (let j = 0; j < k; j++) { const t = (j + 0.5) / k; zig.push([a[0] + (b[0] - a[0]) * (j / k), a[1] + (b[1] - a[1]) * (j / k) + 3], [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + 9]); }
  }
  zig.push([hemTop[3][0], hemTop[3][1] + 3]);
  const hem = [...hemTop, ...zig.reverse()];
  svg += `<polygon points="${pts(hem.map(p => [p[0], p[1] + 2]))}" fill="${SHADOW}" opacity=".18"/>`;
  svg += `<polygon points="${pts(hem)}" fill="${P[2]}"/>`;

  // the top sheet, then everything on it clipped to it
  svg += `<clipPath id="t-${name}"><polygon points="${pts(topCut)}"/></clipPath>`;
  svg += `<polygon points="${pts(topCut)}" fill="${P[0]}"/>`;
  let onTop = '';
  for (let i = 0; i < 6; i++) { // lighter torn scraps
    const cx = (r() * 2 - 1) * 72, cy = (r() * 2 - 1) * 72, rad = 16 + r() * 22, k = 5 + Math.floor(r() * 3), rot = r() * 6.3;
    const blob = []; for (let j = 0; j < k; j++) { const a = rot + j / k * Math.PI * 2, rr = rad * (0.7 + r() * 0.45); blob.push([cx + Math.cos(a) * rr, cy + Math.sin(a) * rr * 0.9]); }
    onTop += `<polygon points="${pts(cut(blob, r, 9, 1.2))}" fill="${P[1]}" opacity="${name === 'frost' ? 1 : 0.85}"/>`;
  }
  if (name === 'dunes') for (let i = 0; i < 5; i++) { // wind ripples
    const y = -70 + i * 32 + r() * 8; let d = `M-110 ${f(y)}`; for (let x = -110; x <= 110; x += 22) d += ` Q${f(x + 11)} ${f(y - 6 + r() * 3)} ${f(x + 22)} ${f(y + (r() - 0.5) * 3)}`;
    onTop += `<path d="${d}" fill="none" stroke="${P[1]}" stroke-width="3" stroke-linecap="round" opacity=".9"/>`;
  }
  if (opt.paths !== false) { // the cross of paths, with their own shadow and pebbles
    const w = 10;
    const pathH = cut([[-H - 4, -w], [H + 4, -w], [H + 4, w], [-H - 4, w]], r, 13, 1.1);
    const pathV = cut([[-w, -H - 4], [w, -H - 4], [w, H + 4], [-w, H + 4]], r, 13, 1.1);
    for (const p of [pathH, pathV]) onTop += `<polygon points="${pts(p.map(q => [q[0] - 2, q[1] + 3]))}" fill="${SHADOW}" opacity=".16"/>`;
    for (const p of [pathH, pathV]) onTop += `<polygon points="${pts(p)}" fill="${P[3]}"/>`;
    for (let i = 0; i < 26; i++) {
      const along = (r() * 2 - 1) * 96, side = (r() * 2 - 1) * 6, hor = r() < 0.5;
      onTop += `<ellipse cx="${f(hor ? along : side)}" cy="${f(hor ? side : along)}" rx="${f(1.4 + r())}" ry="${f(1 + r() * 0.6)}" fill="${P[4]}"/>`;
    }
  }
  if (name === 'ember') for (let i = 0; i < 7; i++) { // lava fissures: thin, jagged, glowing
    let x = (r() * 2 - 1) * 80, y = (r() * 2 - 1) * 80; const p = [[x, y]];
    for (let j = 0; j < 3; j++) { x += (r() * 2 - 1) * 22; y += (r() * 2 - 1) * 22; p.push([x, y]); }
    onTop += `<polyline points="${pts(p)}" fill="none" stroke="${P[9]}" stroke-width="5" opacity=".25" stroke-linejoin="bevel"/><polyline points="${pts(p)}" fill="none" stroke="${P[9]}" stroke-width="1.8" stroke-linejoin="bevel"/>`;
  }
  svg += `<g clip-path="url(#t-${name})">${onTop}</g>`;
  // a lit sliver along the edges that face the light (north and west)
  const lit = [[-H, H - C], [-H, -H + C], [-H + C, -H], [H - C, -H], [H, -H + C]];
  svg += `<polyline points="${pts(cut(lit, r, 15, 1, false).map(p => [p[0] * 0.985, p[1] * 0.985]))}" fill="none" stroke="#fff" stroke-width="2.4" opacity="${name === 'frost' ? 0.9 : 0.28}" stroke-linejoin="round"/>`;

  const vb = '-128 -112 268 310';
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${vb}"><defs><filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="3.2"/></filter></defs>${svg}</svg>\n`;
}

const seeds = { meadow: 11, frost: 23, dunes: 37, mire: 41, ember: 53 };
for (const [name, seed] of Object.entries(seeds)) writeFileSync(join(out, `isle-${name}.svg`), island(name, seed));
// a smaller, path-less meadow islet for the hero's background
writeFileSync(join(out, 'isle-islet.svg'), island('meadow', 97, { paths: false, keel: 48 }));

// --------------------------------------------------------------------------------- sky strips
// Horizontal torn strips in three tones, each casting a soft shadow on the one below (SkySea.shader).
function sky(tones, base, seed, stars) {
  const r = rng(seed), W = 1600, Hh = 1000, N = 9;
  let svg = `<rect width="${W}" height="${Hh}" fill="${base}"/>`;
  const edges = [];
  for (let k = 1; k <= N; k++) {
    const y = k * (Hh / (N + 0.4)) + (r() - 0.5) * 30, tilt = (r() - 0.5) * 50, p = [];
    for (let x = -40; x <= W + 40; x += 34 + r() * 30) p.push([x, y + tilt * (x / W - 0.5) + (r() - 0.5) * 9]);
    edges.push(p);
  }
  // paint from the bottom up so every upper strip overlaps the next one down
  for (let k = N; k >= 0; k--) {
    const bottom = k < N ? edges[k] : [[-40, Hh + 40], [W + 40, Hh + 40]];
    const poly = [[-40, -40], [W + 40, -40], ...bottom.slice().reverse()];
    const tone = tones[Math.floor(r() * tones.length)];
    if (k < N) svg += `<polygon points="${pts(poly.map(q => [q[0], q[1] + 7]))}" fill="#3A3560" opacity=".2" filter="url(#s)"/>`;
    svg += `<polygon points="${pts(poly)}" fill="${tone}"/>`;
    if (k < N) svg += `<polyline points="${pts(bottom)}" fill="none" stroke="#fff" stroke-width="2" opacity=".28"/>`;
  }
  if (stars) for (let i = 0; i < 70; i++) { // four-point paper stars
    const x = r() * W, y = r() * Hh, s = 2 + r() * 5, o = 0.45 + r() * 0.5;
    svg += `<path d="M${f(x)} ${f(y - s * 2)}L${f(x + s * 0.5)} ${f(y - s * 0.5)}L${f(x + s * 2)} ${f(y)}L${f(x + s * 0.5)} ${f(y + s * 0.5)}L${f(x)} ${f(y + s * 2)}L${f(x - s * 0.5)} ${f(y + s * 0.5)}L${f(x - s * 2)} ${f(y)}L${f(x - s * 0.5)} ${f(y - s * 0.5)}Z" fill="#FFF3C4" opacity="${f(o)}"/>`;
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${Hh}" preserveAspectRatio="xMidYMid slice"><defs><filter id="s"><feGaussianBlur stdDeviation="4"/></filter></defs>${svg}</svg>\n`;
}
writeFileSync(join(out, 'sky-day.svg'), sky(['#8CCFE6', '#74BBD8', '#B5E2EE', '#9AD5EA'], '#8CCFE6', 5, false));
writeFileSync(join(out, 'sky-night.svg'), sky(['#2A336E', '#20285C', '#3A4785', '#2E3875'], '#2A336E', 5, true));

// --------------------------------------------------------------------------------- torn edge
// A 400×28 tile, white below a torn line, used as a CSS mask on the top and bottom of every paper sheet.
// The first and last points match so the tile repeats without a seam.
{
  const r = rng(3), W = 400, p = [[0, 14]];
  for (let x = 12; x < W - 6; x += 7 + r() * 12) p.push([x, 8 + r() * 12]);
  p.push([W, 14]);
  writeFileSync(join(out, 'torn.svg'), `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} 28" preserveAspectRatio="none"><polygon points="${pts([...p, [W, 28], [0, 28]])}" fill="#fff"/></svg>\n`);
  // the same tear for the bottom of a sheet (white above the line), cut from a different stretch of paper
  const r2 = rng(8), q = [[0, 14]];
  for (let x = 12; x < W - 6; x += 7 + r2() * 12) q.push([x, 8 + r2() * 12]);
  q.push([W, 14]);
  writeFileSync(join(out, 'torn-bottom.svg'), `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} 28" preserveAspectRatio="none"><polygon points="${pts([[0, 0], [W, 0], ...q.slice().reverse()])}" fill="#fff"/></svg>\n`);
}
console.log('paper art written to', out);
