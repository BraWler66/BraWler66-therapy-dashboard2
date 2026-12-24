Shader "Lumora/Sea" {
  Properties {  }
  SubShader {
    Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Transparent" "Queue"="Transparent-50" }
    Pass {
      Blend SrcAlpha OneMinusSrcAlpha
      HLSLPROGRAM
      #pragma target 3.5
      #pragma vertex vert
      #pragma fragment frag
      #pragma multi_compile_instancing
      #include "Shore.hlsl"

      float2 slope(float2 p, float far) {
        float2 g = 0.0;
        float f = 0.9, a = 0.085, angle = 0.6;
        for (int i = 0; i < 5; i++) {
          float2 dir = float2(sin(angle), cos(angle));
          g += dir * a * exp(-far * f * 0.010) * cos(dot(p, dir) * f + _Clock * (0.7 + 0.55 * sqrt(f)) + 2.0 * noise(p * f * 0.23));
          f *= 1.72; a *= 0.86; angle += 2.17;
        }
        return g;
      }
      // A lamp mirrored in moving water stretches into a long streak towards you
      float streak(float3 p, float3 to, float3 v, float2 g, float tight) {
        float3 r = reflect(-v, normalize(float3(-g.x * 0.9, 1.0, -g.y * 0.9)));
        float2 off = float2(dot(r - to, normalize(float3(to.z, 0.0, -to.x))), (r.y - to.y) * 0.32);
        return exp(-dot(off, off) * tight) * smoothstep(0.0, 0.35, dot(r.xz, to.xz));
      }
      Frag vert(Mesh0 v) {
        Frag o = begin(v);

        float3 p = o.pos;
        float depth = seaLevel() - ground(p.xz);
        float a = 0.16 * sin(dot(p.xz, float2(0.10, 0.21)) + _Clock * 0.62)
                + 0.10 * sin(dot(p.xz, float2(-0.17, 0.31)) + _Clock * 0.83)
                + 0.05 * sin(dot(p.xz, float2(0.46, 0.38)) + _Clock * 1.21);
        float row = max(sin(inland(p.xz) * 1.15 - _Clock * 0.75 + 1.4 * noise(p.xz * 0.12)), 0.0);
        float breaker = row * row * row * smoothstep(0.03, 0.25, depth) * (1.0 - smoothstep(0.35, 1.1, depth));
        o.pos.y = seaLevel() + a * smoothstep(0.05, 2.2, depth) + 0.13 * breaker;
        o.uv.x = breaker;
        PLACE(o);
        return o;
      }
      float4 frag(Frag i, bool front : SV_IsFrontFace) : SV_Target {
        UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);

        float swell = i.uv.x;
        float3 away = eye() - i.pos;
        float far = length(away);
        float3 v = away / far;
        float depth = seaLevel() - ground(i.pos.xz);
        float lace = fbm(i.pos.xz * 2.6 + float2(0.0, _Breath * 0.7));
        clip(depth + 0.05 * (lace - 0.5));
        float2 g = slope(i.pos.xz, far) * lerp(0.35, 1.0, smoothstep(0.0, 0.5, depth));
        float3 n = normalize(float3(-g.x, 1.0, -g.y));
        float fresnel = min(0.02 + 0.98 * pow(1.0 - saturate(dot(n, v)), 5.0), 0.92);
        float3 r = reflect(-v, n); r.y = abs(r.y);
        float3 day = lightOn(i.pos, float3(0.0, 1.0, 0.0));
        float3 body = lerp(float3(0.16, 0.52, 0.49), float3(0.018, 0.150, 0.175), smoothstep(0.0, 2.6, depth)) * day;
        body += float3(0.10, 0.42, 0.36) * swell * day * 0.8;
        float3 c = lerp(body, sky(r), fresnel);
        float rough = lerp(900.0, 130.0, smoothstep(4.0, 130.0, far));
        float sunUp = smoothstep(0.22, 0.6, _Dawn);
        c += float3(1.0, 0.66, 0.40) * 1.7 * sunUp * streak(i.pos, _SunDir, v, g, rough * 0.30);
        c += float3(0.62, 0.80, 0.78) * 0.55 * (1.0 - sunUp) * streak(i.pos, _MoonDir, v, g, rough * 0.40);
        c += float3(1.0, 0.60, 0.38) * 0.80 * _NoorGlow * (1.0 - 0.5 * _Dawn) * streak(i.pos, normalize(_Noor - i.pos), v, g, 70.0);
        for (int k = 0; k < 8; k++)
          if (_Lamps[k].w > 0.01) c += float3(1.0, 0.50, 0.20) * _Lamps[k].w * streak(i.pos, normalize(_Lamps[k].xyz - i.pos), v, g, 420.0);
        float edge = 1.0 - smoothstep(0.0, 0.035 + 0.05 * lace, depth);
        float net = 1.0 - smoothstep(0.02, 0.11, abs(noise(i.pos.xz * 3.1 + 2.0 * lace) - 0.5));
        float left = net * (1.0 - smoothstep(0.03, 0.30, depth)) * smoothstep(0.35, 0.62, lace);
        float crest = smoothstep(0.35, 0.95, swell + 0.5 * (lace - 0.45));
        float foam = saturate(edge * 0.9 + left * 0.65 + crest * 0.8) * exp(-far * 0.012);
        c = lerp(c, float3(0.93, 0.97, 0.95) * (day * 0.95 + 0.015), foam);
        return finish(haze(c, i.pos), max(lerp(0.30, 1.0, smoothstep(0.0, 0.85, depth)), max(foam, fresnel)), i.clip);
      }
      ENDHLSL
    }
  }
}
