Shader "Lumora/Sand" {
  Properties {  }
  SubShader {
    Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
    Pass {
      
      HLSLPROGRAM
      #pragma target 3.5
      #pragma vertex vert
      #pragma fragment frag
      #pragma multi_compile_instancing
      #include "Shore.hlsl"

      float rip(float2 p) {
        return (0.5 + 0.5 * sin(p.y * 21.0 + p.x * 4.0 + 11.0 * noise(p * 0.9) + 3.0 * noise(p * 3.1))) * smoothstep(0.25, 0.8, noise(p * 0.6 + 4.0));
      }
      Frag vert(Mesh0 v) {
        Frag o = begin(v);

        PLACE(o);
        return o;
      }
      float4 frag(Frag i, bool front : SV_IsFrontFace) : SV_Target {
        UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);

        float far = length(i.pos - eye());
        float detail = exp(-far * 0.09);
        float above = i.pos.y - seaLevel();
        float wet = 1.0 - smoothstep(0.015, 0.17, above + 0.03 * noise(i.pos.xz * 1.6));
        float2 q = i.pos.xz + 0.35 * noise(i.pos.xz * 1.3);
        float ripple = 0.0, rx = 0.0, rz = 0.0, dry = 1.0 - wet;
        if (detail > 0.03) { ripple = rip(q); rx = rip(q + float2(0.02, 0.0)); rz = rip(q + float2(0.0, 0.02)); }
        float3 n = normalize(i.normal + float3(ripple - rx, 0.0, ripple - rz) * 0.85 * detail * dry);
        float grain = hash(floor(i.pos.xz * 420.0)) - 0.5;
        float3 sand = lerp(float3(0.80, 0.67, 0.53), float3(0.70, 0.57, 0.45), fbm(i.pos.xz * 0.5));
        sand *= 1.0 + grain * 0.22 * exp(-far * 0.35);
        float scrub = smoothstep(1.0, 2.4, i.pos.y + 1.3 * fbm(i.pos.xz * 0.22) - 0.5);
        sand = lerp(sand, lerp(float3(0.10, 0.17, 0.12), float3(0.20, 0.26, 0.15), noise(i.pos.xz * 1.1)), scrub);
        sand *= lerp(1.0, 0.50, wet);
        float3 c = sand * lightOn(i.pos, n);
        float3 v = normalize(eye() - i.pos);
        float fresnel = 0.03 + 0.72 * pow(1.0 - saturate(v.y), 4.0);
        c = lerp(c, sky(reflect(-v, normalize(float3(n.x * 0.3, 1.0, n.z * 0.3)))), wet * fresnel);
        float3 h = normalize(v + lerp(_MoonDir, _SunDir, smoothstep(0.3, 0.6, _Dawn)));
        c += pow(saturate(dot(n, h)), 60.0) * 0.18 * wet;
        return finish(haze(c, i.pos), 1.0, i.clip);
      }
      ENDHLSL
    }
  }
}
