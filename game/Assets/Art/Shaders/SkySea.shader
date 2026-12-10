Shader "Cloudroot/SkySea"
{
    // The endless sea of cartoon clouds far below the islands (drawn first, behind everything).
    Properties { _Parallax ("Parallax", Float) = 0.55 _Scale ("Scale", Float) = 0.11 }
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
            #include "Noise2D.hlsl"
            CBUFFER_START(UnityPerMaterial) float _Parallax, _Scale; CBUFFER_END
            float4 _CR_SeaBase, _CR_SeaDeep, _CR_CloudLit, _CR_CloudShade, _CR_Focus;
            float _CR_Stars;
            struct A { float4 pos : POSITION; };
            struct V { float4 pos : SV_POSITION; float3 wp : TEXCOORD0; };
            V vert (A i) { V o; o.wp = TransformObjectToWorld(i.pos.xyz); o.pos = TransformWorldToHClip(o.wp); return o; }
            float Mask(float2 uv, float th) { float n = CR_Fbm(uv); float w = fwidth(n) + 1e-4; return smoothstep(th - w, th + w, n); }
            half4 frag (V i) : SV_Target
            {
                float3 baseC = dot(_CR_SeaBase.rgb, 1) > 0.01 ? _CR_SeaBase.rgb : float3(0.66, 0.84, 1.0);
                float3 deepC = dot(_CR_SeaDeep.rgb, 1) > 0.01 ? _CR_SeaDeep.rgb : float3(0.56, 0.76, 0.98);
                float3 lit = dot(_CR_CloudLit.rgb, 1) > 0.01 ? _CR_CloudLit.rgb : float3(1, 1, 1);
                float3 sh = dot(_CR_CloudShade.rgb, 1) > 0.01 ? _CR_CloudShade.rgb : float3(0.85, 0.89, 0.98);
                float2 w = i.wp.xz - _CR_Focus.xz * _Parallax;
                float t = _Time.y;
                // deep layer: big slow blobs
                float2 uvD = w * _Scale * 0.55 + float2(t * 0.004, 0);
                float deep = Mask(uvD, 0.5);
                float3 c = lerp(baseC, deepC, CR_Fbm(w * 0.02) * 0.6);
                c = lerp(c, lerp(baseC, sh, 0.55), deep * 0.65);
                // main layer: cartoon cloud shapes with lit tops and shaded bottoms
                float2 uv = w * _Scale + float2(t * 0.008, 0);
                float m = Mask(uv, 0.49);
                float top = Mask(uv - float2(0, 0.07), 0.49);
                float3 cloud = lerp(sh, lit, top);
                c = lerp(c, cloud, m);
                // night sparkles
                float2 sp = w * 1.3;
                float2 cell = floor(sp);
                float2 fc = frac(sp) - 0.5;
                float h = CR_Hash21(cell);
                float2 off = (float2(CR_Hash21(cell + 7.1), CR_Hash21(cell + 3.3)) - 0.5) * 0.6;
                float sd = length(fc - off);
                float tw = 0.55 + 0.45 * sin(t * (1.5 + h * 3) + h * 40);
                float star = step(0.965, h) * (smoothstep(0.07, 0.015, sd) + smoothstep(0.2, 0.0, sd) * 0.25) * tw * (1 - m);
                c += star * _CR_Stars * float3(0.9, 0.95, 1.0);
                return half4(c, 1);
            }
            ENDHLSL
        }
    }
}
