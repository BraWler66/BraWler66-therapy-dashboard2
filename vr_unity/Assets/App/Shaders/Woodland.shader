Shader "Lumora/Woodland" {
  Properties { _BaseMap ("Colour", 2D) = "white" {} [Normal] _BumpMap ("Normal", 2D) = "bump" {} _BaseColor ("Tint", Color) = (1,1,1,1) _Cutoff ("Cutoff", Float) = 0 _Moss ("Moss", Float) = 0 _Bend ("Sway", Float) = 0 _Bump ("Relief", Float) = 0 _Thin ("Light through", Float) = 0 }
  SubShader {
    Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
    Pass {
      Cull Off
      HLSLPROGRAM
      #pragma target 3.5
      #pragma vertex vert
      #pragma fragment frag
      #pragma multi_compile_instancing
      #include "Forest.hlsl"

      TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap); TEXTURE2D(_BumpMap); SAMPLER(sampler_BumpMap);
      CBUFFER_START(UnityPerMaterial) float4 _BaseMap_ST; float4 _BaseColor; float _Cutoff, _Moss, _Bend, _Bump, _Thin; CBUFFER_END
      Frag vert(Mesh0 v) {
        Frag o = begin(v);

        o.uv.xy = v.uv.xy * _BaseMap_ST.xy + _BaseMap_ST.zw;
        float sway = _Bend * saturate(v.pos.y * length(float3(UNITY_MATRIX_M._m01, UNITY_MATRIX_M._m11, UNITY_MATRIX_M._m21)) * 1.5);
        o.pos.x += sway * 0.035 * sin(_Clock * 1.2 + o.pos.x * 1.7 + o.pos.z * 2.3);
        o.pos.z += sway * 0.020 * sin(_Clock * 1.7 + o.pos.x * 2.9);
        PLACE(o);
        return o;
      }
      float4 frag(Frag i, bool front : SV_IsFrontFace) : SV_Target {
        UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);

        float4 t = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv.xy) * _BaseColor;
        clip(t.a - _Cutoff);
        float3 n = normalize(i.normal) * (front ? 1.0 : -1.0);
        if (_Bump > 0.0) {
          float3 dx = ddx(i.pos), dy = ddy(i.pos); float2 ux = ddx(i.uv.xy), uy = ddy(i.uv.xy);
          float3 tan = normalize(dx * uy.y - dy * ux.y + 1e-6), bit = normalize(dy * ux.x - dx * uy.x + 1e-6);
          float3 m = UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, i.uv.xy), _Bump);
          n = normalize(tan * m.x + bit * m.y + n * m.z);
        }
        float3 base = LinearToSRGB(t.rgb);
        float moss = _Moss * smoothstep(0.15, 0.75, n.y * 0.7 + fbm(i.pos.xz * 1.6 + i.pos.y) * 0.75 - 0.10);
        base = lerp(base, lerp(float3(0.13, 0.21, 0.06), float3(0.34, 0.43, 0.12), noise(i.pos.xz * 14.0 + i.pos.y * 9.0)), moss);
        float3 c = base * woodlight(i.pos, n);
        float3 v = normalize(i.pos - eye());
        c += _Thin * base * float3(1.5, 1.35, 0.55) * saturate(dot(-n, _SunDir)) * dapple(i.pos);
        return finish(mist(c, i.pos), 1.0, i.clip);
      }
      ENDHLSL
    }
  }
}
