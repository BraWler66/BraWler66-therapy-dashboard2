Shader "Lumora/Mote" {
  Properties { _Speed ("Speed", Float) = 0.4 _Wander ("Wander", Float) = 0.4 _Size ("Size", Float) = 0.02 _Strength ("Strength", Float) = 1 }
  SubShader {
    Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Transparent" "Queue"="Transparent" }
    Pass {
      Blend One One ZWrite Off Cull Off
      HLSLPROGRAM
      #pragma target 3.5
      #pragma vertex vert
      #pragma fragment frag
      #pragma multi_compile_instancing
      #include "Common.hlsl"
      float _Speed, _Wander, _Size, _Strength;
      Frag vert(Mesh0 v) {
        Frag o = begin(v);

        float3 seed = v.uv.xyz;
        float t = _Clock * _Speed * (0.5 + seed.x) + seed.y * 50.0;
        float3 at = o.pos + float3(sin(t * 0.7 + seed.z * 9.0), sin(t + seed.x * 7.0) * 0.6, cos(t * 0.6 + seed.y * 8.0)) * _Wander;
        float3 to = normalize(eye() - at), side = normalize(cross(float3(0, 1, 0), to));
        o.pos = at + (side * v.normal.x + cross(to, side) * v.normal.y) * _Size * (0.5 + seed.y);
        o.normal = float3(v.normal.xy, 0.0);
        o.uv.w = 0.35 + 0.65 * saturate(sin(t * 1.7 + seed.z * 30.0));
        PLACE(o);
        return o;
      }
      float4 frag(Frag i, bool front : SV_IsFrontFace) : SV_Target {
        UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);

        float r = dot(i.normal.xy, i.normal.xy);
        float a = saturate(1.0 - r); a = a * a * (0.35 + 0.65 * a * a);
        return float4(SRGBToLinear(i.colour.rgb) * a * i.uv.w * _Strength * _Fade, 1.0);
      }
      ENDHLSL
    }
  }
}
