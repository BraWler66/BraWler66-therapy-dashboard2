import * as THREE from 'three';

export interface Choice { id: string; label: string; strong?: boolean }
export interface PanelView { text: string; note?: string; choices: Choice[]; listening?: boolean; urgent?: boolean }

const PIXELS = 620; // per metre
const PAPER = '#eef3ec';
const EMBER = '#ff9270';

function family(name: string, fallback: string) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;
}
function wrap(ctx: CanvasRenderingContext2D, text: string, width: number) {
  return text.split('\n').flatMap((paragraph) => {
    const lines = [''];
    for (const word of paragraph.split(/\s+/)) {
      const longer = `${lines[lines.length - 1]} ${word}`.trim();
      if (ctx.measureText(longer).width > width && lines[lines.length - 1]) lines.push(word);
      else lines[lines.length - 1] = longer;
    }
    return lines;
  });
}

/** A flat piece of glass with writing on it, sized to its text. */
class Sheet {
  readonly mesh: THREE.Mesh<THREE.PlaneGeometry, THREE.MeshBasicMaterial>;
  readonly height: number;
  shown = 0;

  constructor(readonly width: number, paint: (ctx: CanvasRenderingContext2D, w: number) => number, draw: (ctx: CanvasRenderingContext2D, w: number, h: number) => void) {
    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d')!;
    canvas.width = Math.round(width * PIXELS);
    canvas.height = Math.ceil(paint(ctx, canvas.width));
    draw(ctx, canvas.width, canvas.height);
    this.height = canvas.height / PIXELS;
    const map = new THREE.CanvasTexture(canvas);
    map.colorSpace = THREE.SRGBColorSpace;
    map.anisotropy = 8;
    this.mesh = new THREE.Mesh(
      new THREE.PlaneGeometry(width, this.height),
      new THREE.MeshBasicMaterial({ map, transparent: true, opacity: 0, depthTest: false, depthWrite: false }),
    );
    this.mesh.renderOrder = 10;
  }
  dispose() {
    this.mesh.geometry.dispose();
    this.mesh.material.map?.dispose();
    this.mesh.material.dispose();
  }
}

class Button extends Sheet {
  warmth = 0;
  constructor(readonly choice: Choice, width: number) {
    const font = `600 34px ${family('--font-body', 'sans-serif')}`;
    super(width, (ctx, w) => {
      ctx.font = font;
      return wrap(ctx, choice.label, w - 80).length * 42 + 44;
    }, (ctx, w, h) => {
      ctx.beginPath();
      ctx.roundRect(3, 3, w - 6, h - 6, Math.min(h / 2, 44));
      ctx.fillStyle = choice.strong ? PAPER : 'rgba(5, 20, 19, 0.80)';
      ctx.fill();
      ctx.strokeStyle = choice.strong ? PAPER : 'rgba(238, 243, 236, 0.45)';
      ctx.lineWidth = 2.5;
      ctx.stroke();
      ctx.font = font;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillStyle = choice.strong ? '#06110f' : PAPER;
      const lines = wrap(ctx, choice.label, w - 80);
      lines.forEach((l, i) => ctx.fillText(l, w / 2, h / 2 + (i - (lines.length - 1) / 2) * 42 + 2));
    });
  }
}

/** Words and choices that hang in the air in front of a seated visitor. */
export class Panels {
  readonly group = new THREE.Group();
  onChoose: (id: string) => void = () => {};

  private message: Sheet | null = null;
  private buttons: Button[] = [];
  private leaving: Sheet[] = [];
  private readonly ray = new THREE.Raycaster();
  private readonly beams: { line: THREE.Line; dot: THREE.Mesh }[] = [];
  private key = '';

  constructor() { this.group.visible = false; }

  /** The line that shows where a controller or hand is pointing. */
  pointer(i: number) {
    const holder = new THREE.Group();
    const line = new THREE.Line(
      new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(0, 0, -0.04), new THREE.Vector3(0, 0, -1)]),
      new THREE.LineBasicMaterial({ color: 0xffe3cf, transparent: true, opacity: 0.45, depthTest: false }),
    );
    const dot = new THREE.Mesh(new THREE.CircleGeometry(0.009, 20), new THREE.MeshBasicMaterial({ color: 0xffe3cf, transparent: true, depthTest: false }));
    line.renderOrder = 11;
    dot.renderOrder = 12;
    dot.visible = false;
    holder.add(line, dot);
    this.beams[i] = { line, dot };
    return holder;
  }

  show(view: PanelView) {
    const key = JSON.stringify(view);
    if (key === this.key) return;
    this.key = key;
    for (const s of [this.message, ...this.buttons]) if (s) this.leaving.push(s);
    this.message = view.text ? this.write(view) : null;
    this.buttons = [];

    // The eye rests on the horizon, so words sit just under it and choices below them
    let y = 1.24;
    if (this.message) {
      this.message.mesh.position.set(0, y - this.message.height / 2, -2.5);
      y -= this.message.height;
      this.group.add(this.message.mesh);
    }
    // The way out always waits in the same place, so it is easy to find and never pressed by accident
    const aside = view.choices.find((c) => c.id === 'leave' && !c.strong);
    const choices = view.choices.filter((c) => c !== aside);
    const columns = choices.length > 3 ? 2 : 1;
    const width = columns === 2 ? 0.98 : 1.15;
    y -= 0.01;
    for (let i = 0; i < choices.length; i += columns) {
      const row = choices.slice(i, i + columns).map((c) => new Button(c, width));
      const height = Math.max(...row.map((b) => b.height));
      row.forEach((b, k) => {
        const x = (k - (row.length - 1) / 2) * (width + 0.05);
        b.mesh.position.set(x, y - height / 2, -2.35);
        b.mesh.rotation.y = -x * 0.22;
        this.group.add(b.mesh);
        this.buttons.push(b);
      });
      y -= height + 0.035;
    }
    if (aside) {
      const b = new Button(aside, 0.62);
      b.mesh.position.set(1.62, 1.06, -2.1);
      b.mesh.rotation.y = -0.6;
      this.group.add(b.mesh);
      this.buttons.push(b);
    }
  }

  private write(view: PanelView) {
    const long = view.text.length > 170;
    const size = long ? 42 : 56;
    const leading = size * 1.24;
    const display = `500 ${size}px ${family('--font-display', 'sans-serif')}`;
    const small = `400 33px ${family('--font-body', 'sans-serif')}`;
    const edge = 90;
    let lines: string[] = [];
    let notes: string[] = [];
    return new Sheet(2.25, (ctx, w) => {
      ctx.font = display;
      lines = wrap(ctx, view.text, w - edge * 2);
      ctx.font = small;
      notes = view.note ? wrap(ctx, view.note, w - edge * 2) : [];
      return lines.length * leading + notes.length * 44 + (notes.length ? 26 : 0) + 100;
    }, (ctx, w, h) => {
      // Dusk gathered softly behind the words keeps them readable against a bright sky
      ctx.filter = 'blur(26px)';
      ctx.fillStyle = view.urgent ? 'rgba(74, 22, 10, 0.90)' : 'rgba(4, 18, 17, 0.62)';
      ctx.beginPath();
      ctx.roundRect(46, 36, w - 92, h - 72, 60);
      ctx.fill();
      ctx.filter = 'none';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillStyle = PAPER;
      ctx.font = display;
      lines.forEach((l, i) => ctx.fillText(l, w / 2, 50 + leading * (i + 0.5)));
      ctx.font = small;
      ctx.fillStyle = view.listening ? EMBER : '#c3d2cb';
      notes.forEach((l, i) => ctx.fillText(l, w / 2, 76 + lines.length * leading + 44 * (i + 0.5)));
    });
  }

  private hit(hand: THREE.Object3D) {
    this.ray.ray.origin.setFromMatrixPosition(hand.matrixWorld);
    this.ray.ray.direction.set(0, 0, -1).transformDirection(hand.matrixWorld);
    const found = this.ray.intersectObjects(this.buttons.map((b) => b.mesh))[0];
    return found ? { button: this.buttons.find((b) => b.mesh === found.object)!, distance: found.distance } : null;
  }

  press(hand: THREE.Object3D) {
    const found = this.group.visible ? this.hit(hand) : null;
    if (found && found.button.shown > 0.5) this.onChoose(found.button.choice.id);
  }

  update(dt: number, hands: THREE.Object3D[], head: THREE.Vector3) {
    // Meet the visitor's eyes, whether they sit low or stand
    const lift = THREE.MathUtils.clamp(head.y - 1.35, -0.6, 0.6);
    this.group.position.y += (lift - this.group.position.y) * (1 - Math.exp(-dt * 1.5));

    const over = new Set<Button>();
    hands.forEach((hand, i) => {
      const found = this.hit(hand);
      if (found) over.add(found.button);
      const beam = this.beams[i];
      if (!beam) return;
      beam.line.scale.z = found ? found.distance : 1.6;
      beam.dot.visible = !!found;
      if (found) beam.dot.position.z = -found.distance + 0.01;
    });
    const fade = (s: Sheet, to: number, rate: number) => {
      s.shown += (to - s.shown) * (1 - Math.exp(-dt * rate));
      s.mesh.material.opacity = s.shown;
    };
    if (this.message) fade(this.message, 1, 3);
    this.buttons.forEach((b, i) => {
      fade(b, 1, 3.4 - Math.min(i * 0.25, 1.6));
      b.warmth += ((over.has(b) ? 1 : 0) - b.warmth) * (1 - Math.exp(-dt * 12));
      b.mesh.scale.setScalar(1 + b.warmth * 0.05);
      b.mesh.material.color.setRGB(1, 1 - b.warmth * 0.18, 1 - b.warmth * 0.34);
    });
    this.leaving = this.leaving.filter((s) => {
      fade(s, 0, 9);
      if (s.shown > 0.02) return true;
      this.group.remove(s.mesh);
      s.dispose();
      return false;
    });
  }

  dispose() {
    for (const s of [this.message, ...this.buttons, ...this.leaving]) s?.dispose();
    this.beams.forEach((b) => {
      b.line.geometry.dispose();
      b.dot.geometry.dispose();
    });
  }
}
