Shader "Cloudroot/SkySea"
{
    // The sky far below the islands as layered torn paper: long horizontal strips with scissor-snipped
    // top edges in three tones, each casting a soft shadow on the strip beneath. Parallaxed against the
    // camera focus; paper stars come out at night. Drawn first, behind everything.
    Properties { _Parallax ("Parallax", Float) = 0.55 _Scale ("Strip height", Float) = 7.5 }
    SubShader
    {
        Tags { "Queue"="Geometry-500" "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Cull Off ZWrite Off ZTest Always
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Paper.hlsl"
            CBUFFER_START(UnityPerMaterial) float _Parallax, _Scale; CBUFFER_END
            float4 _CR_SeaBase, _CR_SeaDeep, _CR_CloudLit, _CR_Focus;
            float _CR_Stars;
            struct A { float4 pos : POSITION; };
            struct V { float4 pos : SV_POSITION; float3 wp : TEXCOORD0; };
            V vert (A i) { V o; o.wp = TransformObjectToWorld(i.pos.xyz); o.pos = TransformWorldToHClip(o.wp); return o; }

            // top edge of strip k: long straight snips with a gentle overall tilt
            float Edge(float k, float x)
            {
                float tilt = (CR_Hash21(float2(k, 5.3)) - 0.5) * 0.06;
                return k * _Scale + CR_CutJitter(x + k * 13.7, 3.2, 0.55, k * 1.7) + x * tilt;
            }
            half4 frag (V i) : SV_Target
            {
                float3 baseC = dot(_CR_SeaBase.rgb, 1) > 0.01 ? _CR_SeaBase.rgb : float3(0.55, 0.81, 0.90);
                float3 deepC = dot(_CR_SeaDeep.rgb, 1) > 0.01 ? _CR_SeaDeep.rgb : float3(0.47, 0.74, 0.86);
                float3 liteC = dot(_CR_CloudLit.rgb, 1) > 0.01 ? _CR_CloudLit.rgb : float3(0.71, 0.89, 0.93);
                float2 w = i.wp.xz - _CR_Focus.xz * _Parallax;
                float x = w.x, y = w.y;
                // which strip are we on? (strip k spans Edge(k) .. Edge(k+1); higher strips lie on top)
                float k = floor(y / _Scale);
                if (y < Edge(k, x)) k -= 1;
                else if (y >= Edge(k + 1, x)) k += 1;
                float h = CR_Hash21(float2(k, 1.9));
                float3 c = h < 0.34 ? baseC : (h < 0.67 ? lerp(baseC, liteC, 0.75) : lerp(baseC, deepC, 0.85));
                // torn lighter scraps stuck on some strips
                float2 vc = CR_Voronoi(float2(x * 0.08, y * 0.22) + k * 3.3);
                c = lerp(c, lerp(c, liteC, 0.45), step(0.82, vc.y) * CR_AA(vc.x - 0.12));
                // shadow cast down-right by the strip above
                float above = Edge(k + 1, x - 0.25) - 0.32;
                float sh = saturate(1 - (above - y) / 0.45) * step(y, Edge(k + 1, x));
                c *= 1 - 0.22 * sh;
                // light sliver along this strip's own cut edge
                float own = y - Edge(k, x);
                c = lerp(c, lerp(c, float3(1, 1, 1), 0.25), CR_AA(0.06 - own));
                c *= CR_Grain(w);
                // paper stars at night: little four-point cut-outs
                float t = _Time.y;
                float2 sp = w * 0.9;
                float2 cell = floor(sp);
                float2 fc = frac(sp) - 0.5;
                float sh2 = CR_Hash21(cell);
                float2 off = (float2(CR_Hash21(cell + 7.1), CR_Hash21(cell + 3.3)) - 0.5) * 0.6;
                float2 q = abs(fc - off);
                float star = 0.11 * (0.7 + 0.3 * sin(t * (1.2 + sh2 * 2.5) + sh2 * 40)) - (q.x + q.y + 4 * min(q.x, q.y));
                c = lerp(c, float3(1, 0.96, 0.82), _CR_Stars * step(0.95, sh2) * CR_AA(star));
                return half4(c, 1);
            }
            ENDHLSL
        }
    }
}
