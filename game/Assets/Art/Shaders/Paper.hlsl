#ifndef CLOUDROOT_PAPER
#define CLOUDROOT_PAPER
// Cut-paper helpers shared by the ground, sky, ghost, shadow and sprite shaders.
#include "Noise2D.hlsl"

// Global paper-fibre texture (tileable, linear grey ~0.5), set by DayNight. _CR_GrainAmt = 0 disables it.
TEXTURE2D(_CR_Grain); SAMPLER(sampler_CR_Grain);
float _CR_GrainAmt;

// Grain multiplier for a point given in world units (512 px tile ~ 6.8 units ~ 1 texel per pixel at 1080p).
float CR_Grain(float2 units)
{
    if (_CR_GrainAmt <= 0) return 1;
    float g = SAMPLE_TEXTURE2D(_CR_Grain, sampler_CR_Grain, units * 0.147).r;
    return 1 + (g - 0.5) * 2 * _CR_GrainAmt;
}

// Signed distance to a square of half-size h with its corners cut off c units from each corner (octagon).
float CR_SdOct(float2 p, float h, float c)
{
    float2 q = abs(p) - h;
    float box = length(max(q, 0)) + min(max(q.x, q.y), 0);
    float diag = (abs(p.x) + abs(p.y) - (2 * h - c)) * 0.70710678;
    return max(box, diag);
}

// Outward normal of the octagon edge nearest p.
float2 CR_OctNormal(float2 p, float h, float c)
{
    float2 a = abs(p);
    float2 s = float2(p.x >= 0 ? 1 : -1, p.y >= 0 ? 1 : -1);
    float diag = (a.x + a.y - (2 * h - c)) * 0.70710678;
    float box = max(a.x, a.y) - h;
    if (diag > box) return s * 0.70710678;
    return a.x > a.y ? float2(s.x, 0) : float2(0, s.y);
}

// Piecewise-linear jitter along a line: straight scissor snips of length seg, +-amp.
float CR_CutJitter(float x, float seg, float amp, float seed)
{
    float s = x / seg; float i = floor(s); float f = s - i;
    float a = CR_Hash21(float2(i, seed)) - 0.5, b = CR_Hash21(float2(i + 1, seed)) - 0.5;
    return lerp(a, b, f) * 2 * amp;
}

// Pinking-shear zigzag: 0..1 triangle wave with the given period.
float CR_Zig(float x, float period) { float t = frac(x / period); return 1 - abs(t * 2 - 1); }

// Depth of a jagged paper keel at x (0 at both ends, deepest near the middle, 7 straight snips).
float CR_KeelPt(float i, float seed)
{
    if (i <= 0 || i >= 7) return 0;
    float t = i / 7.0;
    return (0.45 + 0.55 * sin(3.14159265 * t)) * lerp(0.8, 1.05, CR_Hash21(float2(i, seed)));
}
float CR_Keel(float x, float x0, float x1, float depth, float seed)
{
    if (x <= x0 || x >= x1) return 0;
    float s = (x - x0) / (x1 - x0) * 7.0;
    float i = floor(s);
    return depth * lerp(CR_KeelPt(i, seed), CR_KeelPt(i + 1, seed), s - i);
}

// Voronoi (cheap F2-F1): x = approx distance to the nearest cell border, y = cell hash.
float2 CR_Voronoi(float2 p)
{
    float2 n = floor(p), f = frac(p);
    float d1 = 8, d2 = 8, id = 0;
    [unroll] for (int j = -1; j <= 1; j++)
    [unroll] for (int i = -1; i <= 1; i++)
    {
        float2 g = float2(i, j);
        float2 o = float2(CR_Hash21(n + g), CR_Hash21(n + g + 19.7));
        float2 r = g + o - f;
        float d = dot(r, r);
        if (d < d1) { d2 = d1; d1 = d; id = CR_Hash21(n + g + 3.1); }
        else if (d < d2) d2 = d;
    }
    return float2((sqrt(d2) - sqrt(d1)) * 0.5, id);
}

// Anti-aliased coverage of a signed distance (positive = inside).
float CR_AA(float v) { float w = fwidth(v) + 1e-5; return saturate(v / w + 0.5); }
#endif
