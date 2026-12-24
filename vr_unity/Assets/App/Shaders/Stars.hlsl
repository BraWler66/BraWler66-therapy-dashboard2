#ifndef NOOR_STARS
#define NOOR_STARS
#include "Common.hlsl"
float4 _Focus;      // direction of the star to follow, w brightness
float _Gather;      // 0 at arrival, 1 when attention has settled

float3 cosmos(float3 d, float detail) {
  float y = abs(d.y);
  float3 c = lerp(float3(0.060, 0.120, 0.185), float3(0.008, 0.016, 0.045), smoothstep(0.0, 0.55, y));
  // The galaxy: a bright river with dark lanes, its heart in front of you
  float3 pole = normalize(float3(0.80, 0.55, 0.24));
  float h = dot(d, pole);
  float3 a = normalize(cross(pole, float3(0.0, 1.0, 0.0))), b = cross(a, pole);
  float2 q = float2(atan2(dot(d, a), dot(d, b)) * 1.8, h * 3.6);
  float cloud = fbm(q * 1.6 + 3.0), lane = fbm(q * 3.4 + cloud * 1.7 + 11.0);
  float river = exp(-pow(abs(h) * (3.4 - 1.2 * cloud), 2.0));
  float core = exp(-pow(q.x + 1.9, 2.0) * 1.3);
  float3 warm = lerp(float3(0.20, 0.42, 0.62), float3(1.00, 0.62, 0.40), core);
  c += river * warm * (0.22 + 1.05 * smoothstep(0.35, 0.85, cloud)) * (1.0 - 0.80 * smoothstep(0.45, 0.72, lane)) * (0.55 + 0.45 * _Gather);
  c += float3(0.52, 0.16, 0.30) * pow(saturate(fbm(q * 0.9 + 20.0) - 0.34), 2.0) * exp(-abs(h) * 2.2) * 2.2 * _Gather;
  c += float3(0.05, 0.42, 0.38) * pow(saturate(fbm(d.xz * 2.1 + 7.0) - 0.38), 2.0) * 1.6 * _Gather;
  // Two sizes of star
  for (int k = 0; k < 2; k++) {
    float cells = k == 0 ? 120.0 : 46.0;
    float lat = asin(clamp(d.y, -1.0, 1.0));
    float2 g = float2(atan2(d.x, -d.z) * cos(lat), lat) * cells;
    float2 cell = floor(g);
    float r = hash(cell + k * 41.0);
    float2 at = float2(hash(cell + 7.1), hash(cell + 3.7)) * 0.6 + 0.2;
    float size = k == 0 ? 0.13 : 0.05 + 0.06 * hash(cell + 1.3);
    float lit = step((k == 0 ? 0.86 : 0.88) - 0.26 * river, r) * smoothstep(size, 0.0, length(g - cell - at));
    lit *= 0.6 + 0.4 * sin(_Clock * (0.4 + 1.6 * hash(cell + 9.0)) + r * 90.0);
    c += lit * detail * lerp(float3(1.0, 0.80, 0.62), float3(0.70, 0.90, 1.0), hash(cell + 5.0)) * (k == 0 ? 0.7 : 1.5);
  }
  // The star you follow
  float f = max(dot(d, _Focus.xyz), 1e-4);
  c += _Focus.w * (float3(1.0, 0.95, 0.85) * smoothstep(0.99990, 0.99997, f) * 1.8 + float3(1.0, 0.70, 0.48) * (0.55 * pow(f, 6000.0) + 0.16 * pow(f, 400.0)));
  return c;
}
#endif
