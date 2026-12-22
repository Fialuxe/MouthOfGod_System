// 白砂に、熊手で引いた罫線（枯山水の砂紋）を描きます。台のまわりだけ、線が台を囲む輪になります。
Shader "MouthOfGod/Raked Sand"
{
    Properties
    {
        _SandColor ("砂の色", Color) = (0.93, 0.91, 0.87, 1)
        _LineColor ("線の谷の色", Color) = (0.62, 0.58, 0.54, 1)
        _FarColor ("遠くの霞の色", Color) = (0.96, 0.95, 0.92, 1)
        _Spacing ("線の間隔 (m)", Range(0.03, 0.4)) = 0.14
        _LineStrength ("線の濃さ", Range(0, 1)) = 0.42
        _Island ("台の中心 XZ と、半分の大きさ XZ", Vector) = (0, -0.298, 0.64, 0.35)
        _RingWidth ("輪の幅 (m)", Range(0, 2)) = 0.66
        _FadeStart ("霞み始める距離 (m)", Float) = 2.5
        _FadeEnd ("霞みきる距離 (m)", Float) = 11
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _SandColor, _LineColor, _FarColor;
                float4 _Island;
                float _Spacing, _LineStrength, _RingWidth, _FadeStart, _FadeEnd;
            CBUFFER_END

            struct Attributes { float4 positionOS : POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings { float4 positionCS : SV_POSITION; float3 positionWS : TEXCOORD0; UNITY_VERTEX_OUTPUT_STEREO };

            Varyings vert(Attributes v)
            {
                Varyings o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.positionWS = TransformObjectToWorld(v.positionOS.xyz);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                return o;
            }

            float hash(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }
            float noise(float2 p)
            {
                float2 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f);
                return lerp(lerp(hash(i), hash(i + float2(1, 0)), f.x), lerp(hash(i + float2(0, 1)), hash(i + 1), f.x), f.y);
            }

            // 台の縁までの距離です。台の中はマイナスです。
            float islandDistance(float2 p)
            {
                float2 q = abs(p - _Island.xy) - _Island.zw + 0.12;
                return length(max(q, 0)) + min(max(q.x, q.y), 0) - 0.12;
            }

            // 溝の断面です。x: 高さ 0〜1、y: 傾き。1 ピクセルに線が何本も入る遠くでは、平らにして、ちらつきを止めます。
            float2 groove(float d, float width)
            {
                float phase = d / _Spacing * 6.2831853;
                float keep = saturate(1.35 - 2.4 * width / _Spacing);
                float h = 0.5 + 0.5 * cos(phase);
                return float2(lerp(0.62, sqrt(h), keep), -sin(phase) * keep);
            }

            half4 frag(Varyings i) : SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                float2 p = i.positionWS.xz;
                float wobble = (noise(p * 2.3) - 0.5) * 0.012; // 人の手で引いた揺れです。
                float ringD = islandDistance(p);
                float2 ringDir = normalize(float2(islandDistance(p + float2(0.002, 0)) - ringD, islandDistance(p + float2(0, 0.002)) - ringD) + 1e-6);
                float2 fw = fwidth(p);
                float2 straight = groove(p.x + wobble, fw.x);
                float2 ring = groove(ringD + wobble, dot(abs(ringDir), fw));
                float inRing = step(ringD, _RingWidth);
                float2 g = lerp(straight, ring, inRing);
                float2 dir = lerp(float2(1, 0), ringDir, inRing);

                float grain = noise(p * 420) * saturate(1 - max(fw.x, fw.y) * 260);
                float3 n = normalize(float3(-g.y * dir.x * 0.26 + (grain - 0.5) * 0.16, 1, -g.y * dir.y * 0.26));
                Light light = GetMainLight(TransformWorldToShadowCoord(i.positionWS));
                half lit = saturate(dot(n, light.direction)) * light.shadowAttenuation;

                half3 sand = lerp(_LineColor.rgb, _SandColor.rgb, lerp(1, g.x, _LineStrength)) * (1 - 0.05 * grain);
                half3 color = sand * (0.62 + 0.46 * lit);
                float far = smoothstep(_FadeStart, _FadeEnd, distance(p, _WorldSpaceCameraPos.xz));
                return half4(lerp(color, _FarColor.rgb, far), 1);
            }
            ENDHLSL
        }
    }
}
