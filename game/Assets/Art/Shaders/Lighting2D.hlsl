#ifndef CLOUDROOT_LIGHTING2D
#define CLOUDROOT_LIGHTING2D

// Globals written by DayNight / Lights2D every frame.
float4 _CR_Ambient;          // rgb: ambient multiplier (1 = full daylight)
float4 _CR_Lights[16];       // xyz: world position, w: radius
float4 _CR_LightCols[16];    // rgb: colour * intensity
float  _CR_LightCount;

// Sum of soft circular 2D lights on the ground plane.
float3 CR_PointLights(float3 wp)
{
    float3 acc = 0;
    int n = (int)_CR_LightCount;
    [loop] for (int i = 0; i < 16; i++)
    {
        if (i >= n) break;
        float2 d = wp.xz - _CR_Lights[i].xz;
        float r = max(0.01, _CR_Lights[i].w);
        float a = saturate(1.0 - dot(d, d) / (r * r));
        acc += _CR_LightCols[i].rgb * (a * a);
    }
    return acc;
}

// Applies ambient + lights. glow = 1 keeps the colour at full brightness at night.
float3 CR_Light(float3 albedo, float3 wp, float glow)
{
    float3 amb = _CR_Ambient.rgb;
    if (dot(amb, amb) < 1e-5) amb = 1; // globals not set yet (editor/preview)
    float3 l = CR_PointLights(wp);
    float3 m = amb + l;
    m = lerp(m, max(m, float3(1, 1, 1)), glow);
    return albedo * m;
}
#endif
