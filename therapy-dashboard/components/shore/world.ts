import * as THREE from 'three';
import type { Form } from '@/lib/scene';
import { signal } from '@/lib/scene';
import { ISLAND, LANTERN, PLANT, SAND, SEA, SKY, THREAD } from './glsl';
import { field, grassTuft, ground, islands, palm, rock, seeded } from './land';

const FORMS: Form[] = ['tangle', 'ring', 'line', 'knot'];
const LANTERNS = 8;

/** Where the shore should drift to. The world eases towards it on its own. */
export interface Mood {
  /** 0 is night, 1 is morning */
  dawn: number;
  form: Form;
  /** Size of Noor */
  scale: number;
  glow: number;
}

/** 4 seconds in, 4 held, 6 out. The sea follows the same rhythm. */
export const BREATH = [
  { say: 'Breathe in', seconds: 4 },
  { say: 'Hold', seconds: 4 },
  { say: 'Breathe out', seconds: 6 },
] as const;
export const BREATH_SECONDS = 14;

export function breathAt(seconds: number) {
  const t = seconds % BREATH_SECONDS;
  const smooth = (x: number) => x * x * (3 - 2 * x);
  if (t < 4) return { step: 0, left: Math.ceil(4 - t), full: smooth(t / 4) };
  if (t < 8) return { step: 1, left: Math.ceil(8 - t), full: 1 };
  return { step: 2, left: Math.ceil(14 - t), full: 1 - smooth((t - 8) / 6) };
}

export class World {
  readonly scene = new THREE.Scene();
  readonly mood: Mood = { dawn: 0, form: 'tangle', scale: 1, glow: 1 };
  /** performance.now() at the start of a guided breath, so Noor and the sea keep time with the words */
  breathStart: number | null = null;
  time = 0;
  breath = 0;

  private readonly now = { forms: [1, 0, 0, 0], scale: 0.6, level: 0 };
  private readonly uniforms = {
    uTime: { value: 0 },
    uDawn: { value: 0 },
    uBreath: { value: 0 },
    uNoorGlow: { value: 0 },
    uSun: { value: new THREE.Vector3() },
    uMoon: { value: new THREE.Vector3(-0.42, 0.42, -0.86).normalize() },
    uNoor: { value: new THREE.Vector3(0, 2.8, -21) },
    uLantern: { value: Array.from({ length: LANTERNS }, () => new THREE.Vector4(0, -5, 0, 0)) },
    uForm: { value: new THREE.Vector4(1, 0, 0, 0) },
    uScale: { value: 1 },
    uLevel: { value: 0 },
  };
  private readonly lanterns = Array.from({ length: LANTERNS }, () => ({ born: -1, x: 0, sway: 0, light: 0 }));
  private lanternMesh!: THREE.InstancedMesh;
  private birds!: THREE.InstancedMesh;
  private nextLantern = 0;

  constructor(small: boolean) {
    this.addSky();
    this.addLand(small);
    this.addSea(small);
    this.addPlants(small);
    this.addLanterns();
    this.addBirds();
    this.addNoor(small);
    this.settle();
  }

  get noor() { return this.uniforms.uNoor.value; }
  get dawn() { return this.uniforms.uDawn.value; }

  private material(shader: { vertex: string; fragment: string }, options: THREE.ShaderMaterialParameters = {}) {
    return new THREE.ShaderMaterial({ uniforms: this.uniforms, vertexShader: shader.vertex, fragmentShader: shader.fragment, ...options });
  }
  private add(geometry: THREE.BufferGeometry, material: THREE.Material, order = 0) {
    const mesh = new THREE.Mesh(geometry, material);
    mesh.frustumCulled = false;
    mesh.renderOrder = order;
    this.scene.add(mesh);
    return mesh;
  }

  private addSky() {
    this.add(new THREE.SphereGeometry(1, 48, 32), this.material(SKY, { side: THREE.BackSide, depthWrite: false, depthFunc: THREE.LessEqualDepth }), 1);
    this.add(islands(), this.material(ISLAND, { side: THREE.DoubleSide }));
  }

  private addLand(small: boolean) {
    const n = small ? 150 : 240;
    const bumpy = (x: number, z: number) => {
      const h = ground(x, z);
      const beach = THREE.MathUtils.smoothstep(h, -0.4, 0.5);
      const dune = THREE.MathUtils.smoothstep(h, 0.6, 3);
      return h + beach * 0.035 * Math.sin(x * 0.9 + z * 0.5) * Math.cos(z * 1.1 - x * 0.3)
        + dune * (0.55 * Math.sin(x * 0.23 + 1) * Math.cos(z * 0.19) + 0.22 * Math.sin(x * 0.61 + z * 0.53));
    };
    this.add(field(n, n, bumpy, [70, 330], -4), this.material(SAND));
  }

  private addSea(small: boolean) {
    const n = small ? 150 : 230;
    const geometry = field(n, n, () => 0, [22, 1000], -14);
    // Leave out the part that would lie under the dunes
    const p = geometry.getAttribute('position');
    const index = Array.from(geometry.getIndex()!.array);
    const kept: number[] = [];
    for (let i = 0; i < index.length; i += 3) {
      if ([0, 1, 2].some((k) => ground(p.getX(index[i + k]), p.getZ(index[i + k])) < -0.2)) kept.push(index[i], index[i + 1], index[i + 2]);
    }
    geometry.setIndex(kept);
    this.add(geometry, this.material(SEA, { transparent: true, defines: { WAVES: small ? 5 : 7 } }), 2);
  }

  private scatter(geometry: THREE.BufferGeometry, material: THREE.Material, spots: { x: number; z: number; y?: number; size: number | [number, number, number]; turn: number }[]) {
    const mesh = new THREE.InstancedMesh(geometry, material, spots.length);
    const m = new THREE.Matrix4();
    spots.forEach((s, i) => {
      const size = Array.isArray(s.size) ? new THREE.Vector3(...s.size) : new THREE.Vector3(s.size, s.size, s.size);
      m.compose(new THREE.Vector3(s.x, ground(s.x, s.z) + (s.y ?? 0), s.z), new THREE.Quaternion().setFromEuler(new THREE.Euler(0, s.turn, 0)), size);
      mesh.setMatrixAt(i, m);
    });
    mesh.frustumCulled = false;
    this.scene.add(mesh);
  }

  private addPlants(small: boolean) {
    const plant = this.material(PLANT, { side: THREE.DoubleSide });
    const random = seeded(7);
    // A palm on each side frames the view; the rest thin out along the cove
    this.scatter(palm(3, 6.4, 2.3), plant, [
      { x: -13.4, z: -10.6, size: 0.95, turn: 0.15 },
      { x: 15.8, z: -11.8, size: 1.1, turn: 3.0 },
      { x: -22, z: -10.5, size: 1.25, turn: 0.8 },
      { x: 28, z: -16, size: 1.1, turn: 3.3 },
      { x: -4, z: 9, size: 1.1, turn: 1.2 },
    ]);
    this.scatter(palm(11, 5.2, 1.4), plant, [
      { x: -15.2, z: -10.2, size: 1.0, turn: 5.9 },
      { x: 17.4, z: -11.2, size: 0.95, turn: 3.9 },
      { x: -17, z: -6.2, size: 1.2, turn: 0.2 },
      { x: 21, z: -9.8, size: 1.2, turn: 2.2 },
      { x: 7, z: 8, size: 1.2, turn: 4.1 },
      { x: -34, z: -21.5, size: 1.4, turn: 1.0 },
    ]);
    const stones: Parameters<World['scatter']>[2] = [];
    for (const [cx, cz, many, big] of [[-19, -11.5, 9, 1.1], [24, -16, 11, 1.4], [-50, -46, 9, 3.6], [58, -56, 9, 4.2], [4.6, -4.6, 3, 0.28]]) {
      for (let i = 0; i < many; i++) {
        const s = big * (0.35 + random() * 0.85);
        stones.push({ x: cx + (random() - 0.5) * big * 5, z: cz + (random() - 0.5) * big * 4, y: s * 0.05, size: [s * 1.2, s * 0.8, s], turn: random() * 6 });
      }
    }
    this.scatter(rock(5), plant, stones);

    const tufts: Parameters<World['scatter']>[2] = [];
    const wanted = small ? 260 : 620;
    for (let tries = 0; tufts.length < wanted && tries < 20000; tries++) {
      const x = (random() - 0.5) * 70;
      const z = random() * 46 - 28;
      const h = ground(x, z);
      if (h > 0.55 + random() * 1.1 && Math.hypot(x, z) > 4.5) tufts.push({ x, z, y: -0.03, size: 0.7 + random() * 0.8, turn: random() * 6 });
    }
    this.scatter(grassTuft(2), plant, tufts);
  }

  private addLanterns() {
    const geometry = new THREE.CylinderGeometry(0.16, 0.13, 0.32, 4, 1).rotateY(Math.PI / 4);
    geometry.setAttribute('aLight', new THREE.InstancedBufferAttribute(new Float32Array(LANTERNS), 1));
    this.lanternMesh = new THREE.InstancedMesh(geometry, this.material(LANTERN), LANTERNS);
    this.lanternMesh.frustumCulled = false;
    this.scene.add(this.lanternMesh);
  }

  /** Something was said: it is set on the water as a light, and drifts out to sea. */
  release() {
    const l = this.lanterns[this.nextLantern];
    this.nextLantern = (this.nextLantern + 1) % LANTERNS;
    l.born = this.time;
    l.x = (this.nextLantern % 2 ? 1 : -1) * (1.2 + (this.nextLantern * 0.37) % 1.5);
    l.sway = this.nextLantern * 1.7;
  }

  private addBirds() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, -0.12, 0, 0, 0.12, 0.9, 0, 0.05, 0, 0, -0.12, -0.9, 0, 0.05, 0, 0, 0.12], 3));
    this.birds = new THREE.InstancedMesh(g, new THREE.ShaderMaterial({
      uniforms: this.uniforms,
      side: THREE.DoubleSide,
      vertexShader: `uniform float uTime; void main() {
        vec3 p = position; float n = float(gl_InstanceID);
        p.y += abs(p.x) * (0.25 + 0.55 * sin(uTime * 5.5 + n * 1.9) * smoothstep(-0.3, 0.5, sin(uTime * 0.5 + n)));
        gl_Position = projectionMatrix * viewMatrix * instanceMatrix * vec4(p, 1.0); }`,
      fragmentShader: 'void main() { gl_FragColor = vec4(0.16, 0.20, 0.22, 1.0); }',
    }), 7);
    this.birds.frustumCulled = false;
    this.birds.visible = false;
    this.scene.add(this.birds);
  }

  private addNoor(small: boolean) {
    const strands = small ? 26 : 40;
    const points = small ? 260 : 420;
    const data = new Float32Array(strands * points * 2 * 3);
    const index: number[] = [];
    for (let s = 0, k = 0; s < strands; s++) {
      for (let p = 0; p < points; p++) {
        const v = (s * points + p) * 2;
        for (const side of [-1, 1]) {
          data[k++] = p / (points - 1);
          data[k++] = s / (strands - 1);
          data[k++] = side;
        }
        if (p < points - 1) index.push(v, v + 1, v + 2, v + 2, v + 1, v + 3);
      }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('aPoint', new THREE.BufferAttribute(data, 3));
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(data.length), 3));
    g.setIndex(index);
    this.add(g, this.material(THREAD, {
      transparent: true, depthWrite: false, side: THREE.DoubleSide,
      blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
    }), 3);
  }

  /** Jump straight to the current mood, for the first frame. */
  settle() {
    this.uniforms.uDawn.value = this.mood.dawn;
    this.now.scale = this.mood.scale;
    this.now.forms = FORMS.map((f) => (f === this.mood.form ? 1 : 0));
    this.update(0);
  }

  update(dt: number) {
    const u = this.uniforms;
    this.time += dt;
    const ease = (rate: number) => 1 - Math.exp(-dt * rate);
    const guided = this.breathStart !== null;
    const target = breathAt(guided ? (performance.now() - this.breathStart!) / 1000 : this.time).full;
    this.breath += (target - this.breath) * ease(guided ? 5 : 1.5);

    u.uTime.value = this.time;
    u.uBreath.value = this.breath;
    // The sky never jumps: a full night to morning takes about half a minute
    const step = dt * 0.035;
    u.uDawn.value += THREE.MathUtils.clamp(this.mood.dawn - u.uDawn.value, -step * 3, step);
    const dawn = u.uDawn.value;
    u.uSun.value.set(0.30, -0.09 + dawn * 0.30, -1).normalize();
    u.uNoorGlow.value += (this.mood.glow - u.uNoorGlow.value) * ease(1.2);
    this.now.forms = this.now.forms.map((w, i) => w + ((FORMS[i] === this.mood.form ? 1 : 0) - w) * ease(1.4));
    u.uForm.value.fromArray(this.now.forms);
    this.now.scale += (this.mood.scale - this.now.scale) * ease(1.4);
    u.uScale.value = this.now.scale * 2.3 * (guided ? 0.62 + 0.62 * this.breath : 1 + 0.03 * Math.sin(this.time * 0.7));
    this.now.level += (signal.level - this.now.level) * ease(12);
    u.uLevel.value = this.now.level;
    u.uNoor.value.y = 2.8 + 0.16 * Math.sin(this.time * 0.35);

    this.moveLanterns();
    this.moveBirds(dawn);
  }

  private moveLanterns() {
    const lights = this.lanternMesh.geometry.getAttribute('aLight') as THREE.InstancedBufferAttribute;
    const m = new THREE.Matrix4();
    const turn = new THREE.Quaternion();
    this.lanterns.forEach((l, i) => {
      const age = this.time - l.born;
      const alive = l.born >= 0;
      const x = l.x * (1 + age * 0.012) + 0.4 * Math.sin(age * 0.12 + l.sway);
      const z = -8.1 - 13 * (1 - Math.exp(-age * 0.022)) - age * 0.045;
      const y = -0.56 + 0.13 * this.breath + 0.15 + 0.03 * Math.sin(age * 1.3 + l.sway);
      l.light = alive ? Math.min(age / 2, 1) * Math.max(0, 1 - age / 420) : 0;
      this.uniforms.uLantern.value[i].set(x, y + 0.02, z, l.light);
      lights.setX(i, l.light);
      turn.setFromEuler(new THREE.Euler(0.05 * Math.sin(age * 1.1), age * 0.05 + l.sway, 0.06 * Math.sin(age * 0.9 + 1)));
      m.compose(new THREE.Vector3(x, alive ? y : -9, z), turn, new THREE.Vector3(1, 1, 1));
      this.lanternMesh.setMatrixAt(i, m);
    });
    lights.needsUpdate = true;
    this.lanternMesh.instanceMatrix.needsUpdate = true;
  }

  private moveBirds(dawn: number) {
    this.birds.visible = dawn > 0.5;
    if (!this.birds.visible) return;
    const m = new THREE.Matrix4();
    for (let i = 0; i < 7; i++) {
      const a = this.time * 0.045 + i * 0.13 + (i % 3) * 0.05;
      const r = 62 + (i % 4) * 5;
      const p = new THREE.Vector3(Math.cos(a) * r - 6, 15 + (i % 3) * 2 + Math.sin(this.time * 0.3 + i) * 1.5, -78 + Math.sin(a) * r * 0.5);
      m.compose(p, new THREE.Quaternion().setFromEuler(new THREE.Euler(0, -a, 0.2)), new THREE.Vector3(1.1, 1.1, 1.1));
      this.birds.setMatrixAt(i, m);
    }
    this.birds.instanceMatrix.needsUpdate = true;
  }

  dispose() {
    this.scene.traverse((o) => {
      if (o instanceof THREE.Mesh) {
        o.geometry.dispose();
        (o.material as THREE.Material).dispose();
      }
    });
  }
}
