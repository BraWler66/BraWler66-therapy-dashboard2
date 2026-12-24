Shader "Lumora/Thread" {
  Properties { _Form ("Form", Vector) = (1,0,0,0) _Scale ("Scale", Float) = 1 _Width ("Width", Float) = 0.006 _Level ("Level", Float) = 0 _Strength ("Strength", Float) = 0.6 }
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

      float4 _Form; float _Scale, _Width, _Level, _Strength;
      float3 thread(float along, float s) {
        float a = along * 6.2831853, t = _Clock;
        float3 tangle = float3(
          0.62 * sin(2.0 * a + 0.21 * t) + 0.42 * sin(5.0 * a - 0.17 * t) + 0.20 * sin(9.0 * a + 0.31 * t),
          0.55 * cos(3.0 * a - 0.19 * t) + 0.38 * sin(7.0 * a + 0.13 * t) + 0.18 * cos(11.0 * a - 0.2 * t),
          0.60 * sin(4.0 * a + 0.15 * t) + 0.42 * cos(6.0 * a - 0.22 * t));
        float3 ring = float3(cos(a), sin(a), 0.12 * sin(2.0 * a + t * 0.4));
        float3 wave = float3(1.7 * cos(a), 0.10 * sin(a) + 0.05 * sin(a * 3.0 + t), 0.35 * sin(a));
        float r = 0.72 + 0.30 * cos(5.0 * a + t * 0.5);
        float3 knot = float3(r * cos(2.0 * a + t * 0.25), r * sin(2.0 * a + t * 0.25), 0.42 * sin(5.0 * a + t * 0.5));
        float3 p = tangle * _Form.x + ring * _Form.y + wave * _Form.z + knot * _Form.w;
        float o = s - 0.5;
        float width = 0.30 * _Form.x + 0.42 * _Form.y + 0.16 * _Form.z + 0.24 * _Form.w;
        p += width * o * float3(sin(3.0 * a + o * 4.0 + t * 0.5), cos(2.0 * a - o * 5.0 + t * 0.37), sin(5.0 * a + o * 3.0 - t * 0.43));
        float voice = sin(a * 18.0 - t * 9.0 + o * 3.0) * 0.55 + sin(a * 31.0 + t * 13.0) * 0.45;
        return p + normalize(p + 1e-4) * voice * _Level * 0.12 * (0.4 + s);
      }
      Frag vert(Mesh0 v) {
        Frag o = begin(v);

        float along = v.uv.x, s = v.uv.y;
        float3 p = thread(along, s), ahead = thread(along + 0.0015, s);
        float turn = (_Form.x + _Form.w) * _Clock * 0.10, sn = sin(turn), cs = cos(turn);
        p.xz = float2(cs * p.x - sn * p.z, sn * p.x + cs * p.z);
        ahead.xz = float2(cs * ahead.x - sn * ahead.z, sn * ahead.x + cs * ahead.z);
        float3 at = _Noor + p * _Scale, dir = normalize(ahead - p + 1e-5);
        float3 side = normalize(cross(dir, normalize(eye() - at)) + 1e-5);
        o.pos = at + side * v.uv.z * _Width * _Scale;
        o.normal = float3(v.uv.z, along, s);
        PLACE(o);
        return o;
      }
      float4 frag(Frag i, bool front : SV_IsFrontFace) : SV_Target {
        UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);

        float body = 1.0 - i.normal.x * i.normal.x;
        float pulse = pow(0.5 + 0.5 * sin(i.normal.y * 6.2831853 * 2.0 - _Clock * 0.9 + i.normal.z * 2.0), 6.0);
        float3 ember = float3(1.0, 0.573, 0.439), tide = float3(0.525, 0.894, 0.839);
        float3 c = lerp(ember, tide, smoothstep(0.25, 0.95, i.normal.z + 0.25 * sin(i.normal.y * 6.28 + _Clock * 0.2)));
        c = lerp(c, float3(1.0, 0.95, 0.88), pulse * 0.7);
        return float4(SRGBToLinear(saturate(c)) * body * (0.35 + 0.65 * pulse + 0.5 * _Level) * _Strength * _Fade, 1.0);
      }
      ENDHLSL
    }
  }
}
