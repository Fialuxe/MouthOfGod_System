// 字幕の巻物の紙です。朱の布と金の線の縁、軸の近くの丸み、落ちる影も描きます。
Shader "MouthOfGod/Subtitle Paper"
{
    Properties
    {
        _MainTex ("紙の絵", 2D) = "white" {}
        _TextureMeters ("紙の絵 1 枚の大きさ（m）", Float) = 0.22
        _PaperColor ("紙の色", Color) = (0.98, 0.89, 0.755, 1)
        _SilkColor ("縁の布の色", Color) = (0.77, 0.22, 0.16, 1)
        _GoldColor ("金の線の色", Color) = (0.89, 0.70, 0.41, 1)
        _SilkMeters ("縁の布の幅（m）", Float) = 0.0028
        _GoldMeters ("金の線の幅（m）", Float) = 0.0012
        _CurlMeters ("軸の近くで紙が丸まる幅（m）", Float) = 0.016
        _ShadowColor ("影の色", Color) = (0.13, 0.08, 0.05, 0.42)
        _ShadowMeters ("影のぼけ（m）", Float) = 0.012
        [HideInInspector] _Size ("紙の幅・高さ・外側の余白（m）", Vector) = (0.4, 0.05, 0.02, 0)
        [HideInInspector] _Alpha ("濃さ", Range(0, 1)) = 1
        [HideInInspector] _ZTest ("奥行きの比べ方（部品が決めます）", Float) = 8
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "Queue"="Overlay" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Cull Back ZWrite Off ZTest [_ZTest] Blend SrcAlpha OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "SubtitleSilk.hlsl"
            TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
            CBUFFER_START(UnityPerMaterial)
                float4 _MainTex_ST, _Size;
                half4 _PaperColor, _SilkColor, _GoldColor, _ShadowColor;
                float _TextureMeters, _SilkMeters, _GoldMeters, _CurlMeters, _ShadowMeters, _Alpha;
            CBUFFER_END
            struct Attributes { float4 positionOS : POSITION; float2 uv : TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings { float4 positionCS : SV_POSITION; float2 p : TEXCOORD0; UNITY_VERTEX_OUTPUT_STEREO };
            Varyings vert(Attributes v)
            {
                Varyings o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.p = (v.uv - 0.5) * (_Size.xy + 2 * _Size.z);
                o.positionCS = TransformObjectToHClip(v.positionOS.xyz);
                return o;
            }
            float BoxDistance(float2 p, float2 halfSize)
            {
                float2 d = abs(p) - halfSize;
                return length(max(d, 0)) + min(max(d.x, d.y), 0);
            }
            half4 frag(Varyings i) : SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                float2 halfSize = _Size.xy * 0.5;
                float pixel = max(fwidth(i.p.y), 1e-5) * 0.7;
                half grain = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.p / _TextureMeters).r;
                half3 color = SilkBorder(_PaperColor.rgb, _SilkColor.rgb, _GoldColor.rgb, halfSize.y - abs(i.p.y), _SilkMeters, _GoldMeters, pixel) * grain;
                // 軸の手前で紙が持ち上がるので、まず明るくなり、軸の際で影に入ります。
                float curl = saturate(1 - (halfSize.x - abs(i.p.x)) / _CurlMeters);
                color *= 1 + 0.05 * sin(curl * 3.14159) - 0.42 * curl * curl * curl;
                half paper = smoothstep(pixel, -pixel, BoxDistance(i.p, halfSize));
                float outside = BoxDistance(i.p + float2(0, _ShadowMeters * 0.35), halfSize - _ShadowMeters * 0.3);
                half shadow = _ShadowColor.a * pow(saturate(1 - outside / _ShadowMeters), 2);
                half alpha = paper + shadow * (1 - paper);
                return half4(lerp(_ShadowColor.rgb, color, paper / max(alpha, 1e-4)), alpha * _Alpha);
            }
            ENDHLSL
        }
    }
}
