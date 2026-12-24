Shader "Lumora/Floor" {
  Properties { _BaseMap ("Leaves", 2D) = "white" {} _MudMap ("Mud", 2D) = "white" {} [Normal] _BumpMap ("Normal", 2D) = "bump" {} }
  SubShader {
    Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
    Pass {
      
      HLSLPROGRAM
      #pragma target 3.5
      #pragma vertex vert
      #pragma fragment frag
      #pragma multi_compile_instancing
      #include "Forest.hlsl"
      TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap); TEXTURE2D(_MudMap); TEXTURE2D(_BumpMap); SAMPLER(sampler_BumpMap);
      Frag vert(Mesh0 v) {
        Frag o = begin(v);

        PLACE(o);
        return o;
      }
      float4 frag(Frag i, bool front : SV_IsFrontFace) : SV_Target {
        UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);

        float2 uv = i.pos.xz * 0.42;
        float3 leaves = LinearToSRGB(SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, uv).rgb);
        float3 mud = LinearToSRGB(SAMPLE_TEXTURE2D(_MudMap, sampler_BaseMap, uv * 1.3).rgb);
        float shore = abs(i.pos.z - bed(i.pos.x));
        float path = smoothstep(0.85, 1.55, shore + fbm(i.pos.xz * 1.9) * 0.6);
        float3 base = lerp(mud * float3(0.62, 0.66, 0.60), leaves, path);
        float moss = smoothstep(0.42, 0.70, fbm(i.pos.xz * 0.55 + 5.0)) * path;
        base = lerp(base, lerp(float3(0.12, 0.20, 0.06), float3(0.36, 0.46, 0.13), noise(i.pos.xz * 17.0)), moss * 0.85);
        float3 m = UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, uv), 1.0);
        float3 n = normalize(i.normal + float3(m.x, 0.0, m.y) * 0.8);
        float3 c = base * woodlight(i.pos, n);
        return finish(mist(c, i.pos), 1.0, i.clip);
      }
      ENDHLSL
    }
  }
}
