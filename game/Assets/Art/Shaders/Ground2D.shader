Shader "Cloudroot/Ground2D"
{
    // Flat 2D island: checkered top with paths, soft rim, plum outline; earthy cliff face with
    // grass overhang, strata and a wavy bottom edge. Lit by the 2D day/night globals.
    Properties
    {
        _GrassA ("Grass A", Color) = (0.48,0.78,0.30,1)
        _GrassB ("Grass B", Color) = (0.44,0.75,0.27,1)
        _GrassDark ("Grass Dark", Color) = (0.35,0.66,0.24,1)
        _Lip ("Edge highlight", Color) = (0.62,0.86,0.42,1)
        _Path ("Path", Color) = (0.85,0.73,0.54,1)
        _PathB ("Path B", Color) = (0.81,0.69,0.50,1)
        _SoilA ("Soil top", Color) = (0.61,0.42,0.26,1)
        _SoilB ("Soil bottom", Color) = (0.43,0.29,0.18,1)
        _Outline ("Outline", Color) = (0.18,0.14,0.25,1)
        _Half ("Half size", Float) = 5.5
        _Radius ("Corner radius", Float) = 1.9
        _CliffH ("Cliff height", Float) = 1.5
        _Speckle ("Speckle", Float) = 0.06
    }
    SubShader
    {
        Tags { "Queue"="Geometry" "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Cull Back ZWrite On ZTest LEqual
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Lighting2D.hlsl"
            #include "Noise2D.hlsl"
            CBUFFER_START(UnityPerMaterial)
                half4 _GrassA, _GrassB, _GrassDark, _Lip, _Path, _PathB, _SoilA, _SoilB, _Outline;
                float _Half, _Radius, _CliffH, _Speckle;
            CBUFFER_END
            struct A { float4 pos : POSITION; float3 nrm : NORMAL; };
            struct V { float4 pos : SV_POSITION; float3 os : TEXCOORD0; float3 nrm : TEXCOORD1; float3 wp : TEXCOORD2; };
            V vert (A i)
            {
                V o;
                o.os = i.pos.xyz;
                o.nrm = i.nrm;
                o.wp = TransformObjectToWorld(i.pos.xyz);
                o.pos = TransformWorldToHClip(o.wp);
                return o;
            }
            half4 frag (V i) : SV_Target
            {
                float3 os = i.os;
                float3 col;
                if (i.nrm.y > 0.5)
                {
                    float2 p = os.xz;
                    float2 tile = floor(p + _Half);
                    float chk = fmod(tile.x + tile.y, 2.0);
                    col = lerp(_GrassA.rgb, _GrassB.rgb, chk);
                    float n = CR_VNoise(p * 2.3 + 7.1);
                    col *= 1 + (n - 0.5) * _Speckle;
                    float spots = smoothstep(0.74, 0.78, CR_VNoise(p * 5.7 + 3.3));
                    col = lerp(col, _GrassDark.rgb, spots * 0.3);
                    // paths along the centre row and column
                    float wob = (CR_VNoise(p * 3.0) - 0.5) * 0.08;
                    float pd = min(abs(p.x), abs(p.y)) + wob;
                    float aa = fwidth(pd) + 1e-4;
                    float path = 1 - smoothstep(0.46 - aa, 0.46 + aa, pd);
                    float band = (1 - smoothstep(0.53 - aa, 0.53 + aa, pd)) - path;
                    float2 pt = floor(p * 2.0);
                    float pchk = fmod(pt.x + pt.y, 2.0);
                    float3 pc = lerp(_Path.rgb, _PathB.rgb, pchk * 0.7);
                    pc *= 1 + (CR_VNoise(p * 6.0) - 0.5) * 0.08;
                    col = lerp(col, _GrassDark.rgb, saturate(band) * 0.75);
                    col = lerp(col, pc, path);
                    // rim + outline (south-facing edges blend into the cliff overhang instead)
                    float sd = CR_SdRoundBox(p, _Half, _Radius);
                    float sa = fwidth(sd) + 1e-4;
                    float2 en = CR_RoundBoxNormal(p, _Half, _Radius);
                    float south = saturate(-en.y * 1.6 - 0.3);
                    float rim = smoothstep(-0.30 - sa, -0.30 + sa, sd);
                    col = lerp(col, _Lip.rgb, rim * 0.5 * (1 - south));
                    float ol = smoothstep(-0.065 - sa, -0.065 + sa, sd);
                    col = lerp(col, lerp(_Outline.rgb, _GrassDark.rgb * 0.92, south), ol);
                }
                else
                {
                    float d = -os.y;
                    float x = os.x + os.z;
                    float wave = 0.16 * CR_VNoise(float2(x * 1.3, 0.5)) + 0.07 * sin(x * 3.1);
                    float bottom = _CliffH - 0.1 - wave;
                    clip(bottom - d);
                    float t = saturate(d / _CliffH);
                    col = lerp(_SoilA.rgb, _SoilB.rgb, t);
                    float layer = frac(d * 2.2 + 0.15 * sin(x * 1.7));
                    col *= lerp(0.86, 1.0, smoothstep(0.0, 0.14, layer));
                    float peb = smoothstep(0.80, 0.83, CR_VNoise(float2(x * 4.0, d * 6.0)));
                    col = lerp(col, _SoilA.rgb * 1.12, peb * 0.6);
                    float da = fwidth(d) + 1e-4;
                    float hang = 0.16 + 0.07 * abs(sin(x * 2.3));
                    float over = 1 - smoothstep(hang - da, hang + da, d);
                    float under = (1 - smoothstep(hang + 0.04 - da, hang + 0.04 + da, d)) - over;
                    col = lerp(col, col * 0.7, saturate(under));
                    col = lerp(col, _GrassDark.rgb, over);
                    float ob = smoothstep(bottom - 0.065 - da, bottom - 0.065 + da, d);
                    float side = 1 - smoothstep(0.2, 0.3, abs(i.nrm.z));
                    col = lerp(col, _Outline.rgb, saturate(ob + side));
                }
                col = CR_Light(col, i.wp, 0);
                return half4(col, 1);
            }
            ENDHLSL
        }
    }
}
