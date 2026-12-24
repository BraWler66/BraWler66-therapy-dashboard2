#ifndef NOOR_FOREST
#define NOOR_FOREST
#include "Common.hlsl"
float _Settle; // 0 at arrival, 1 when the thoughts have gone

// The stream runs from right to left, in front of you. Keep in step with Shapes.Bed
float bed(float x) { return -2.75 + 0.55 * sin(x * 0.27 + 0.6) + 0.22 * sin(x * 0.71); }

float3 air(float3 d) {
  float sun = max(dot(d, _SunDir), 1e-4);
  float3 c = lerp(float3(0.30, 0.40, 0.33), float3(0.62, 0.70, 0.56), smoothstep(-0.1, 0.7, d.y));
  c = lerp(c, float3(1.0, 0.84, 0.58), 0.75 * pow(sun, 5.0));
  return c * (0.80 + 0.28 * _Settle);
}
float3 mist(float3 c, float3 p) {
  float3 v = p - eye();
  float far = length(v);
  float low = exp(-max(p.y, 0.0) * 0.22);
  return lerp(c, air(v / max(far, 0.01)), 1.0 - exp(-far * (0.012 + 0.026 * low)));
}
// Sunlight through a moving canopy
float dapple(float3 p) {
  float2 q = p.xz - _SunDir.xz / _SunDir.y * p.y;
  float leaf = noise(q * 0.85 + float2(_Clock * 0.05, 0.0)) * 0.6 + noise(q * 2.7 - _Clock * 0.07) * 0.4;
  return smoothstep(0.52, 0.70, leaf);
}
float3 woodlight(float3 p, float3 n) {
  float3 l = lerp(float3(0.115, 0.150, 0.095), float3(0.40, 0.52, 0.40), n.y * 0.5 + 0.5);
  l += float3(1.75, 1.32, 0.78) * saturate(dot(n, _SunDir) * 0.85 + 0.15) * dapple(p);
  for (int k = 0; k < 8; k++) {
    float3 v = _Lamps[k].xyz - p;
    l += float3(1.0, 0.72, 0.35) * _Lamps[k].w * 0.25 / (0.25 + dot(v, v));
  }
  return l * (0.95 + 0.25 * _Settle);
}
#endif
