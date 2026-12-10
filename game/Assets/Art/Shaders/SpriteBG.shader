Shader "Cloudroot/SpriteBG"
{
    // Background cloud sprites drawn under the islands (before opaque geometry).
    // Tinted by the time-of-day cloud colours.
    Properties
    {
        [PerRendererData] _MainTex ("Sprite", 2D) = "white" {}
    }
    SubShader
    {
        Tags { "Queue"="Geometry-400" "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "IgnoreProjector"="True" "PreviewType"="Plane" }
        Blend One OneMinusSrcAlpha
        ZWrite Off ZTest Always Cull Off
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
            float4 _CR_CloudLit, _CR_CloudShade;
            struct A { float4 pos : POSITION; float4 col : COLOR; float2 uv : TEXCOORD0; };
            struct V { float4 pos : SV_POSITION; half4 col : COLOR; float2 uv : TEXCOORD0; };

            // SpriteRenderer colour arrives via unity_SpriteColor (URP), Line/Particle colours via vertex colour.
            half4 CR_SpriteTint(half4 vcol) { float4 sc = unity_SpriteColor; if (dot(abs(sc), 1) < 1e-5) sc = 1; return vcol * (half4)sc; }
            V vert (A i) { V o; o.pos = TransformObjectToHClip(i.pos.xyz); o.col = CR_SpriteTint(i.col); o.uv = i.uv; return o; }
            half4 frag (V i) : SV_Target
            {
                half4 t = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv);
                float3 lit = dot(_CR_CloudLit.rgb, 1) > 0.01 ? _CR_CloudLit.rgb : float3(1,1,1);
                float3 sh = dot(_CR_CloudShade.rgb, 1) > 0.01 ? _CR_CloudShade.rgb : float3(0.85,0.89,0.98);
                // white areas take the lit colour, shaded areas lean to the shade colour
                float l = dot(t.rgb, float3(0.333, 0.333, 0.334));
                float3 c = lerp(sh * l, lit, smoothstep(0.82, 1.0, l)) * i.col.rgb;
                half a = t.a * i.col.a;
                return half4(c * a, a);
            }
            ENDHLSL
        }
    }
}
