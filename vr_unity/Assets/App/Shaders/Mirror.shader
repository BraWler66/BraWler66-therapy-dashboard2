Shader "Lumora/Mirror" {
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

        float3 away = eye() - i.pos;
        float far = length(away);
        float3 v = away / far;
        // Rings that leave you with each breath out
        float r = length(i.pos.xz);
        float ring = sin(r * 5.5 - _Clock * 1.5) * exp(-r * 0.16) * smoothstep(0.55, 1.1, r);
        float2 g = i.pos.xz / max(r, 0.01) * ring * 0.035 * (0.4 + 0.6 * _Breath);
        g += (float2(noise(i.pos.xz * 1.7 + _Clock * 0.10), noise(i.pos.xz * 1.7 + 31.0 - _Clock * 0.08)) - 0.5) * 0.022 * exp(-far * 0.02);
        float3 n = normalize(float3(-g.x, 1.0, -g.y));
        float3 d = reflect(-v, n); d.y = abs(d.y);
        float fresnel = 0.42 + 0.58 * pow(1.0 - saturate(v.y), 3.0);
        float3 c = cosmos(d, 0.8) * fresnel + float3(0.004, 0.020, 0.030);
        c += float3(0.30, 0.75, 0.72) * pow(saturate(ring), 8.0) * 0.10;
        for (int k = 0; k < 8; k++) {
          float3 to = _Lamps[k].xyz - i.pos;
          c += float3(1.0, 0.62, 0.36) * _Lamps[k].w * (0.03 / (0.10 + dot(to, to)) + 0.6 * pow(saturate(dot(d, normalize(to))), 900.0));
        }
        c = lerp(c, float3(0.075, 0.140, 0.195), 1.0 - exp(-far * 0.012));
        return finish(c, 1.0, i.clip);
      }
      ENDHLSL
    }
  }
}
