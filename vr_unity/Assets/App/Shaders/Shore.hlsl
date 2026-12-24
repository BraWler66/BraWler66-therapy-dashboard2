#ifndef NOOR_SHORE
#define NOOR_SHORE
#include "Common.hlsl"

// The cove. Keep in step with Shapes.Cove in Shapes.cs
float inland(float2 p) { return p.y + 0.045 * p.x * p.x / (1.0 + abs(p.x) * 0.03); }
float ground(float2 p) {
  float z = inland(p);
  float h = z * 0.07 + max(z - 5.0, 0.0) * 0.06;
  return max(h > 5.0 ? 5.0 + (h - 5.0) * 0.35 : h, -6.0);
}
float seaLevel() { return -0.56 + 0.13 * _Breath; }

float3 sky(float3 d) {
  float y = max(d.y, 0.0);
  float toSun = dot(normalize(d.xz + 1e-4), normalize(_SunDir.xz)) * 0.5 + 0.5;
  toSun *= toSun; toSun *= toSun;
  float3 night = lerp(float3(0.085, 0.205, 0.220), float3(0.012, 0.042, 0.068), smoothstep(0.0, 0.6, y));
  float3 first = lerp(lerp(float3(0.26, 0.17, 0.21), float3(1.00, 0.47, 0.24), toSun),
                      float3(0.045, 0.115, 0.180), smoothstep(0.0, 0.40, y));
  float3 morning = lerp(lerp(float3(0.90, 0.75, 0.70), float3(1.00, 0.80, 0.58), toSun),
                        float3(0.44, 0.67, 0.74), smoothstep(0.0, 0.52, y));
  float3 c = lerp(lerp(night, first, smoothstep(0.0, 0.5, _Dawn)), morning, smoothstep(0.45, 1.0, _Dawn));
  float s = max(dot(d, _SunDir), 1e-4);
  c += float3(1.0, 0.55, 0.28) * (pow(s, 10.0) * 0.22 + pow(s, 140.0) * 0.45) * smoothstep(0.12, 0.6, _Dawn);
  return c;
}
float3 haze(float3 c, float3 p) {
  float3 v = p - eye();
  float far = length(v);
  return lerp(c, sky(normalize(float3(v.x, 0.03 * far, v.z))), 1.0 - exp(-far * 0.0042));
}
float3 lightOn(float3 p, float3 n) {
  float3 l = sky(normalize(float3(n.x * 0.4, 0.8, n.z * 0.4))) * (0.75 + 0.35 * n.y) + float3(0.035, 0.050, 0.055);
  l += float3(0.30, 0.44, 0.47) * max(dot(n, _MoonDir), 0.0) * (1.0 - smoothstep(0.1, 0.6, _Dawn));
  l += float3(1.25, 0.72, 0.42) * max(dot(n, _SunDir) * 0.8 + 0.2, 0.0) * smoothstep(0.25, 0.9, _Dawn);
  float3 v = _Noor - p;
  l += float3(1.0, 0.66, 0.45) * _NoorGlow * (0.5 + 0.5 * dot(n, normalize(v))) * 80.0 / (110.0 + dot(v, v));
  for (int i = 0; i < 8; i++) {
    v = _Lamps[i].xyz - p;
    l += float3(1.0, 0.52, 0.22) * _Lamps[i].w * 0.35 / (0.35 + dot(v, v));
  }
  return l;
}
#endif
