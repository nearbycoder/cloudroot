Shader "Cloudroot/GhostIsland"
{
    // A purchasable island: a translucent paper sheet with a dashed "cut here" line around it.
    Properties
    {
        _Tint ("Tint", Color) = (0.92,0.96,1,1)
        _Half ("Half size", Float) = 5.5
        _Chamfer ("Corner cut", Float) = 1.8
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
            #include "Paper.hlsl"
            CBUFFER_START(UnityPerMaterial) half4 _Tint; float _Half, _Chamfer, _CliffH, _Alpha; CBUFFER_END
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
                    float sd = CR_SdOct(p, _Half, _Chamfer);
                    float2 en = CR_OctNormal(p, _Half, _Chamfer);
                    float along = dot(p, float2(-en.y, en.x));
                    float dash = step(0.5, frac(along * 1.6 + _Time.y * 0.35));
                    float edge = CR_AA(sd + 0.34) * CR_AA(-0.2 - sd);
                    float n = CR_Fbm(p * 0.35 + _Time.y * 0.05);
                    a = 0.18 + n * 0.08;
                    a = lerp(a, 0.9, edge * dash);
                    c *= CR_Grain(p * 1.3);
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
