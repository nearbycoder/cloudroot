Shader "Cloudroot/SpriteAdd"
{
    // Additive glow sprite (light pools, halos). Not darkened by night.
    Properties
    {
        [PerRendererData] _MainTex ("Sprite", 2D) = "white" {}
        _Intensity ("Intensity", Float) = 1
    }
    SubShader
    {
        Tags { "Queue"="Transparent" "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "IgnoreProjector"="True" "PreviewType"="Plane" }
        Blend One One
        ZWrite Off ZTest Always Cull Off
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
            CBUFFER_START(UnityPerMaterial) half _Intensity; CBUFFER_END
            struct A { float4 pos : POSITION; float4 col : COLOR; float2 uv : TEXCOORD0; };
            struct V { float4 pos : SV_POSITION; half4 col : COLOR; float2 uv : TEXCOORD0; };

            // SpriteRenderer colour arrives via unity_SpriteColor (URP), Line/Particle colours via vertex colour.
            half4 CR_SpriteTint(half4 vcol) { float4 sc = unity_SpriteColor; if (dot(abs(sc), 1) < 1e-5) sc = 1; return vcol * (half4)sc; }
            V vert (A i) { V o; o.pos = TransformObjectToHClip(i.pos.xyz); o.col = CR_SpriteTint(i.col); o.uv = i.uv; return o; }
            half4 frag (V i) : SV_Target
            {
                half4 t = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv);
                return half4(t.rgb * i.col.rgb * t.a * i.col.a * _Intensity, 0);
            }
            ENDHLSL
        }
    }
}
