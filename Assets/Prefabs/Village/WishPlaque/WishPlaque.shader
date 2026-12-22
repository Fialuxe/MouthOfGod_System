// 村人が掲げる絵馬です。木目の上に、欲しい物の絵を墨の縁取りで描きます。
// 本編とチュートリアルで見え方が変わらないよう、光の向きは見る人から見て左上に決めています。
Shader "MouthOfGod/Wish Plaque"
{
    Properties
    {
        _WoodTex ("木目", 2D) = "white" {}
        _WoodColor ("木の色", Color) = (0.96, 0.84, 0.64, 1)
        _InkColor ("縁取りの墨の色", Color) = (0.16, 0.11, 0.09, 1)
        _InkWidth ("縁取りの太さ（絵馬の幅を 1 とする）", Range(0, 0.04)) = 0.012
        _PictureLift ("絵の明るさ", Range(0.5, 2)) = 1.25
        [HideInInspector] _Picture ("絵", 2D) = "black" {}
        [HideInInspector] _PicturePlace ("絵の中心と、幅と高さの半分", Vector) = (0, 0.3, 0, 0)
        [HideInInspector] _Dim ("暗さ", Range(0, 1)) = 0
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Cull Back ZWrite On ZTest LEqual
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            TEXTURE2D(_WoodTex); SAMPLER(sampler_WoodTex);
            TEXTURE2D(_Picture); SAMPLER(sampler_Picture);
                       CBUFFER_START(UnityPerMaterial)
                float4 _WoodTex_ST, _PicturePlace;
                half4 _WoodColor, _InkColor;
                float _InkWidth, _PictureLift, _Dim;
            CBUFFER_END
            struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; half4 color : COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings { float4 positionCS : SV_POSITION; float3 normalVS : TEXCOORD0; float3 p : TEXCOORD1; half4 color : COLOR; UNITY_VERTEX_OUTPUT_STEREO };
            Varyings vert(Attributes v)
            {
                Varyings o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.positionCS = TransformObjectToHClip(v.positionOS.xyz);
                o.normalVS = TransformWorldToViewDir(TransformObjectToWorldNormal(v.normalOS));
                // 表は +Z を向くので、見る人の右は -X です。z には、表の面だけ 1 を入れます。
                o.p = float3(-v.positionOS.x, v.positionOS.y, step(0.9, v.normalOS.z));
                o.color = v.color;
                return o;
            }
            half4 Picture(float2 p)
            {
                float2 uv = (p - _PicturePlace.xy) / max(_PicturePlace.zw * 2, 1e-4) + 0.5;
                half4 c = SAMPLE_TEXTURE2D(_Picture, sampler_Picture, uv);
                c.a *= all(uv > 0 && uv < 1) && _PicturePlace.z > 0;
                return c;
            }
            half4 frag(Varyings i) : SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                half grain = SAMPLE_TEXTURE2D(_WoodTex, sampler_WoodTex, i.p.xy * 0.9).r;
                half3 color = lerp(i.color.rgb, i.color.rgb * _WoodColor.rgb * grain, i.color.a);
                if (i.p.z > 0.5 && i.color.a > 0.5)
                {
                    half4 picture = Picture(i.p.xy);
                    half ink = 0;
                    for (int k = 0; k < 8; k++)
                    {
                        float angle = k * 0.785398;
                        ink = max(ink, Picture(i.p.xy + _InkWidth * float2(cos(angle), sin(angle))).a);
                    }
                    color = lerp(color, _InkColor.rgb, ink * 0.92);
                    color = lerp(color, picture.rgb * _PictureLift * lerp(1, grain, 0.35), picture.a);
                }
                half lit = saturate(dot(normalize(i.normalVS), normalize(float3(-0.45, 0.45, 0.78))));
                color *= (0.42 + 0.72 * lit) * (1 - 0.55 * _Dim);
                return half4(color, 1);
            }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            Cull Back ZWrite On ColorMask R
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
                float4 _WoodTex_ST, _PicturePlace;
                half4 _WoodColor, _InkColor;
                float _InkWidth, _PictureLift, _Dim;
            CBUFFER_END
            struct Attributes { float4 positionOS : POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings { float4 positionCS : SV_POSITION; UNITY_VERTEX_OUTPUT_STEREO };
            Varyings vert(Attributes v)
            {
                Varyings o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.positionCS = TransformObjectToHClip(v.positionOS.xyz);
                return o;
            }
            half frag(Varyings i) : SV_Target { return i.positionCS.z; }
            ENDHLSL
        }
    }
}
