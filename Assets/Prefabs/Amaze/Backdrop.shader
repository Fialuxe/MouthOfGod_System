// 空の代わりの、2 色と網点の背景です。印刷物のように、境目を点の大きさで混ぜます。
Shader "MouthOfGod/Amaze/Backdrop"
{
    Properties
    {
        _Top ("上の色", Color) = (1, 0.8, 0.1, 1)
        _Bottom ("下の色", Color) = (1, 0.45, 0.3, 1)
        _Horizon ("境目の高さ", Range(-1, 1)) = 0
        _Blend ("境目の幅", Range(0.01, 2)) = 0.7
        _Dots ("点の細かさ", Float) = 60
    }

    SubShader
    {
        Tags { "RenderType" = "Background" "Queue" = "Background" "PreviewType" = "Skybox" }
        Cull Off
        ZWrite Off

        Pass
        {
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            half4 _Top;
            half4 _Bottom;
            float _Horizon;
            float _Blend;
            float _Dots;

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 direction : TEXCOORD0;
            };

            Varyings Vert(float4 positionOS : POSITION)
            {
                Varyings output;
                output.positionCS = TransformObjectToHClip(positionOS.xyz);
                output.direction = positionOS.xyz;
                return output;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                float up = normalize(input.direction).y;
                float mixing = saturate((up - _Horizon) / _Blend + 0.5);

                // 点は画面に貼り付けます。空に貼ると、カメラが回ったときにちらつきます。
                float2 pixel = input.positionCS.xy / _ScreenParams.y * _Dots;
                float2 cell = float2(pixel.x + pixel.y, pixel.x - pixel.y) * 0.7071;
                float distanceToDot = length(frac(cell) - 0.5);
                float radius = mixing * 0.75;
                float edge = fwidth(cell.x) * 0.8 + 0.001;
                float dot = smoothstep(radius + edge, radius - edge, distanceToDot);
                return lerp(_Bottom, _Top, dot);
            }
            ENDHLSL
        }
    }
}
