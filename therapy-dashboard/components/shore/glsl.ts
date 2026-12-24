/** Shared by every material, so sky, sea, sand and plants always agree on the light. */
export const COMMON = /* glsl */ `
precision highp float;
uniform float uTime, uDawn, uBreath, uNoorGlow;
uniform vec3 uSun, uMoon, uNoor;
uniform vec4 uLantern[8]; // xyz position, w brightness

float hash(vec2 p) {
  vec3 q = fract(vec3(p.xyx) * 0.1031);
  q += dot(q, q.yzx + 33.33);
  return fract((q.x + q.y) * q.z);
}
float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float fbm(vec2 p) {
  float v = 0.0, a = 0.5;
  for (int i = 0; i < 4; i++) { v += a * noise(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p; a *= 0.5; }
  return v;
}

// The cove. Keep in step with ground() in land.ts
float inland(vec2 p) { return p.y + 0.045 * p.x * p.x / (1.0 + abs(p.x) * 0.03); }
float ground(vec2 p) {
  float z = inland(p);
  float h = z * 0.07 + max(z - 5.0, 0.0) * 0.06;
  return max(h > 5.0 ? 5.0 + (h - 5.0) * 0.35 : h, -6.0);
}
float seaLevel() { return -0.56 + 0.13 * uBreath; }

vec3 sky(vec3 d) {
  float y = max(d.y, 0.0);
  float toSun = dot(normalize(d.xz + 1e-4), normalize(uSun.xz)) * 0.5 + 0.5;
  vec3 night = mix(vec3(0.085, 0.205, 0.220), vec3(0.012, 0.042, 0.068), smoothstep(0.0, 0.6, y));
  vec3 first = mix(mix(vec3(0.26, 0.17, 0.21), vec3(1.00, 0.47, 0.24), pow(toSun, 4.0)),
                   vec3(0.045, 0.115, 0.180), smoothstep(0.0, 0.40, y));
  vec3 morning = mix(mix(vec3(0.90, 0.75, 0.70), vec3(1.00, 0.80, 0.58), pow(toSun, 4.0)),
                     vec3(0.44, 0.67, 0.74), smoothstep(0.0, 0.52, y));
  vec3 c = mix(mix(night, first, smoothstep(0.0, 0.5, uDawn)), morning, smoothstep(0.45, 1.0, uDawn));
  float s = max(dot(d, uSun), 0.0);
  c += vec3(1.0, 0.55, 0.28) * (pow(s, 10.0) * 0.22 + pow(s, 140.0) * 0.45) * smoothstep(0.12, 0.6, uDawn);
  return c;
}
/** Bright light rolls off softly instead of clipping to flat yellow. */
vec3 film(vec3 c) {
  vec3 over = max(c - 0.65, 0.0);
  c = min(c, 0.65) + 0.35 * (1.0 - exp(-over / 0.35));
  return c;
}
vec3 haze(vec3 c, vec3 p) {
  vec3 v = p - cameraPosition;
  float far = length(v);
  return mix(c, sky(normalize(vec3(v.x, 0.03 * far, v.z))), 1.0 - exp(-far * 0.0042));
}
/** Everything that lights a matte surface. */
vec3 lightOn(vec3 p, vec3 n) {
  vec3 l = sky(normalize(vec3(n.x * 0.4, 0.8, n.z * 0.4))) * (0.75 + 0.35 * n.y) + vec3(0.035, 0.050, 0.055);
  l += vec3(0.30, 0.44, 0.47) * max(dot(n, uMoon), 0.0) * (1.0 - smoothstep(0.1, 0.6, uDawn));
  l += vec3(1.25, 0.72, 0.42) * max(dot(n, uSun) * 0.8 + 0.2, 0.0) * smoothstep(0.25, 0.9, uDawn);
  vec3 v = uNoor - p;
  l += vec3(1.0, 0.66, 0.45) * uNoorGlow * (0.5 + 0.5 * dot(n, normalize(v))) * 80.0 / (110.0 + dot(v, v));
  for (int i = 0; i < 8; i++) {
    v = uLantern[i].xyz - p;
    l += vec3(1.0, 0.52, 0.22) * uLantern[i].w * 0.35 / (0.35 + dot(v, v));
  }
  return l;
}`;

export const SKY = {
  vertex: /* glsl */ `
varying vec3 vDir;
void main() {
  vDir = position;
  vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0);
  gl_Position = p.xyww;
}`,
  fragment: COMMON + /* glsl */ `
varying vec3 vDir;
void main() {
  vec3 d = normalize(vDir);
  vec3 c = sky(d);
  float up = smoothstep(0.0, 0.16, d.y);

  // Stars, thicker along the galaxy
  float dark = 1.0 - smoothstep(0.05, 0.5, uDawn);
  if (dark > 0.0 && d.y > 0.0) {
    vec2 g = vec2(atan(d.x, -d.z), asin(d.y)) * 95.0;
    g.x *= cos(asin(d.y));
    float band = exp(-pow(dot(d, normalize(vec3(0.75, 0.52, 0.42))) * 3.2, 2.0));
    vec2 cell = floor(g);
    float r = hash(cell);
    vec2 at = vec2(hash(cell + 7.1), hash(cell + 3.7)) * 0.6 + 0.2;
    float lit = step(0.90 - 0.10 * band, r);
    float size = 0.05 + 0.13 * pow(hash(cell + 1.3), 6.0);
    float star = lit * smoothstep(size, 0.0, length(fract(g) - at));
    star *= 0.55 + 0.45 * sin(uTime * (0.6 + 2.0 * hash(cell + 9.0)) + r * 90.0);
    c += dark * up * star * mix(vec3(1.0, 0.82, 0.68), vec3(0.72, 0.95, 1.0), hash(cell + 5.0)) * 1.25;
    c += dark * up * band * vec3(0.055, 0.080, 0.090) * (0.35 + fbm(d.xy * 7.0 + d.z * 4.0));
  }
  // Moon
  float m = max(dot(d, uMoon), 0.0);
  c += (1.0 - smoothstep(0.3, 0.85, uDawn)) * (vec3(0.90, 0.97, 0.93) * smoothstep(0.99955, 0.99968, m) * (0.8 + 0.2 * fbm(d.xy * 120.0)) + vec3(0.10, 0.17, 0.17) * pow(m, 60.0));
  // Sun
  float s = dot(d, uSun);
  c += vec3(1.0, 0.92, 0.75) * 1.6 * smoothstep(0.99905, 0.99945, s) * smoothstep(0.3, 0.6, uDawn);
  // Long thin clouds, lit from below at first light
  if (d.y > 0.015) {
    vec2 q = d.xz / (d.y + 0.10);
    float k = fbm(vec2(q.x * 0.55, q.y * 1.7) + vec2(uTime * 0.006, 0.0) + fbm(q * 0.6) * 0.8);
    k = smoothstep(0.50, 0.86, k) * smoothstep(0.015, 0.12, d.y) * (1.0 - smoothstep(0.55, 0.95, d.y));
    float near = pow(max(s, 0.0), 3.0);
    vec3 glow = mix(vec3(0.030, 0.062, 0.075), mix(vec3(0.46, 0.25, 0.27), vec3(1.0, 0.50, 0.28), near), smoothstep(0.05, 0.5, uDawn));
    glow = mix(glow, mix(vec3(0.95, 0.86, 0.82), vec3(1.0, 0.91, 0.76), near), smoothstep(0.55, 1.0, uDawn));
    c = mix(c, glow, k * 0.72);
  }
  // Air glowing around Noor
  float halo = max(dot(d, normalize(uNoor - cameraPosition)), 0.0);
  c += vec3(1.0, 0.50, 0.30) * uNoorGlow * (0.11 * pow(halo, 160.0) + 0.05 * pow(halo, 24.0)) * (1.0 - 0.7 * uDawn);
  c = film(c) + (hash(gl_FragCoord.xy) - 0.5) * 0.010; // hides banding
  gl_FragColor = vec4(c, 1.0);
}`,
};

export const SAND = {
  vertex: /* glsl */ `
varying vec3 vPos;
varying vec3 vNormalW;
void main() {
  vPos = position;
  vNormalW = normal;
  gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0);
}`,
  fragment: COMMON + /* glsl */ `
varying vec3 vPos;
varying vec3 vNormalW;
void main() {
  float far = length(vPos - cameraPosition);
  float detail = exp(-far * 0.09);
  float above = vPos.y - seaLevel();
  float wet = 1.0 - smoothstep(0.015, 0.17, above + 0.03 * noise(vPos.xz * 1.6));

  // Wind ripples, wiped smooth where the sea reaches
  vec2 q = vPos.xz + 0.35 * noise(vPos.xz * 1.3);
  float e = 0.02;
  float ripple = 0.0, rx = 0.0, rz = 0.0;
  #define RIPPLE(p) (0.5 + 0.5 * sin((p).y * 21.0 + (p).x * 4.0 + 11.0 * noise((p) * 0.9) + 3.0 * noise((p) * 3.1))) * smoothstep(0.25, 0.8, noise((p) * 0.6 + 4.0))
  if (detail > 0.03) {
    ripple = RIPPLE(q); rx = RIPPLE(q + vec2(e, 0.0)); rz = RIPPLE(q + vec2(0.0, e));
  }
  float dry = 1.0 - wet;
  vec3 n = normalize(vNormalW + vec3(ripple - rx, 0.0, ripple - rz) * 0.85 * detail * dry);

  float grain = hash(floor(vPos.xz * 420.0)) - 0.5;
  vec3 sand = mix(vec3(0.80, 0.67, 0.53), vec3(0.70, 0.57, 0.45), fbm(vPos.xz * 0.5));
  sand *= 1.0 + grain * 0.22 * exp(-far * 0.35);
  float scrub = smoothstep(1.0, 2.4, vPos.y + 1.3 * fbm(vPos.xz * 0.22) - 0.5);
  sand = mix(sand, mix(vec3(0.10, 0.17, 0.12), vec3(0.20, 0.26, 0.15), fbm(vPos.xz * 1.1)), scrub);
  sand *= mix(1.0, 0.50, wet);

  vec3 c = sand * lightOn(vPos, n);
  vec3 v = normalize(cameraPosition - vPos);
  float fresnel = 0.03 + 0.72 * pow(1.0 - max(v.y, 0.0), 4.0);
  c = mix(c, sky(reflect(-v, normalize(vec3(n.x * 0.3, 1.0, n.z * 0.3)))), wet * fresnel);
  // Damp sparkle
  vec3 h = normalize(v + mix(uMoon, uSun, smoothstep(0.3, 0.6, uDawn)));
  c += pow(max(dot(n, h), 0.0), 60.0) * 0.18 * wet;
  gl_FragColor = vec4(film(haze(c, vPos)), 1.0);
}`,
};

export const SEA = {
  vertex: COMMON + /* glsl */ `
varying vec3 vPos;
varying float vSwell;
void main() {
  vec3 p = position;
  float depth = seaLevel() - ground(p.xz);
  float open = smoothstep(0.05, 2.2, depth);
  float a = 0.0;
  a += 0.16 * sin(dot(p.xz, vec2(0.10, 0.21)) + uTime * 0.62);
  a += 0.10 * sin(dot(p.xz, vec2(-0.17, 0.31)) + uTime * 0.83);
  a += 0.05 * sin(dot(p.xz, vec2(0.46, 0.38)) + uTime * 1.21);
  // Small breakers that follow the curve of the shore
  float line = sin(inland(p.xz) * 1.15 - uTime * 0.75 + 1.4 * noise(p.xz * 0.12));
  float breaker = pow(max(line, 0.0), 3.0) * smoothstep(0.03, 0.25, depth) * (1.0 - smoothstep(0.35, 1.1, depth));
  p.y = seaLevel() + a * open + 0.13 * breaker;
  vSwell = breaker;
  vPos = p;
  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
}`,
  fragment: COMMON + /* glsl */ `
varying vec3 vPos;
varying float vSwell;

vec2 slope(vec2 p, float far) {
  vec2 g = vec2(0.0);
  float f = 0.9, a = 0.085, angle = 0.6;
  for (int i = 0; i < WAVES; i++) {
    vec2 dir = vec2(sin(angle), cos(angle));
    float fade = exp(-far * f * 0.010);
    g += dir * a * fade * cos(dot(p, dir) * f + uTime * (0.7 + 0.55 * sqrt(f)) + 2.0 * noise(p * f * 0.23));
    f *= 1.72; a *= 0.86; angle += 2.17;
  }
  return g;
}
/** A lamp mirrored in moving water stretches into a long streak towards you. */
float streak(vec3 lamp, vec3 v, vec2 g, float tight) {
  vec3 r = reflect(-v, normalize(vec3(-g.x * 0.9, 1.0, -g.y * 0.9)));
  vec3 to = normalize(lamp - vPos);
  vec2 off = vec2(dot(r - to, normalize(vec3(to.z, 0.0, -to.x))), (r.y - to.y) * 0.32);
  // Only water between you and the lamp can mirror it
  float before = smoothstep(0.0, 0.35, dot(r.xz, to.xz));
  return exp(-dot(off, off) * tight) * before;
}
void main() {
  float far = length(vPos - cameraPosition);
  vec3 v = (cameraPosition - vPos) / far;
  float depth = seaLevel() - ground(vPos.xz);
  float lace = fbm(vPos.xz * 2.6 + vec2(0.0, uBreath * 0.7));
  if (depth + 0.05 * (lace - 0.5) < 0.0) discard;

  float calm = smoothstep(0.0, 0.5, depth);
  vec2 g = slope(vPos.xz, far) * mix(0.35, 1.0, calm);
  vec3 n = normalize(vec3(-g.x, 1.0, -g.y));
  float fresnel = 0.02 + 0.98 * pow(1.0 - max(dot(n, v), 0.0), 5.0);
  fresnel = min(fresnel, 0.92);

  vec3 r = reflect(-v, n);
  r.y = abs(r.y);
  vec3 mirror = sky(r);
  vec3 day = lightOn(vPos, vec3(0.0, 1.0, 0.0));
  vec3 body = mix(vec3(0.16, 0.52, 0.49), vec3(0.018, 0.150, 0.175), smoothstep(0.0, 2.6, depth)) * day;
  // Light passing through the lifted face of a wave
  body += vec3(0.10, 0.42, 0.36) * vSwell * day * 0.8;
  vec3 c = mix(body, mirror, fresnel);

  float rough = mix(900.0, 130.0, smoothstep(4.0, 130.0, far));
  float sunUp = smoothstep(0.22, 0.6, uDawn);
  c += vec3(1.0, 0.66, 0.40) * 1.7 * sunUp * streak(vPos + uSun * 900.0, v, g, rough * 0.30);
  c += vec3(0.62, 0.80, 0.78) * 0.55 * (1.0 - sunUp) * streak(vPos + uMoon * 900.0, v, g, rough * 0.40);
  c += vec3(1.0, 0.60, 0.38) * 0.80 * uNoorGlow * (1.0 - 0.5 * uDawn) * streak(uNoor, v, g, 70.0);
  for (int i = 0; i < 8; i++)
    if (uLantern[i].w > 0.01) c += vec3(1.0, 0.50, 0.20) * uLantern[i].w * streak(uLantern[i].xyz, v, g, 420.0);

  // Foam: a soft edge, lace left behind, and the crests
  float edge = 1.0 - smoothstep(0.0, 0.035 + 0.05 * lace, depth);
  float net = 1.0 - smoothstep(0.02, 0.11, abs(noise(vPos.xz * 3.1 + 2.0 * lace) - 0.5));
  float left = net * (1.0 - smoothstep(0.03, 0.30, depth)) * smoothstep(0.35, 0.62, lace);
  float crest = smoothstep(0.35, 0.95, vSwell + 0.5 * (lace - 0.45));
  float foam = clamp(edge * 0.9 + left * 0.65 + crest * 0.8, 0.0, 1.0) * exp(-far * 0.012);
  c = mix(c, vec3(0.93, 0.97, 0.95) * (day * 0.95 + 0.015), foam);

  float alpha = max(mix(0.30, 1.0, smoothstep(0.0, 0.85, depth)), max(foam, fresnel));
  gl_FragColor = vec4(film(haze(c, vPos)), alpha);
}`,
};

/** Palms, grass and rocks. aBend is how far a vertex moves in the wind. */
export const PLANT = {
  vertex: COMMON + /* glsl */ `
attribute vec3 aColour;
attribute float aBend;
varying vec3 vPos;
varying vec3 vNormalW;
varying vec3 vColour;
void main() {
  mat4 m = modelMatrix;
  #ifdef USE_INSTANCING
    m = modelMatrix * instanceMatrix;
  #endif
  vec4 p = m * vec4(position, 1.0);
  float phase = m[3].x * 0.7 + m[3].z * 0.4;
  float gust = 0.6 + 0.4 * sin(uTime * 0.31 + phase * 0.2);
  p.x += aBend * gust * (0.10 * sin(uTime * 1.1 + phase + p.y * 0.6) + 0.025 * sin(uTime * 3.7 + p.x * 3.0 + p.z * 2.0));
  p.y += aBend * gust * 0.06 * sin(uTime * 1.4 + phase + p.x * 0.8);
  vPos = p.xyz;
  vNormalW = normalize(mat3(m) * normal);
  vColour = aColour;
  gl_Position = projectionMatrix * viewMatrix * p;
}`,
  fragment: COMMON + /* glsl */ `
varying vec3 vPos;
varying vec3 vNormalW;
varying vec3 vColour;
void main() {
  vec3 n = normalize(vNormalW) * (gl_FrontFacing ? 1.0 : -1.0);
  vec3 c = vColour * lightOn(vPos, n);
  // Low sun shining through leaves
  vec3 v = normalize(vPos - cameraPosition);
  c += vColour * vec3(1.6, 0.9, 0.4) * pow(max(dot(v, uSun), 0.0), 6.0) * smoothstep(0.3, 0.8, uDawn);
  gl_FragColor = vec4(film(haze(c, vPos)), 1.0);
}`,
};

export const ISLAND = {
  vertex: /* glsl */ `
varying vec3 vPos;
void main() { vPos = position; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0); }`,
  fragment: COMMON + /* glsl */ `
varying vec3 vPos;
void main() {
  vec3 c = vec3(0.10, 0.17, 0.15) * lightOn(vPos, vec3(0.0, 0.8, 0.6));
  gl_FragColor = vec4(film(haze(c, vPos)), 1.0);
}`,
};

export const LANTERN = {
  vertex: /* glsl */ `
attribute float aLight;
varying vec3 vLocal;
varying float vLight;
void main() {
  vLocal = position;
  vLight = aLight;
  gl_Position = projectionMatrix * viewMatrix * instanceMatrix * vec4(position, 1.0);
}`,
  fragment: COMMON + /* glsl */ `
varying vec3 vLocal;
varying float vLight;
void main() {
  if (vLight < 0.01) discard;
  float flame = 0.85 + 0.15 * noise(vec2(uTime * 3.0, vLight * 40.0));
  float heart = exp(-dot(vLocal * vec3(5.0, 4.0, 5.0), vLocal * vec3(5.0, 4.0, 5.0)) * 0.55);
  float rib = smoothstep(0.012, 0.004, min(abs(abs(vLocal.x) - 0.125), abs(abs(vLocal.z) - 0.125)) - 0.002);
  vec3 c = mix(vec3(0.95, 0.36, 0.13), vec3(1.0, 0.86, 0.58), heart) * flame * vLight;
  gl_FragColor = vec4(mix(c, c * 0.45, rib * 0.5), 1.0);
}`,
};

/** The same thread as the dashboard, given real thickness so it holds up in a headset. */
export const THREAD = {
  vertex: /* glsl */ `
precision highp float;
attribute vec3 aPoint; // along, strand, side
uniform float uTime, uLevel, uScale;
uniform vec4 uForm;
uniform vec3 uNoor;
varying float vAlong, vStrand, vPulse, vSide, vFacing;
const float TAU = 6.2831853;

vec3 thread(float along, float s) {
  float a = along * TAU, t = uTime;
  vec3 tangle = vec3(
    0.62 * sin(2.0 * a + 0.21 * t) + 0.42 * sin(5.0 * a - 0.17 * t) + 0.20 * sin(9.0 * a + 0.31 * t),
    0.55 * cos(3.0 * a - 0.19 * t) + 0.38 * sin(7.0 * a + 0.13 * t) + 0.18 * cos(11.0 * a - 0.2 * t),
    0.60 * sin(4.0 * a + 0.15 * t) + 0.42 * cos(6.0 * a - 0.22 * t));
  vec3 ring = vec3(cos(a), sin(a), 0.12 * sin(2.0 * a + t * 0.4));
  vec3 wave = vec3(1.7 * cos(a), 0.10 * sin(a) + 0.05 * sin(a * 3.0 + t), 0.35 * sin(a));
  float r = 0.72 + 0.30 * cos(5.0 * a + t * 0.5);
  vec3 knot = vec3(r * cos(2.0 * a + t * 0.25), r * sin(2.0 * a + t * 0.25), 0.42 * sin(5.0 * a + t * 0.5));
  vec3 p = tangle * uForm.x + ring * uForm.y + wave * uForm.z + knot * uForm.w;
  float o = s - 0.5;
  float width = 0.30 * uForm.x + 0.42 * uForm.y + 0.16 * uForm.z + 0.24 * uForm.w;
  p += width * o * vec3(sin(3.0 * a + o * 4.0 + t * 0.5), cos(2.0 * a - o * 5.0 + t * 0.37), sin(5.0 * a + o * 3.0 - t * 0.43));
  float voice = sin(a * 18.0 - t * 9.0 + o * 3.0) * 0.55 + sin(a * 31.0 + t * 13.0) * 0.45;
  p += normalize(p + 1e-4) * voice * uLevel * 0.12 * (0.4 + s);
  float turn = (uForm.x + uForm.w) * t * 0.10;
  p.xz = mat2(cos(turn), -sin(turn), sin(turn), cos(turn)) * p.xz;
  return p * uScale + uNoor;
}
void main() {
  vec3 p = thread(aPoint.x, aPoint.y);
  vec3 along = normalize(thread(aPoint.x + 0.002, aPoint.y) - p);
  vec3 eye = cameraPosition - p;
  vec3 side = normalize(cross(along, eye));
  p += side * aPoint.z * 0.0011 * length(eye);
  vAlong = aPoint.x; vStrand = aPoint.y; vSide = aPoint.z;
  vFacing = 0.35 + 0.65 * smoothstep(-1.0, 1.0, (p.z - uNoor.z) / uScale);
  vPulse = pow(0.5 + 0.5 * sin(aPoint.x * TAU * 3.0 - uTime * 1.6 + aPoint.y * 0.8), 14.0);
  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
}`,
  fragment: /* glsl */ `
precision highp float;
uniform float uTime, uLevel, uNoorGlow, uDawn;
varying float vAlong, vStrand, vPulse, vSide, vFacing;
void main() {
  float film = 0.5 + 0.5 * sin(vStrand * 4.2 + vAlong * 12.566 + uTime * 0.22);
  vec3 ember = vec3(1.0, 0.44, 0.27), pearl = vec3(1.0, 0.88, 0.74), tide = vec3(0.33, 0.86, 0.79);
  vec3 c = film < 0.5 ? mix(ember, pearl, film * 2.0) : mix(pearl, tide, film * 2.0 - 1.0);
  float soft = 1.0 - vSide * vSide;
  float light = (0.17 + 0.10 * uDawn) * soft * vFacing * (1.0 + 2.4 * vPulse + 1.5 * uLevel) * uNoorGlow;
  c = mix(c, c * c, 0.55); // richer colour, so crossings glow before they burn out
  gl_FragColor = vec4(c * light, light * 0.9 * uDawn);
}`,
};
