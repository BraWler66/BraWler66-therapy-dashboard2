import * as THREE from 'three';

/** Height of the cove, without small bumps. Keep in step with ground() in glsl.ts */
export function ground(x: number, z: number): number {
  const inland = z + (0.045 * x * x) / (1 + Math.abs(x) * 0.03);
  const h = inland * 0.07 + Math.max(inland - 5, 0) * 0.06;
  return Math.max(h > 5 ? 5 + (h - 5) * 0.35 : h, -6);
}

/** The same landscape on every visit. */
export function seeded(seed: number) {
  let s = seed;
  return () => {
    s = (s + 0x6d2b79f5) | 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** A grid that is fine near the visitor and coarse far away. */
export function field(xs: number, zs: number, height: (x: number, z: number) => number, [near, far]: [number, number], centreZ: number) {
  const positions = new Float32Array(xs * zs * 3);
  const spread = (t: number, reach: number) => Math.sign(t) * (Math.abs(t) * 0.12 + Math.abs(t) ** 3 * 0.88) * reach;
  for (let j = 0, k = 0; j < zs; j++) {
    const v = (j / (zs - 1)) * 2 - 1;
    const z = centreZ + spread(v, v < 0 ? far : near);
    for (let i = 0; i < xs; i++, k += 3) {
      const x = spread((i / (xs - 1)) * 2 - 1, 320);
      positions[k] = x;
      positions[k + 1] = height(x, z);
      positions[k + 2] = z;
    }
  }
  const index: number[] = [];
  for (let j = 0; j < zs - 1; j++) {
    for (let i = 0; i < xs - 1; i++) {
      const a = j * xs + i;
      index.push(a, a + xs, a + 1, a + 1, a + xs, a + xs + 1);
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  geometry.setIndex(index);
  geometry.computeVertexNormals();
  return geometry;
}

/** Collects triangles with a colour and an amount of sway. */
class Builder {
  position: number[] = [];
  colour: number[] = [];
  bend: number[] = [];
  index: number[] = [];

  point(p: THREE.Vector3, c: THREE.Color, bend: number) {
    this.position.push(p.x, p.y, p.z);
    this.colour.push(c.r, c.g, c.b);
    this.bend.push(bend);
    return this.bend.length - 1;
  }
  build() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.position, 3));
    g.setAttribute('aColour', new THREE.Float32BufferAttribute(this.colour, 3));
    g.setAttribute('aBend', new THREE.Float32BufferAttribute(this.bend, 1));
    g.setIndex(this.index);
    g.computeVertexNormals();
    return g;
  }
}

/** One palm: a leaning ringed trunk and arching fronds made of separate leaflets. */
export function palm(seed: number, height: number, lean: number) {
  const random = seeded(seed);
  const b = new Builder();
  const spine = (t: number) => new THREE.Vector3(lean * t ** 1.7, height * t, 0.25 * lean * Math.sin(t * 2.4));
  const rings = 26;
  const sides = 9;
  for (let i = 0; i <= rings; i++) {
    const t = i / rings;
    const centre = spine(t);
    const radius = (0.17 - 0.085 * t + 0.14 * Math.exp(-t * 16)) * (i % 2 ? 1.07 : 0.95);
    const shade = i % 2 ? 0.30 : 0.38;
    for (let s = 0; s < sides; s++) {
      const a = (s / sides) * Math.PI * 2;
      b.point(new THREE.Vector3(Math.cos(a) * radius, 0, Math.sin(a) * radius).add(centre), new THREE.Color(shade * 1.1, shade * 0.88, shade * 0.68), t * t * 0.5);
      if (i < rings) {
        const k = i * sides + s;
        const n = i * sides + ((s + 1) % sides);
        b.index.push(k, k + sides, n, n, k + sides, n + sides);
      }
    }
  }

  const crown = spine(1);
  const fronds = 17;
  for (let f = 0; f < fronds; f++) {
    const turn = (f / fronds) * Math.PI * 2 * 2.618 + random() * 0.4;
    const rise = 0.95 - (f / fronds) * 1.25 + random() * 0.15; // young fronds stand, old ones hang
    const length = 2.5 + random() * 0.8;
    const out = new THREE.Vector3(Math.cos(turn), 0, Math.sin(turn));
    const across = new THREE.Vector3(-out.z, 0, out.x);
    const at = (t: number) => crown.clone().addScaledVector(out, length * t * (1 - 0.18 * t * t)).add(new THREE.Vector3(0, length * (rise * t - 1.05 * t * t), 0));
    const green = new THREE.Color().setRGB(0.15 + random() * 0.07, 0.31 + random() * 0.09, 0.14).lerp(new THREE.Color(0.42, 0.34, 0.17), f > 13 ? 0.6 : 0.05);
    const leaflets = 26;
    for (let l = 1; l <= leaflets; l++) {
      const t = l / leaflets;
      const root = at(t);
      const next = at(Math.min(t + 0.03, 1.03));
      const size = 0.62 * Math.sin(Math.PI * Math.min(0.12 + t * 0.86, 1)) + 0.06;
      for (const side of [-1, 1]) {
        const tip = root.clone().addScaledVector(across, side * size * 0.85)
          .add(next.clone().sub(root).normalize().multiplyScalar(size * 0.55)).add(new THREE.Vector3(0, -size * (0.42 + 0.3 * t), 0));
        const i0 = b.point(root, green, 0.5 + t * 1.1);
        b.point(next, green, 0.5 + t * 1.1);
        b.point(tip, green.clone().multiplyScalar(1.25), 0.6 + t * 1.7);
        b.index.push(i0, i0 + 1, i0 + 2);
      }
    }
  }
  for (let c = 0; c < 5; c++) {
    const a = c * 1.3;
    const middle = crown.clone().add(new THREE.Vector3(Math.cos(a) * 0.2, -0.16, Math.sin(a) * 0.2));
    const nut = new THREE.IcosahedronGeometry(0.12, 1).getAttribute('position');
    for (let i = 0; i < nut.count; i++) {
      const id = b.point(new THREE.Vector3().fromBufferAttribute(nut, i).add(middle), new THREE.Color(0.20, 0.17, 0.09), 0.5);
      b.index.push(id);
    }
  }
  return b.build();
}

export function rock(seed: number) {
  const random = seeded(seed);
  const waves = Array.from({ length: 7 }, () => [new THREE.Vector3(random() - 0.5, random() - 0.5, random() - 0.5).multiplyScalar(7), random() * 6] as const);
  const shape = new THREE.IcosahedronGeometry(1, 4);
  const p = shape.getAttribute('position');
  const b = new Builder();
  const v = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i);
    let r = 1;
    for (const [dir, phase] of waves) r += 0.10 * Math.abs(Math.sin(v.dot(dir) + phase)) - 0.05;
    v.multiplyScalar(r);
    const shade = 0.20 + 0.10 * Math.max(v.y, 0);
    b.point(v, new THREE.Color(shade * 0.98, shade, shade * 0.95), 0);
    b.index.push(i);
  }
  const g = b.build();
  g.computeVertexNormals();
  return g;
}

export function grassTuft(seed: number) {
  const random = seeded(seed);
  const b = new Builder();
  for (let i = 0; i < 16; i++) {
    const a = random() * Math.PI * 2;
    const height = 0.35 + random() * 0.5;
    const out = new THREE.Vector3(Math.cos(a), 0, Math.sin(a));
    const across = new THREE.Vector3(-out.z, 0, out.x).multiplyScalar(0.007 + random() * 0.006);
    const root = out.clone().multiplyScalar(random() * 0.12);
    const middle = root.clone().addScaledVector(out, height * 0.18).add(new THREE.Vector3(0, height * 0.65, 0));
    const tip = root.clone().addScaledVector(out, height * 0.55).add(new THREE.Vector3(0, height, 0));
    const low = new THREE.Color(0.18, 0.22, 0.12);
    const high = new THREE.Color(0.50, 0.48, 0.27);
    const k = b.point(root.clone().sub(across), low, 0);
    b.point(root.clone().add(across), low, 0);
    b.point(middle.clone().sub(across), high.clone().multiplyScalar(0.8), 0.3);
    b.point(middle.clone().add(across), high.clone().multiplyScalar(0.8), 0.3);
    b.point(tip, high, 0.9);
    b.index.push(k, k + 1, k + 2, k + 2, k + 1, k + 3, k + 2, k + 3, k + 4);
  }
  return b.build();
}

/** Far islands on the horizon. */
export function islands() {
  const positions: number[] = [];
  const index: number[] = [];
  for (const [x0, z, width, height, seed] of [[-170, -640, 190, 34, 2.1], [70, -820, 260, 48, 5.3], [-20, -900, 120, 18, 8.8]]) {
    const n = 90;
    const from = positions.length / 3;
    for (let i = 0; i <= n; i++) {
      const t = i / n;
      const y = height * Math.sin(Math.PI * t) ** 0.8 * (0.62 + 0.24 * Math.sin(t * 9 + seed) + 0.12 * Math.sin(t * 23 + seed * 2) + 0.05 * Math.sin(t * 61 + seed));
      positions.push(x0 + t * width, -1, z, x0 + t * width, Math.max(y, -1), z);
      if (i < n) {
        const k = from + i * 2;
        index.push(k, k + 2, k + 1, k + 1, k + 2, k + 3);
      }
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  g.setIndex(index);
  return g;
}
