Shader "Lumora/Veil" {
  Properties { _Dark ("Dark", Float) = 0 }
  SubShader {
    Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Transparent" "Queue"="Overlay+100" }
    Pass {
      Blend SrcAlpha OneMinusSrcAlpha ZTest Always ZWrite Off Cull Off
      HLSLPROGRAM
      #pragma vertex vert
      #pragma fragment frag
      #pragma multi_compile_instancing
      #include "Common.hlsl"
      float _Dark;
      Frag vert(Mesh0 v) { Frag o = begin(v); PLACE(o); return o; }
      float4 frag(Frag i) : SV_Target { return float4(0.0, 0.0, 0.0, _Dark); }
      ENDHLSL
    }
  }
}
