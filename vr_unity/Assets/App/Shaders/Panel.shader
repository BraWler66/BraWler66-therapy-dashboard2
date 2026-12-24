Shader "Lumora/Panel" {
  Properties { _Color ("Colour", Color) = (0.03,0.08,0.10,0.9) _Edge ("Edge", Color) = (0.5,0.9,0.85,0.5) _Extent ("Half size", Vector) = (1,1,0,0) _Radius ("Radius", Float) = 0.03 _Hover ("Hover", Float) = 0 _Fill ("Fill", Float) = -1 _Show ("Show", Float) = 1 }
  SubShader {
    Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Transparent" "Queue"="Transparent" }
    Pass {
      Blend SrcAlpha OneMinusSrcAlpha ZWrite Off Cull Off
      HLSLPROGRAM
      #pragma target 3.5
      #pragma vertex vert
      #pragma fragment frag
      #pragma multi_compile_instancing
      #include "Common.hlsl"
      float4 _Color, _Edge, _Extent; float _Radius, _Hover, _Fill, _Show;
      Frag vert(Mesh0 v) {
        Frag o = begin(v);

        PLACE(o);
        return o;
      }
      float4 frag(Frag i, bool front : SV_IsFrontFace) : SV_Target {
        UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);

        float2 q = abs(i.uv.xy) - _Extent.xy + _Radius;
        float d = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - _Radius;
        float aa = max(fwidth(d), 1e-5);
        float inside = saturate(0.5 - d / aa);
        float rim = inside * exp(-abs(d) / 0.0022);
        float fall = 0.5 + 0.5 * i.uv.y / max(_Extent.y, 0.001);
        float3 c = LinearToSRGB(_Color.rgb) * lerp(0.86, 1.10, fall);
        c = lerp(c, LinearToSRGB(_Edge.rgb), rim * _Edge.a);
        c = lerp(c, LinearToSRGB(_Edge.rgb), _Hover * 0.22);
        if (_Fill >= 0.0) c = lerp(c, LinearToSRGB(_Edge.rgb), step(i.uv.x / _Extent.x * 0.5 + 0.5, _Fill) * 0.55);
        return float4(SRGBToLinear(saturate(c)) * _Fade, inside * _Color.a * _Show);
      }
      ENDHLSL
    }
  }
}
