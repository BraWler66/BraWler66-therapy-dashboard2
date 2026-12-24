export const BACKDROP_VERTEX = `#version 300 es
void main() {
  vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
  gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0);
}`;

/** Slow weather behind the thread: teal-black night that warms into dawn. */
export const BACKDROP_FRAGMENT = `#version 300 es
precision highp float;
uniform vec2 uSize;
uniform float uTime, uDawn;
uniform vec2 uCentre;
out vec4 colour;

float hash(vec2 p) { return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5453); }
float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x),
             mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
void main() {
  vec2 uv = gl_FragCoord.xy / uSize;
  vec2 p = (uv * 2.0 - 1.0) * vec2(uSize.x / uSize.y, 1.0);
  float t = uTime * 0.05;
  vec2 warp = vec2(noise(p * 1.1 + t), noise(p * 1.1 - t + 7.0));
  float cloud = noise(p * 1.3 + warp * 2.2 + t);
  float halo = exp(-dot(p - uCentre, p - uCentre) * 1.1);

  vec3 night = mix(vec3(0.016, 0.047, 0.047), vec3(0.030, 0.110, 0.110), cloud * 0.9);
  night += vec3(0.20, 0.065, 0.030) * smoothstep(0.55, 1.0, noise(p * 0.8 - warp + 3.0 - t)) * 0.8;
  night += vec3(0.030, 0.085, 0.080) * halo;

  vec3 dawn = mix(vec3(0.985, 0.800, 0.690), vec3(0.800, 0.905, 0.880), smoothstep(-0.1, 1.0, uv.y + (cloud - 0.5) * 0.6));
  dawn += vec3(0.10, 0.08, 0.05) * halo;

  vec3 c = mix(night, dawn, uDawn);
  c += (hash(gl_FragCoord.xy + fract(uTime) * 61.0) - 0.5) * 0.022;
  colour = vec4(c, 1.0);
}`;

/** One closed thread, drawn as many fine strands. Shapes are blended, not swapped. */
export const THREAD_VERTEX = `#version 300 es
precision highp float;
in vec2 aPoint; // x: position along the thread, y: which strand
uniform float uTime, uLevel, uScale, uAspect, uGlow;
uniform vec4 uForm; // tangle, ring, line, knot
uniform vec2 uCentre, uPointer;
out float vAlong;
out float vStrand;
out float vDepth;
out float vPulse;
const float TAU = 6.2831853;

void main() {
  float a = aPoint.x * TAU, s = aPoint.y, t = uTime;
  vec3 tangle = vec3(
    0.62 * sin(2.0 * a + 0.21 * t) + 0.42 * sin(5.0 * a - 0.17 * t) + 0.20 * sin(9.0 * a + 0.31 * t),
    0.55 * cos(3.0 * a - 0.19 * t) + 0.38 * sin(7.0 * a + 0.13 * t) + 0.18 * cos(11.0 * a - 0.2 * t),
    0.60 * sin(4.0 * a + 0.15 * t) + 0.42 * cos(6.0 * a - 0.22 * t));
  float breath = 1.0 + 0.035 * sin(t * 0.7);
  vec3 ring = vec3(cos(a), sin(a), 0.12 * sin(2.0 * a + t * 0.4)) * breath;
  vec3 line = vec3((aPoint.x * 2.0 - 1.0) * uAspect * 1.25 / uScale, 0.05 * sin(a * 2.0 + t), 0.0);
  float r = 0.72 + 0.30 * cos(5.0 * a + t * 0.5);
  vec3 knot = vec3(r * cos(2.0 * a + t * 0.25), r * sin(2.0 * a + t * 0.25), 0.42 * sin(5.0 * a + t * 0.5));
  vec3 p = tangle * uForm.x + ring * uForm.y + line * uForm.z + knot * uForm.w;

  // Strands drift apart and gather again, which is what makes it look like silk
  float o = (s - 0.5);
  float width = 0.16 * uForm.x + 0.30 * uForm.y + 0.10 * uForm.z + 0.13 * uForm.w;
  p += width * o * vec3(sin(3.0 * a + o * 4.0 + t * 0.5), cos(2.0 * a - o * 5.0 + t * 0.37), sin(5.0 * a + o * 3.0 - t * 0.43));

  // Voice
  float wave = sin(a * 18.0 - t * 9.0 + o * 3.0) * 0.55 + sin(a * 31.0 + t * 13.0) * 0.45;
  vec3 outward = mix(vec3(normalize(p.xy + 1e-4), 0.0), vec3(0.0, 1.0, 0.0), uForm.z);
  p += outward * wave * uLevel * (0.10 + 0.16 * uForm.z) * (0.4 + s);

  // Turn toward the pointer
  float spin = (uForm.x + uForm.w) * t * 0.10;
  float ay = uPointer.x * 0.45 * (1.0 - uForm.z) + spin, ax = -uPointer.y * 0.35 * (1.0 - uForm.z);
  p.xz = mat2(cos(ay), -sin(ay), sin(ay), cos(ay)) * p.xz;
  p.yz = mat2(cos(ax), -sin(ax), sin(ax), cos(ax)) * p.yz;

  float perspective = 1.0 / (2.7 - p.z * 0.55) * 2.7;
  vec2 xy = p.xy * uScale * perspective + uCentre;
  gl_Position = vec4(xy.x / uAspect, xy.y, 0.0, 1.0);
  vAlong = aPoint.x;
  vStrand = s;
  vDepth = p.z;
  // Light that travels along the thread
  vPulse = pow(0.5 + 0.5 * sin(a * 3.0 - t * 1.6 + s * 0.8), 14.0);
}`;

export const THREAD_FRAGMENT = `#version 300 es
precision highp float;
in float vAlong, vStrand, vDepth, vPulse;
uniform float uTime, uDawn, uGlow, uLevel, uWarmth;
out vec4 colour;
void main() {
  // Thin-film colour: ember, pearl and tide slide across the silk
  float film = 0.5 + 0.5 * sin(vStrand * 4.2 + vAlong * 12.566 + vDepth * 1.8 + uTime * 0.22);
  vec3 ember = vec3(1.00, 0.44, 0.27), pearl = vec3(1.00, 0.88, 0.74), tide = vec3(0.33, 0.86, 0.79);
  vec3 c = film < 0.5 ? mix(ember, pearl, film * 2.0) : mix(pearl, tide, film * 2.0 - 1.0);
  c = mix(c, ember, uWarmth * 0.45);
  float near = smoothstep(-1.1, 0.9, vDepth);
  float light = (0.030 + 0.085 * near) * (1.0 + 4.0 * vPulse + 1.6 * uLevel) * uGlow;

  vec3 dark = mix(vec3(0.80, 0.25, 0.13), vec3(0.05, 0.36, 0.36), film);
  float alpha = clamp(light * 2.2, 0.0, 0.6);
  // Adds light at night, lays down pigment at dawn
  colour = vec4(mix(c * light, dark * alpha, uDawn), alpha * uDawn);
}`;

export const DUST_VERTEX = `#version 300 es
precision highp float;
in vec3 aSeed;
uniform float uTime, uAspect, uPixel;
uniform vec2 uPointer;
out float vFade;
void main() {
  float depth = 0.25 + aSeed.z;
  vec2 p = vec2(aSeed.x * 2.0 - 1.0, fract(aSeed.y + uTime * 0.006 * depth) * 2.2 - 1.1);
  p.x += 0.03 * sin(uTime * 0.3 + aSeed.y * 40.0);
  p -= uPointer * 0.03 * depth;
  gl_Position = vec4(p, 0.0, 1.0);
  gl_PointSize = (1.0 + 2.6 * aSeed.z) * uPixel;
  vFade = (0.10 + 0.40 * aSeed.z) * (0.6 + 0.4 * sin(uTime * 0.9 + aSeed.x * 90.0));
}`;

export const DUST_FRAGMENT = `#version 300 es
precision highp float;
in float vFade;
uniform float uDawn;
out vec4 colour;
void main() {
  float d = length(gl_PointCoord - 0.5);
  float a = smoothstep(0.5, 0.05, d) * vFade;
  colour = vec4(mix(vec3(0.85, 0.93, 0.86), vec3(1.0), uDawn) * a, a * uDawn);
}`;
