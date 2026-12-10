Shader "Cloudroot/Ground2D"
{
    // Cut-paper island: a scissor-cut octagonal top sheet with torn lighter scraps and paper paths,
    // a pinking-shear grass hem over a two-tone clay cliff, and a stepped plum keel underneath.
    // Every layer casts a small down-right shadow onto the one below. Lit by the 2D day/night globals.
    Properties
    {
        _Top ("Top sheet", Color) = (0.28,0.66,0.35,1)
        _Patch ("Torn scraps", Color) = (0.41,0.75,0.36,1)
        _Hem ("Hem", Color) = (0.18,0.54,0.30,1)
        _Path ("Path", Color) = (0.89,0.66,0.40,1)
        _Pebble ("Pebble", Color) = (0.79,0.54,0.31,1)
        _CliffA ("Cliff band", Color) = (0.82,0.41,0.24,1)
        _CliffB ("Cliff base", Color) = (0.66,0.30,0.20,1)
        _Keel1 ("Keel outer", Color) = (0.37,0.23,0.35,1)
        _Keel2 ("Keel inner", Color) = (0.26,0.16,0.29,1)
        _Accent ("Accent (ember cracks)", Color) = (1,0.55,0.2,1)
        _Half ("Half size", Float) = 5.5
        _Chamfer ("Corner cut", Float) = 1.8
        _CliffH ("Cliff height", Float) = 1.2
        _KeelH ("Keel depth", Float) = 1.6
        _Biome ("Biome", Float) = 0
    }
    SubShader
    {
        Tags { "Queue"="Geometry" "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            Cull Back ZWrite On ZTest LEqual
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Lighting2D.hlsl"
            #include "Paper.hlsl"
            CBUFFER_START(UnityPerMaterial)
                half4 _Top, _Patch, _Hem, _Path, _Pebble, _CliffA, _CliffB, _Keel1, _Keel2, _Accent;
                float _Half, _Chamfer, _CliffH, _KeelH, _Biome;
            CBUFFER_END
            struct A { float4 pos : POSITION; float3 nrm : NORMAL; };
            struct V { float4 pos : SV_POSITION; float3 os : TEXCOORD0; float3 nrm : TEXCOORD1; float3 wp : TEXCOORD2; float seed : TEXCOORD3; };
            V vert (A i)
            {
                V o;
                o.os = i.pos.xyz;
                o.nrm = i.nrm;
                o.wp = TransformObjectToWorld(i.pos.xyz);
                o.pos = TransformWorldToHClip(o.wp);
                float2 org = float2(UNITY_MATRIX_M._m03, UNITY_MATRIX_M._m23);
                o.seed = floor(CR_Hash21(floor((org + 0.5) / 7.0) + 0.37) * 97.0);
                return o;
            }

            // the top sheet's cut edge, sitting just inside the slab (positive = on the sheet)
            float Sheet(float2 p, float seed)
            {
                float sd = CR_SdOct(p, _Half, _Chamfer);
                float2 en = CR_OctNormal(p, _Half, _Chamfer);
                float along = dot(p, float2(-en.y, en.x));
                return -(sd + 0.08 + CR_CutJitter(along, 0.55, 0.035, seed + en.x * 3.1 + en.y * 7.3));
            }
            // paper path strips along the centre row and column (positive = on a path)
            float PathAt(float2 p, float seed)
            {
                float h = min(0.45 + CR_CutJitter(p.x, 0.8, 0.035, seed + 11) - p.y, p.y + 0.45 + CR_CutJitter(p.x, 0.8, 0.035, seed + 13));
                float v = min(0.45 + CR_CutJitter(p.y, 0.8, 0.035, seed + 17) - p.x, p.x + 0.45 + CR_CutJitter(p.y, 0.8, 0.035, seed + 19));
                return max(h, v);
            }
            half4 frag (V i) : SV_Target
            {
                float3 os = i.os;
                float seed = i.seed;
                float3 col; float alpha = 1; float glow = 0;
                float2 sh = float2(-0.045, 0.055);              // look up-left = shadow falls down-right
                if (i.nrm.y > 0.5)
                {
                    float2 p = os.xz;
                    float sheet = Sheet(p, seed);
                    float2 en = CR_OctNormal(p, _Half, _Chamfer);
                    bool southish = en.y < -0.3;
                    // base sheet + torn lighter scraps (polygonal cells, slightly ragged)
                    col = _Top.rgb;
                    float2 rp = p + (float2(CR_VNoise(p * 6.0), CR_VNoise(p * 6.0 + 9.1)) - 0.5) * 0.05;
                    float2 vc = CR_Voronoi(rp * 0.42 + seed * 0.37);
                    float scrap = step(0.6, vc.y) * CR_AA(vc.x - 0.17);
                    col = lerp(col, _Patch.rgb, scrap);
                    // dunes: wind ripples; frost: faint blue drifts
                    if (_Biome > 1.5 && _Biome < 2.5)
                    {
                        float rip = CR_Zig(p.y + 0.35 * sin(p.x * 0.7 + seed), 0.9);
                        col = lerp(col, col * 0.93, CR_AA(0.12 - rip) * (1 - scrap));
                    }
                    // ember: glowing cracks along a few cell borders
                    if (_Biome > 3.5)
                    {
                        // thin zigzag cracks along a few cell borders (width ~0.05 units)
                        float2 ec = CR_Voronoi(p * 0.38 + seed * 1.3 + 5.0);
                        float crack = step(0.6, ec.y) * CR_AA(0.011 + 0.006 * CR_Zig(p.x + p.y, 0.35) - ec.x);
                        crack *= step(0.52, CR_VNoise(p * 1.1 + seed));      // broken into short fissures
                        col = lerp(col, _Accent.rgb, crack);
                        glow = crack;
                    }
                    // paths (raised strip) with pebbles, casting a shadow onto the grass
                    float path = CR_AA(PathAt(p, seed));
                    float pathSh = CR_AA(PathAt(p + sh, seed)) * (1 - path);
                    col *= 1 - pathSh * 0.22;
                    float2 pc = p * 1.8; float2 pcell = floor(pc); float2 pf = frac(pc) - 0.5;
                    float2 po = (float2(CR_Hash21(pcell + 4.4), CR_Hash21(pcell + 8.8)) - 0.5) * 0.45;
                    float2 pd = (pf - po) / float2(0.13, 0.085);
                    float pebble = step(0.62, CR_Hash21(pcell + 1.3)) * CR_AA((1 - length(pd)) * 0.08);
                    float3 pathCol = lerp(_Path.rgb, _Pebble.rgb, pebble);
                    col = lerp(col, pathCol, path * (1 - glow));
                    // cut edge of the sheet: light sliver on the upper-left edges, hem / transparency elsewhere
                    float lit = (en.y > 0.3 || (en.x < -0.3 && en.y > -0.3)) ? 1 : 0;
                    col = lerp(col, lerp(col, float3(1, 1, 1), 0.24), lit * CR_AA(0.05 - sheet) * CR_AA(sheet));
                    float onSheet = CR_AA(sheet);
                    if (southish)
                    {
                        float hemSh = CR_AA(Sheet(p + sh, seed));
                        float3 hem = _Hem.rgb * (1 - hemSh * 0.25);
                        col = lerp(hem, col, onSheet);
                    }
                    else alpha = onSheet;
                    col *= CR_Grain(i.wp.xz);
                }
                else
                {
                    float d = -os.y;
                    float x = os.x;
                    if (d < _CliffH)
                    {
                        // two-tone clay strata: lighter band on top with a torn lower edge, shadowing the base
                        float band = _CliffH * 0.48 + CR_CutJitter(x, 0.9, 0.08, seed + 5);
                        float bandSh = _CliffH * 0.48 + CR_CutJitter(x - 0.05, 0.9, 0.08, seed + 5) + 0.06;
                        col = lerp(_CliffB.rgb, _CliffA.rgb, CR_AA(band - d));
                        col *= 1 - 0.2 * CR_AA(bandSh - d) * CR_AA(d - band);
                        // pinking-shear hem hanging over the cliff top, with its own shadow
                        float hem = 0.04 + 0.16 * CR_Zig(x + seed * 0.13, 0.5);
                        float hemSh = 0.1 + 0.16 * CR_Zig(x - 0.045 + seed * 0.13, 0.5);
                        col *= 1 - 0.28 * CR_AA(hemSh - d);
                        col = lerp(col, _Hem.rgb, CR_AA(hem - d));
                        // shade the side faces a little so corners read as folds
                        col *= lerp(0.86, 1.0, saturate(-i.nrm.z));
                    }
                    else
                    {
                        // stepped keel: wide shallow outer sheet, narrow deep inner sheet on top of it
                        float e = d - _CliffH;
                        float k1 = CR_Keel(x, -_Half - 0.05, _Half + 0.05, _KeelH * 0.55, seed + 31);
                        float k2 = CR_Keel(x, -_Half * 0.72, _Half * 0.72, _KeelH, seed + 37);
                        float k2s = CR_Keel(x - 0.07, -_Half * 0.72, _Half * 0.72, _KeelH, seed + 37) + 0.07;
                        alpha = CR_AA(max(k1, k2) - e);
                        float inner = CR_AA(k2 - e);
                        col = lerp(_Keel1.rgb * (1 - 0.25 * CR_AA(k2s - e)), _Keel2.rgb, inner);
                        col *= lerp(0.7, 1.0, saturate(e / 0.14));      // the cliff's shadow on the keel
                        col *= lerp(0.88, 1.0, saturate(-i.nrm.z));
                    }
                    col *= CR_Grain(float2(i.wp.x, i.wp.z + i.wp.y));
                }
                clip(alpha - 0.002);
                col = CR_Light(col, i.wp, glow);
                return half4(col, alpha);
            }
            ENDHLSL
        }
    }
}
