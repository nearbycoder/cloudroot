#ifndef CLOUDROOT_NOISE2D
#define CLOUDROOT_NOISE2D
float CR_Hash21(float2 p) { p = frac(p * float2(123.34, 456.21)); p += dot(p, p + 45.32); return frac(p.x * p.y); }
float CR_VNoise(float2 p)
{
    float2 i = floor(p), f = frac(p);
    float a = CR_Hash21(i), b = CR_Hash21(i + float2(1, 0)), c = CR_Hash21(i + float2(0, 1)), d = CR_Hash21(i + 1);
    float2 u = f * f * (3 - 2 * f);
    return lerp(lerp(a, b, u.x), lerp(c, d, u.x), u.y);
}
float CR_Fbm(float2 p)
{
    float v = 0, a = 0.5;
    [unroll] for (int i = 0; i < 4; i++) { v += a * CR_VNoise(p); p = p * 2.03 + 17.17; a *= 0.5; }
    return v;
}
float CR_SdRoundBox(float2 p, float h, float r) { float2 q = abs(p) - (h - r); return length(max(q, 0)) + min(max(q.x, q.y), 0) - r; }
float2 CR_RoundBoxNormal(float2 p, float h, float r)
{
    float2 q = abs(p) - (h - r);
    float2 s = float2(p.x >= 0 ? 1 : -1, p.y >= 0 ? 1 : -1);
    if (q.x > 0 && q.y > 0) return normalize(q) * s;
    return q.x > q.y ? float2(s.x, 0) : float2(0, s.y);
}
#endif
