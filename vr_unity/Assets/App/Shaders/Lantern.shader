Shader "Lumora/Lantern" {
  Properties { _Glow ("Glow", Float) = 1 }
  SubShader {
    Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
    Pass {
      
      HLSLPROGRAM
      #pragma target 3.5
      #pragma vertex vert
      #pragma fragment frag
      #pragma multi_compile_instancing
      #include "Common.hlsl"
      float _Glow;
      Frag vert(Mesh0 v) {
        Frag o = begin(v);
        o.normal = v.pos;
        PLACE(o);
        return o;
      }
      float4 frag(Frag i, bool front : SV_IsFrontFace) : SV_Target {
        UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);

        float light = i.colour.r * _Glow;
        if (light < 0.05) return finish(float3(0.105, 0.060, 0.040) * (0.8 + 0.4 * noise(i.pos.xy * 60.0)), 1.0, i.clip); // frame
        float flame = 0.85 + 0.15 * noise(float2(_Clock * 3.0, i.pos.x * 40.0));
        float3 l = i.normal * float3(5.0, 4.0, 5.0);
        float heart = exp(-dot(l, l) * 0.55);
        float rib = smoothstep(0.012, 0.004, min(abs(abs(i.normal.x) - 0.125), abs(abs(i.normal.z) - 0.125)) - 0.002);
        float3 c = lerp(float3(0.95, 0.36, 0.13), float3(1.0, 0.86, 0.58), heart) * flame * light;
        return finish(lerp(c, c * 0.45, rib * 0.5), 1.0, i.clip);
      }
      ENDHLSL
    }
  }
}
