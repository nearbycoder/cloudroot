Shader "Cloudroot/GhostIsland"
{
    // A purchasable island: a soft translucent cloud-silhouette with a dashed outline.
    Properties
    {
        _Tint ("Tint", Color) = (0.92,0.96,1,1)
        _Half ("Half size", Float) = 5.5
        _Radius ("Corner radius", Float) = 1.9
        _CliffH ("Cliff height", Float) = 1.5
        _Alpha ("Alpha", Range(0,1)) = 1
    }
    SubShader
    {
        Tags { "Queue"="Transparent-100" "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            Cull Back ZWrite Off ZTest LEqual
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Noise2D.hlsl"
            CBUFFER_START(UnityPerMaterial) half4 _Tint; float _Half, _Radius, _CliffH, _Alpha; CBUFFER_END
            float4 _CR_Ambient;
            struct A { float4 pos : POSITION; float3 nrm : NORMAL; };
            struct V { float4 pos : SV_POSITION; float3 os : TEXCOORD0; float3 nrm : TEXCOORD1; };
            V vert (A i) { V o; o.os = i.pos.xyz; o.nrm = i.nrm; o.pos = TransformObjectToHClip(i.pos.xyz); return o; }
            half4 frag (V i) : SV_Target
            {
                float a; float3 c = _Tint.rgb;
                if (i.nrm.y > 0.5)
                {
                    float2 p = i.os.xz;
                    float sd = CR_SdRoundBox(p, _Half, _Radius);
                    float sa = fwidth(sd) + 1e-4;
                    float2 en = CR_RoundBoxNormal(p, _Half, _Radius);
                    float along = abs(en.x) > 0.7 ? p.y : (abs(en.y) > 0.7 ? p.x : (p.x + p.y) * 0.7071);
                    float dash = step(0.45, frac(along * 0.9 + _Time.y * 0.25));
                    float edge = smoothstep(-0.32 - sa, -0.32 + sa, sd) * (1 - smoothstep(-0.14 - sa, -0.14 + sa, sd));
                    float n = CR_Fbm(p * 0.35 + _Time.y * 0.05);
                    a = 0.16 + n * 0.10;
                    a = lerp(a, 0.85, edge * dash);
                }
                else
                {
                    float d = -i.os.y;
                    a = 0.14 * (1 - saturate(d / _CliffH));
                }
                float3 amb = dot(_CR_Ambient.rgb, 1) > 0.01 ? _CR_Ambient.rgb : 1;
                c *= lerp(float3(1,1,1), amb, 0.6);
                return half4(c, a * _Alpha);
            }
            ENDHLSL
        }
    }
}
