Shader "Lumora/Shaft" {
  Properties {  }
  SubShader {
    Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Transparent" "Queue"="Transparent" }
    Pass {
      Blend One One ZWrite Off Cull Off
      HLSLPROGRAM
      #pragma target 3.5
      #pragma vertex vert
      #pragma fragment frag
      #pragma multi_compile_instancing
      #include "Forest.hlsl"

      Frag vert(Mesh0 v) {
        Frag o = begin(v);

        PLACE(o);
        return o;
      }
      float4 frag(Frag i, bool front : SV_IsFrontFace) : SV_Target {
        UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);

        float edge = 1.0 - abs(i.uv.x * 2.0 - 1.0);
        float dust = 0.6 + 0.6 * noise(i.pos.xy * 2.2 + float2(_Clock * 0.05, -_Clock * 0.03));
        float near = saturate((length(i.pos - eye()) - 1.2) * 0.35);
        float a = edge * edge * smoothstep(0.0, 0.25, i.uv.y) * (1.0 - smoothstep(0.55, 1.0, i.uv.y)) * dust * near;
        a *= 0.55 + 0.45 * sin(_Clock * 0.23 + i.uv.z * 9.0);
        return float4(SRGBToLinear(float3(1.0, 0.86, 0.58)) * a * 0.16 * (0.5 + 0.5 * _Settle) * _Fade, 1.0);
      }
      ENDHLSL
    }
  }
}
