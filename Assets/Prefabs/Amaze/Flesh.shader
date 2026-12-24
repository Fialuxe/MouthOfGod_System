// 神の口の、濡れた肉と歯のシェーダーです。
// 口の外側は太陽で照らします。内側は、開いた唇から入る光だけで照らすので、閉じると暗くなります。
Shader "MouthOfGod/Amaze/Flesh"
{
    Properties
    {
        _BaseColor ("明るい所の色", Color) = (1, 0.3, 0.35, 1)
        _DeepColor ("暗い所の色", Color) = (0.35, 0.02, 0.08, 1)
        _Wet ("濡れたつや", Range(0, 2)) = 1
        _Bumps ("でこぼこの細かさ", Float) = 40
        _BumpDepth ("でこぼこの深さ", Range(0, 1)) = 0.2
        _Glow ("自分で光る色", Color) = (0, 0, 0, 0)
        [Enum(Never, 0, BehindLips, 1, Always, 2)] _HideBack ("外から見たとき、唇の輪の外を消す", Float) = 0
    }

    SubShader
    {
        Tags { "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" "Queue" = "Geometry" }
        Cull Off

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

        CBUFFER_START(UnityPerMaterial)
        half4 _BaseColor;
        half4 _DeepColor;
        half4 _Glow;
        float _Wet;
        float _Bumps;
        float _BumpDepth;
        float _HideBack;
        CBUFFER_END

        // GodMouth が毎フレーム入れます。口の座標は、唇が z = 0、のどが負です。
        float4x4 _WorldToMouth;
        float _MouthOpen;
        float _InnerLight;
        float4 _LipOpening; // 唇の輪の、半分の幅と半分の高さです。

        struct Attributes
        {
            float4 positionOS : POSITION;
            float3 normalOS : NORMAL;
            float2 uv : TEXCOORD0; // x は、唇で 0、口の中の筒で 1 です。
        };

        struct Varyings
        {
            float4 positionCS : SV_POSITION;
            float3 positionWS : TEXCOORD0;
            float3 normalWS : TEXCOORD1;
            float3 positionOS : TEXCOORD2;
            float cavity : TEXCOORD3;
        };

        Varyings Vert(Attributes input)
        {
            Varyings output;
            output.positionWS = TransformObjectToWorld(input.positionOS.xyz);
            output.positionCS = TransformWorldToHClip(output.positionWS);
            output.normalWS = TransformObjectToWorldNormal(input.normalOS);
            output.positionOS = input.positionOS.xyz;
            output.cavity = input.uv.x;
            return output;
        }

        // 外から見たとき、口の中の部品は、唇の輪の内側だけに見せます。
        // 隠さないと、筒や歯ぐきの裏が、唇のまわりにはみ出して見えます。
        bool IsOutsideLips(float3 local)
        {
            float3 eye = mul(_WorldToMouth, float4(_WorldSpaceCameraPos, 1)).xyz;
            if (_HideBack < 0.5 || eye.z < 0.2)
            {
                return false;
            }

            float3 ray = local - eye;
            float2 crossing = eye.xy + ray.xy * ((0.1 - eye.z) / ray.z);
            float2 edge = crossing / (_LipOpening.xy + 0.045);
            return dot(edge, edge) > 1;
        }

        void HideOutsideLips(float3 local, float cavity)
        {
            if ((cavity > 0.02 || _HideBack > 1.5) && IsOutsideLips(local))
            {
                discard;
            }
        }
        ENDHLSL

        Pass
        {
            Tags { "LightMode" = "UniversalForward" }
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag

            float Hash(float3 p)
            {
                p = frac(p * 0.3183099 + 0.1);
                p *= 17.0;
                return frac(p.x * p.y * p.z * (p.x + p.y + p.z));
            }

            float Noise(float3 x)
            {
                float3 i = floor(x);
                float3 f = frac(x);
                f = f * f * (3.0 - 2.0 * f);
                return lerp(
                    lerp(lerp(Hash(i), Hash(i + float3(1, 0, 0)), f.x),
                         lerp(Hash(i + float3(0, 1, 0)), Hash(i + float3(1, 1, 0)), f.x), f.y),
                    lerp(lerp(Hash(i + float3(0, 0, 1)), Hash(i + float3(1, 0, 1)), f.x),
                         lerp(Hash(i + float3(0, 1, 1)), Hash(i + float3(1, 1, 1)), f.x), f.y), f.z);
            }

            half4 Frag(Varyings input) : SV_Target
            {
                float3 local = mul(_WorldToMouth, float4(input.positionWS, 1)).xyz;
                HideOutsideLips(local, input.cavity);
                float3 view = GetWorldSpaceNormalizeViewDir(input.positionWS);
                float3 normal = normalize(input.normalWS);
                normal = dot(normal, view) < 0 ? -normal : normal;

                float3 p = input.positionOS * _Bumps;
                float3 bump = float3(Noise(p), Noise(p + 31.7), Noise(p + 73.1)) - 0.5;
                float3 bumped = normalize(normal + bump * _BumpDepth);

                float inside = IsOutsideLips(local) ? 0 : smoothstep(0.14, -0.02, local.z);

                Light sun = GetMainLight();
                float wrap = saturate(dot(bumped, sun.direction) * 0.5 + 0.5);
                half3 outer = lerp(_DeepColor.rgb, _BaseColor.rgb, smoothstep(0.15, 0.8, wrap));

                // 口は回転と一様な拡大だけなので、転置が逆の回転になります。
                float3 opening = normalize(_WorldToMouth[2].xyz);
                float reach = exp(min(local.z, 0) * 1.7) * _MouthOpen + _InnerLight;
                float3 toOpening = normalize(float3(0, 0, 0.35) - local);
                float3 localNormal = normalize(mul((float3x3)_WorldToMouth, bumped));
                float facing = 0.5 + 0.5 * saturate(dot(localNormal, toOpening) * 0.7 + 0.3);

                // 光の輪から離れた頬の奥ほど暗くし、丸い洞窟に見せます。
                float corner = 1 - 0.85 * smoothstep(0.3, 0.72, length(local.xy * float2(1, 1.15)));
                half3 inner = lerp(_DeepColor.rgb * 0.05, _DeepColor.rgb, saturate(reach * 2.5 * corner));
                inner = lerp(inner, _BaseColor.rgb, saturate(reach * facing * corner * 1.25 - 0.08));
                inner = lerp(inner, inner * half3(1.0, 0.45, 0.4), saturate(-local.z * 0.45));

                float3 lightDir = normalize(lerp(sun.direction, opening, inside));
                float3 halfway = normalize(lightDir + view);
                float gloss = pow(saturate(dot(bumped, halfway)), 90) + 0.25 * pow(saturate(dot(bumped, halfway)), 14);
                float fresnel = pow(1 - saturate(dot(bumped, view)), 4);
                float lit = lerp(1, saturate(reach), inside);

                half3 color = lerp(outer, inner, inside);
                color += (gloss * 0.9 + fresnel * 0.08) * _Wet * lit * half3(1, 0.93, 0.9);
                color += _Glow.rgb * _Glow.a;
                return half4(color, 1);
            }
            ENDHLSL
        }

        // 陰影（SSAO）が口を透かして村を描かないように、深度と法線も書きます。
        Pass
        {
            Tags { "LightMode" = "DepthOnly" }
            ColorMask R
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            half Frag(Varyings input) : SV_Target
            {
                HideOutsideLips(mul(_WorldToMouth, float4(input.positionWS, 1)).xyz, input.cavity);
                return input.positionCS.z;
            }
            ENDHLSL
        }

        Pass
        {
            Tags { "LightMode" = "DepthNormals" }
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            half4 Frag(Varyings input) : SV_Target
            {
                HideOutsideLips(mul(_WorldToMouth, float4(input.positionWS, 1)).xyz, input.cavity);
                return half4(normalize(input.normalWS), 0);
            }
            ENDHLSL
        }
    }
}
