Shader "Cloudroot/IslandShadow"
{
    // The soft drop shadow a paper island casts onto the sky sheet below it (drawn offset down-right,
    // after the sky and background clouds, before the islands themselves).
    Properties
    {
        _Color ("Shadow", Color) = (0.23,0.21,0.38,0.3)
        _Half ("Half size", Float) = 5.5
        _Chamfer ("Corner cut", Float) = 1.8
        _CliffH ("Cliff height", Float) = 1.2
        _KeelH ("Keel depth", Float) = 1.6
        _Soft ("Softness", Float) = 0.35
    }
    SubShader
    {
        Tags { "Queue"="Geometry-300" "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            Cull Back ZWrite Off ZTest Always
            Stencil { Ref 7 Comp NotEqual Pass Replace }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Paper.hlsl"
            CBUFFER_START(UnityPerMaterial) half4 _Color; float _Half, _Chamfer, _CliffH, _KeelH, _Soft; CBUFFER_END
            float4 _CR_Ambient;
            struct A { float4 pos : POSITION; float3 nrm : NORMAL; };
            struct V { float4 pos : SV_POSITION; float3 os : TEXCOORD0; float3 nrm : TEXCOORD1; float seed : TEXCOORD2; };
            V vert (A i)
            {
                V o; o.os = i.pos.xyz; o.nrm = i.nrm; o.pos = TransformObjectToHClip(i.pos.xyz);
                // same seed as the island itself (the shadow object sits under the island's Ground visual)
                float2 org = float2(UNITY_MATRIX_M._m03, UNITY_MATRIX_M._m23) - float2(0.45, 0);
                o.seed = floor(CR_Hash21(floor((org + 0.5) / 7.0) + 0.37) * 97.0);
                return o;
            }
            half4 frag (V i) : SV_Target
            {
                float a;
                if (i.nrm.y > 0.5)
                {
                    float sd = CR_SdOct(i.os.xz, _Half, _Chamfer);
                    a = saturate(-sd / _Soft);
                }
                else
                {
                    float d = -i.os.y;
                    if (d < _CliffH) a = 1;
                    else
                    {
                        float e = d - _CliffH, x = i.os.x;
                        float k = max(CR_Keel(x, -_Half - 0.05, _Half + 0.05, _KeelH * 0.55, i.seed + 31), CR_Keel(x, -_Half * 0.72, _Half * 0.72, _KeelH, i.seed + 37));
                        a = saturate((k - e) / _Soft);
                    }
                }
                float3 amb = dot(_CR_Ambient.rgb, 1) > 0.01 ? _CR_Ambient.rgb : 1;
                // shadows fade a little at night (everything is already dim)
                float lum = dot(amb, float3(0.3, 0.5, 0.2));
                clip(a - 0.003);
                return half4(_Color.rgb, a * _Color.a * lerp(0.55, 1, saturate(lum)));
            }
            ENDHLSL
        }
    }
}
