Shader "Lumora/Plant" {
  Properties {  }
  SubShader {
    Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
    Pass {
      Cull Off
      HLSLPROGRAM
      #pragma target 3.5
      #pragma vertex vert
      #pragma fragment frag
      #pragma multi_compile_instancing
      #include "Shore.hlsl"

      Frag vert(Mesh0 v) {
        Frag o = begin(v);

        float3 root = flipz(float3(UNITY_MATRIX_M._m03, UNITY_MATRIX_M._m13, UNITY_MATRIX_M._m23));
        float phase = root.x * 0.7 + root.z * 0.4, bend = v.colour.a;
        float gust = 0.6 + 0.4 * sin(_Clock * 0.31 + phase * 0.2);
        o.pos.x += bend * gust * (0.10 * sin(_Clock * 1.1 + phase + o.pos.y * 0.6) + 0.025 * sin(_Clock * 3.7 + o.pos.x * 3.0 + o.pos.z * 2.0));
        o.pos.y += bend * gust * 0.06 * sin(_Clock * 1.4 + phase + o.pos.x * 0.8);
        PLACE(o);
        return o;
      }
      float4 frag(Frag i, bool front : SV_IsFrontFace) : SV_Target {
        UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);

        float3 n = normalize(i.normal) * (front ? 1.0 : -1.0);
        float3 c = i.colour.rgb * lightOn(i.pos, n);
        float3 v = normalize(i.pos - eye());
        c += i.colour.rgb * float3(1.6, 0.9, 0.4) * pow(max(dot(v, _SunDir), 1e-4), 6.0) * smoothstep(0.3, 0.8, _Dawn);
        return finish(haze(c, i.pos), 1.0, i.clip);
      }
      ENDHLSL
    }
  }
}
