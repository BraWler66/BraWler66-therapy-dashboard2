Shader "Lumora/Stream" {
  Properties {  }
  SubShader {
    Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Transparent" "Queue"="Transparent-50" }
    Pass {
      Blend SrcAlpha OneMinusSrcAlpha ZWrite Off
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

        float3 away = eye() - i.pos;
        float far = length(away);
        float3 v = away / far;
        float across = i.pos.z - bed(i.pos.x), bank = 0.92 - abs(across);
        float2 p = float2(i.pos.x + _Clock * 0.34, across * 1.6);
        float a = noise(p * float2(2.2, 4.0)), b = noise(p * float2(5.0, 8.0) + float2(_Clock * 0.4, 3.0));
        float e = 0.04;
        float ax = noise((p + float2(e, 0.0)) * float2(2.2, 4.0)), az = noise((p + float2(0.0, e)) * float2(2.2, 4.0));
        float3 n = normalize(float3((a - ax) * 1.5, 1.0, (a - az) * 1.5) + float3(b - 0.5, 0.0, 0.5 - b) * 0.10);
        float3 r = reflect(-v, n); r.y = abs(r.y);
        float2 q = r.xz / (r.y + 0.35);
        float3 mirror = lerp(air(r), float3(0.20, 0.31, 0.14), smoothstep(0.35, 0.6, fbm(q * 2.6)) * 0.8);
        float fresnel = 0.05 + 0.80 * pow(1.0 - saturate(dot(n, v)), 4.0);
        float light = dapple(i.pos);
        float3 body = lerp(float3(0.25, 0.23, 0.13), float3(0.05, 0.12, 0.09), smoothstep(0.0, 0.7, bank)) * (0.7 + 0.8 * light);
        float3 c = lerp(body, mirror, fresnel);
        c += float3(1.0, 0.85, 0.55) * pow(saturate(dot(r, _SunDir)), 240.0) * light * 2.2;
        float foam = smoothstep(0.62, 0.80, a * 0.6 + b * 0.5) * smoothstep(0.30, 0.0, bank) * 0.55;
        c = lerp(c, float3(0.86, 0.90, 0.82), foam);
        return finish(mist(c, i.pos), smoothstep(0.0, 0.10, bank) * lerp(0.62, 0.97, saturate(fresnel + smoothstep(0.1, 0.8, bank) * 0.6)), i.clip);
      }
      ENDHLSL
    }
  }
}
