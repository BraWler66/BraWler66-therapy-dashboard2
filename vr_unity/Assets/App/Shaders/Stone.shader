Shader "Lumora/Stone" {
  Properties {  }
  SubShader {
    Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
    Pass {
      
      HLSLPROGRAM
      #pragma target 3.5
      #pragma vertex vert
      #pragma fragment frag
      #pragma multi_compile_instancing
      #include "Stars.hlsl"

      Frag vert(Mesh0 v) {
        Frag o = begin(v);

        PLACE(o);
        return o;
      }
      float4 frag(Frag i, bool front : SV_IsFrontFace) : SV_Target {
        UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);

        float3 n = normalize(i.normal);
        float3 c = float3(0.17, 0.20, 0.22) * (0.65 + 0.6 * fbm(i.pos.xz * 9.0 + i.pos.y * 7.0)) * (0.45 + 0.75 * saturate(n.y)) * float3(0.65, 0.95, 1.1);
        float edge = pow(1.0 - saturate(dot(n, normalize(eye() - i.pos))), 3.0);
        c += float3(0.16, 0.36, 0.40) * edge * 0.5;
        // Wet and dark at the waterline, with starlight caught where it meets the lake
        float above = i.pos.y + 0.32;
        c *= lerp(0.30, 1.0, smoothstep(0.0, 0.16, above));
        c += float3(0.10, 0.24, 0.28) * smoothstep(0.020, 0.0, abs(above - 0.008));
        return finish(c, 1.0, i.clip);
      }
      ENDHLSL
    }
  }
}
