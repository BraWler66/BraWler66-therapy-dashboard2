Shader "Lumora/Sky" {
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
      #include "Shore.hlsl"

      Frag vert(Mesh0 v) {
        Frag o = begin(v);
        o.normal = flipz(v.pos); o.pos = o.normal * 900.0 + eye();
        PLACE(o);
        return o;
      }
      float4 frag(Frag i, bool front : SV_IsFrontFace) : SV_Target {
        UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);

        float3 d = normalize(i.normal);
        float3 c = sky(d);
        float up = smoothstep(0.0, 0.16, d.y);
        float dark = 1.0 - smoothstep(0.05, 0.5, _Dawn);
        if (dark > 0.0 && d.y > 0.0) {
          float lat = asin(d.y);
          float2 g = float2(atan2(d.x, -d.z), lat) * 95.0;
          g.x *= cos(lat);
          float band = dot(d, normalize(float3(0.75, 0.52, 0.42))) * 3.2; band = exp(-band * band);
          float2 cell = floor(g);
          float r = hash(cell);
          float2 at = float2(hash(cell + 7.1), hash(cell + 3.7)) * 0.6 + 0.2;
          float size = 0.05 + 0.13 * pow(hash(cell + 1.3), 6.0);
          float star = step(0.90 - 0.10 * band, r) * smoothstep(size, 0.0, length(g - cell - at));
          star *= 0.55 + 0.45 * sin(_Clock * (0.6 + 2.0 * hash(cell + 9.0)) + r * 90.0);
          c += dark * up * star * lerp(float3(1.0, 0.82, 0.68), float3(0.72, 0.95, 1.0), hash(cell + 5.0)) * 1.25;
          c += dark * up * band * float3(0.055, 0.080, 0.090) * (0.35 + fbm(d.xy * 7.0 + d.z * 4.0));
        }
        float m = max(dot(d, _MoonDir), 1e-4);
        c += (1.0 - smoothstep(0.3, 0.85, _Dawn)) * (float3(0.90, 0.97, 0.93) * smoothstep(0.99955, 0.99968, m) * (0.8 + 0.2 * noise(d.xy * 240.0)) + float3(0.10, 0.17, 0.17) * pow(m, 60.0));
        float s = dot(d, _SunDir);
        c += float3(1.0, 0.92, 0.75) * 1.6 * smoothstep(0.99905, 0.99945, s) * smoothstep(0.3, 0.6, _Dawn);
        if (d.y > 0.015) {
          float2 q = d.xz / (d.y + 0.10);
          float k = fbm(float2(q.x * 0.55, q.y * 1.7) + float2(_Clock * 0.006, 0.0) + noise(q * 0.6) * 0.7);
          k = smoothstep(0.50, 0.86, k) * smoothstep(0.015, 0.12, d.y) * (1.0 - smoothstep(0.55, 0.95, d.y));
          float near = max(s, 0.0); near = near * near * near;
          float3 glow = lerp(float3(0.030, 0.062, 0.075), lerp(float3(0.46, 0.25, 0.27), float3(1.0, 0.50, 0.28), near), smoothstep(0.05, 0.5, _Dawn));
          glow = lerp(glow, lerp(float3(0.95, 0.86, 0.82), float3(1.0, 0.91, 0.76), near), smoothstep(0.55, 1.0, _Dawn));
          c = lerp(c, glow, k * 0.72);
        }
        float halo = max(dot(d, normalize(_Noor - eye())), 1e-4);
        c += float3(1.0, 0.50, 0.30) * _NoorGlow * (0.11 * pow(halo, 160.0) + 0.05 * pow(halo, 24.0)) * (1.0 - 0.7 * _Dawn);
        return finish(c, 1.0, i.clip);
      }
      ENDHLSL
    }
  }
}
