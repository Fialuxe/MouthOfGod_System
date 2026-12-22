// 字幕の巻物の軸です。巻いた紙と、黒塗りの軸の先を描きます。
// 部屋の明るさで字幕が暗くならないよう、光の向きは見る人から見て左上に決めています。
Shader "MouthOfGod/Subtitle Rod"
{
    Properties
    {
        _PaperColor ("紙の色（黒塗りの部品では使いません）", Color) = (0.98, 0.89, 0.755, 1)
        _SilkColor ("縁の布の色", Color) = (0.77, 0.22, 0.16, 1)
        _GoldColor ("金の線の色", Color) = (0.89, 0.70, 0.41, 1)
        _SilkMeters ("縁の布の幅（m）", Float) = 0.0028
        _GoldMeters ("金の線の幅（m）", Float) = 0.0012
        _Gloss ("つや", Range(0, 1)) = 0
        [Toggle] _IsRoll ("巻いた紙として描く", Float) = 1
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
            CBUFFER_START(UnityPerMaterial)
                half4 _PaperColor, _SilkColor, _GoldColor;
                float _SilkMeters, _GoldMeters, _Gloss, _IsRoll, _Alpha;
            CBUFFER_END
            struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; half4 color : COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings { float4 positionCS : SV_POSITION; float3 normalVS : TEXCOORD0; float2 edge : TEXCOORD1; half4 color : COLOR; UNITY_VERTEX_OUTPUT_STEREO };
            Varyings vert(Attributes v)
            {
                Varyings o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.positionCS = TransformObjectToHClip(v.positionOS.xyz);
                o.normalVS = TransformWorldToViewDir(TransformObjectToWorldNormal(v.normalOS));
                float height = length(TransformObjectToWorldDir(float3(0, 1, 0), false));
                o.edge = float2(v.positionOS.y * height, height * 0.5);
                o.color = v.color;
                return o;
            }
            half4 frag(Varyings i) : SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                float3 n = normalize(i.normalVS), light = normalize(float3(-0.45, 0.35, 0.82));
                half lit = saturate(dot(n, light));
                half3 base = i.color.rgb;
                if (_IsRoll > 0.5)
                    base = SilkBorder(_PaperColor.rgb, _SilkColor.rgb, _GoldColor.rgb, i.edge.y - abs(i.edge.x), _SilkMeters, _GoldMeters, max(fwidth(i.edge.x), 1e-5) * 0.7);
                half3 color = base * (0.34 + 0.72 * lit) + _Gloss * pow(lit, 24);
                return half4(color, _Alpha);
            }
            ENDHLSL
        }
    }
}
