Shader "Lumora/Canopy" {
  Properties {  }
  SubShader {
    Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Background" "Queue"="Geometry+400" }
    Pass {
      Cull Off ZWrite Off
      HLSLPROGRAM
      #pragma target 3.5
      #pragma vertex vert
      #pragma fragment frag
      #pragma multi_compile_instancing
      #include "Forest.hlsl"

      Frag vert(Mesh0 v) {
        Frag o = begin(v);
        o.normal = flipz(v.pos); o.pos = o.normal * 900.0 + eye();
        PLACE(o);
        return o;
      }
      float4 frag(Frag i, bool front : SV_IsFrontFace) : SV_Target {
        UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);

        float3 d = normalize(i.normal);
        float3 c = air(d);
        // Blurred crowns, denser overhead
        float2 q = d.xz / (abs(d.y) + 0.35);
        float leaves = fbm(q * 5.0 + float2(_Clock * 0.012, 0.0)), big = fbm(q * 1.9 + 9.0);
        float cover = smoothstep(0.32, 0.62, leaves * 0.55 + big * 0.60) * smoothstep(0.10, 0.45, d.y);
        float3 green = lerp(float3(0.13, 0.22, 0.11), float3(0.42, 0.58, 0.20), leaves);
        green += float3(0.9, 0.75, 0.30) * pow(max(dot(d, _SunDir), 1e-4), 4.0) * leaves * 0.7;
        c = lerp(c, green * (0.7 + 0.3 * _Settle), cover * 0.88);
        return finish(c, 1.0, i.clip);
      }
      ENDHLSL
    }
  }
}
