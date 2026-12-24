Shader "Lumora/Cosmos" {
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
      #include "Stars.hlsl"

      Frag vert(Mesh0 v) {
        Frag o = begin(v);
        o.normal = flipz(v.pos); o.pos = o.normal * 900.0 + eye();
        PLACE(o);
        return o;
      }
      float4 frag(Frag i, bool front : SV_IsFrontFace) : SV_Target {
        UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);

        float3 d = normalize(i.normal);
        // Mist where sky and water meet, so there is no edge to the world
        float3 c = lerp(cosmos(d, 1.0), float3(0.075, 0.140, 0.195), exp(-abs(d.y) * 26.0) * 0.8);
        return finish(c, 1.0, i.clip);
      }
      ENDHLSL
    }
  }
}
