// 部屋の上に広がる、和紙のような白い空です。地平を霞の色にして、砂の果てとつなげます。
Shader "MouthOfGod/Paper Sky"
{
    Properties
    {
        _Horizon ("地平の色", Color) = (0.96, 0.95, 0.92, 1)
        _Zenith ("天の色", Color) = (0.80, 0.87, 0.93, 1)
        _Power ("広がり", Range(0.2, 4)) = 1.1
    }
    SubShader
    {
        Tags { "Queue"="Background" "RenderType"="Background" "PreviewType"="Skybox" }
        Cull Off ZWrite Off
        Pass
        {
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            half4 _Horizon, _Zenith; float _Power;
            struct A { float4 v : POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct V { float4 p : SV_POSITION; float3 d : TEXCOORD0; UNITY_VERTEX_OUTPUT_STEREO };
            V vert(A i) { V o; UNITY_SETUP_INSTANCE_ID(i); UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o); o.p = TransformObjectToHClip(i.v.xyz); o.d = i.v.xyz; return o; }
            half4 frag(V i) : SV_Target { return lerp(_Horizon, _Zenith, pow(saturate(normalize(i.d).y), _Power)); }
            ENDHLSL
        }
    }
}
