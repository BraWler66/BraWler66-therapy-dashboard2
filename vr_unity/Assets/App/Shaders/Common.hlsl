#ifndef NOOR_COMMON
#define NOOR_COMMON
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
#include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Color.hlsl"

// Shared by every material, so sky, water, ground and plants agree on the light.
// Positions are mirrored in z ("place space"): the visitor looks towards -z,
// exactly like the web version, so both draw the same shore.
float _Clock, _Dawn, _Breath, _NoorGlow, _Fade;
float3 _SunDir, _MoonDir, _Noor;
float4 _Lamps[8]; // xyz position, w brightness
TEXTURE2D(_Grain); SAMPLER(sampler_Grain);

struct Mesh0 {
  float3 pos : POSITION; float3 normal : NORMAL; float4 colour : COLOR; float4 uv : TEXCOORD0;
  UNITY_VERTEX_INPUT_INSTANCE_ID
};
struct Frag {
  float4 clip : SV_POSITION; float3 pos : TEXCOORD0; float3 normal : TEXCOORD1;
  float4 colour : TEXCOORD2; float4 uv : TEXCOORD3;
  UNITY_VERTEX_OUTPUT_STEREO
};
float3 flipz(float3 p) { return float3(p.xy, -p.z); }
float3 eye() { return flipz(GetCameraPositionWS()); }
Frag begin(Mesh0 v) {
  Frag o = (Frag)0;
  UNITY_SETUP_INSTANCE_ID(v);
  UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
  o.pos = flipz(TransformObjectToWorld(v.pos));
  o.normal = flipz(TransformObjectToWorldNormal(v.normal));
  o.colour = v.colour; o.uv = v.uv;
  return o;
}
#define PLACE(o) o.clip = TransformWorldToHClip(flipz(o.pos))

float hash(float2 p) {
  float3 q = frac(p.xyx * 0.1031);
  q += dot(q, q.yzx + 33.33);
  return frac((q.x + q.y) * q.z);
}
// One texture read instead of four hashes: this is what makes it fit a headset
float noise(float2 p) {
  float2 i = floor(p), f = p - i;
  f = f * f * (3.0 - 2.0 * f);
  return SAMPLE_TEXTURE2D_LOD(_Grain, sampler_Grain, (i + f + 0.5) / 256.0, 0).r;
}
float fbm(float2 p) {
  float v = 0.0, a = 0.5;
  for (int i = 0; i < 4; i++) { v += a * noise(p); p = float2(1.6 * p.x - 1.2 * p.y, 1.2 * p.x + 1.6 * p.y); a *= 0.5; }
  return v;
}
// Bright light rolls off softly instead of clipping. Colours are authored for the screen.
float4 finish(float3 c, float alpha, float4 clip) {
  float3 over = max(c - 0.65, 0.0);
  c = min(c, 0.65) + 0.35 * (1.0 - exp(-over / 0.35));
  c += (hash(clip.xy) - 0.5) * 0.008; // hides banding
  return float4(SRGBToLinear(saturate(c)) * _Fade, alpha);
}
#endif
