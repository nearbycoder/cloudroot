Shader "Cloudroot/Sprite"
{
    // Flat 2D sprite: premultiplied alpha, painter's-order sorting (no depth test),
    // 2D day/night ambient + soft point lights, hit flash and glow.
    Properties
    {
        [PerRendererData] _MainTex ("Sprite", 2D) = "white" {}
        _Flash ("Flash", Range(0,1)) = 0
        _FlashColor ("Flash Colour", Color) = (1, 0.97, 0.9, 1)
        _Glow ("Glow (ignores darkness)", Range(0,1)) = 0
        _Fill ("Fill colour amount", Range(0,1)) = 0
        _FillColor ("Fill Colour", Color) = (1,1,1,1)
    }
    SubShader
    {
        Tags { "Queue"="Transparent" "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "IgnoreProjector"="True" "PreviewType"="Plane" "CanUseSpriteAtlas"="True" }
        Blend One OneMinusSrcAlpha
        ZWrite Off ZTest Always Cull Off
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Lighting2D.hlsl"
            #include "Paper.hlsl"
            TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
            float4 _MainTex_TexelSize;
            CBUFFER_START(UnityPerMaterial)
                half _Flash; half4 _FlashColor; half _Glow; half _Fill; half4 _FillColor;
            CBUFFER_END
            struct A { float4 pos : POSITION; float4 col : COLOR; float2 uv : TEXCOORD0; };
            struct V { float4 pos : SV_POSITION; half4 col : COLOR; float2 uv : TEXCOORD0; float3 wp : TEXCOORD1; };

            // SpriteRenderer colour arrives via unity_SpriteColor (URP), Line/Particle colours via vertex colour.
            half4 CR_SpriteTint(half4 vcol) { float4 sc = unity_SpriteColor; if (dot(abs(sc), 1) < 1e-5) sc = 1; return vcol * (half4)sc; }
            V vert (A i)
            {
                V o;
                o.wp = TransformObjectToWorld(i.pos.xyz);
                o.pos = TransformWorldToHClip(o.wp);
                o.col = CR_SpriteTint(i.col); o.uv = i.uv;
                return o;
            }
            half4 frag (V i) : SV_Target
            {
                half4 t = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv);
                half3 c = t.rgb * i.col.rgb;
                c *= CR_Grain(i.uv * _MainTex_TexelSize.zw / 160.0);   // paper fibre travels with the sprite
                c = lerp(c, _FillColor.rgb, _Fill);
                c = CR_Light(c, i.wp, _Glow);
                c = lerp(c, _FlashColor.rgb, _Flash);
                half a = t.a * i.col.a;
                return half4(c * a, a);
            }
            ENDHLSL
        }
    }
}
