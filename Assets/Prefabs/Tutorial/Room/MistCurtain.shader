// 体験者の頭を包む霞です。まだらに濃くなり、最後は一面の白になります。
Shader "MouthOfGod/Mist Curtain"
{
    Properties
    {
        _Color ("霞の色", Color) = (0.97, 0.96, 0.93, 1)
        _Amount ("濃さ（部品が決めます）", Range(0, 1)) = 0
        _Scale ("むらの細かさ", Range(0.5, 8)) = 2.2
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "Queue"="Overlay" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Cull Front ZWrite Off ZTest Always Blend SrcAlpha OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
                half4 _Color; float _Amount, _Scale;
            CBUFFER_END
            struct Attributes { float4 positionOS : POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings { float4 positionCS : SV_POSITION; float3 dir : TEXCOORD0; float outside : TEXCOORD1; UNITY_VERTEX_OUTPUT_STEREO };
            Varyings vert(Attributes v)
            {
                Varyings o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                float3 ws = TransformObjectToWorld(v.positionOS.xyz);
                o.dir = v.positionOS.xyz;
                float radius = length(TransformObjectToWorldDir(float3(0.5, 0, 0), false));
                o.outside = distance(_WorldSpaceCameraPos, TransformObjectToWorld(float3(0, 0, 0))) - radius * 0.6;
                o.positionCS = TransformWorldToHClip(ws);
                return o;
            }
            float hash(float3 p) { p = frac(p * 0.3183099 + 0.1); p *= 17; return frac(p.x * p.y * p.z * (p.x + p.y + p.z)); }
            float noise(float3 x)
            {
                float3 i = floor(x), f = frac(x); f = f * f * (3 - 2 * f);
                return lerp(lerp(lerp(hash(i), hash(i + float3(1,0,0)), f.x), lerp(hash(i + float3(0,1,0)), hash(i + float3(1,1,0)), f.x), f.y),
                            lerp(lerp(hash(i + float3(0,0,1)), hash(i + float3(1,0,1)), f.x), lerp(hash(i + float3(0,1,1)), hash(i + 1), f.x), f.y), f.z);
            }
            half4 frag(Varyings i) : SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                clip(-i.outside); // 外から撮るカメラには、白い球として写しません。
                float3 d = normalize(i.dir) * _Scale + float3(0, -_Time.y * 0.12, _Time.y * 0.08);
                float n = noise(d) * 0.55 + noise(d * 2.1) * 0.3 + noise(d * 4.3) * 0.15;
                float a = smoothstep(n - 0.25, n + 0.25, _Amount * 1.5 - 0.25);
                return half4(_Color.rgb, saturate(a));
            }
            ENDHLSL
        }
    }
}
