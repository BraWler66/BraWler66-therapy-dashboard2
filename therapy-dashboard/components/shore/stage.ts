import * as THREE from 'three';
import { Panels } from './panels';
import { World } from './world';

const EYE = 1.35; // seated

/** Draws the world to the screen or to a headset, and turns looking and pointing into input. */
export class Stage {
  readonly world: World;
  readonly panels: Panels;
  readonly renderer: THREE.WebGLRenderer;
  readonly camera = new THREE.PerspectiveCamera(62, 1, 0.05, 2000);
  onFrame: (dt: number) => void = () => {};
  onVR: (inside: boolean) => void = () => {};

  private readonly clock = new THREE.Clock();
  /** On a screen the view tips down a little, leaving the sand free for words */
  private readonly look = { yaw: 0, pitch: -0.15, toYaw: 0, toPitch: -0.15 };
  private readonly cleanup: (() => void)[] = [];

  constructor(private readonly canvas: HTMLCanvasElement) {
    const small = window.innerWidth < 768 || /OculusBrowser|Quest|Android/i.test(navigator.userAgent);
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, small ? 1.25 : 1.5));
    this.renderer.xr.enabled = true;
    this.renderer.xr.setReferenceSpaceType('local-floor');
    this.renderer.xr.setFoveation(1);
    // A headset running on its own has far less power than one linked to a computer
    if (small) this.renderer.xr.setFramebufferScaleFactor(0.8);

    this.world = new World(small);
    this.panels = new Panels();
    this.world.scene.add(this.panels.group);
    this.camera.position.set(0, EYE, 0);
    this.world.scene.add(this.camera);
    this.listen();
    this.resize();
    this.renderer.setAnimationLoop(() => this.frame());
  }

  private on<K extends keyof WindowEventMap>(target: Window | HTMLElement, type: K, handler: (e: WindowEventMap[K]) => void) {
    target.addEventListener(type, handler as EventListener, { passive: true });
    this.cleanup.push(() => target.removeEventListener(type, handler as EventListener));
  }

  private listen() {
    let from: { x: number; y: number } | null = null;
    this.on(this.canvas, 'pointerdown', (e) => {
      from = { x: e.clientX, y: e.clientY };
      this.canvas.setPointerCapture(e.pointerId);
    });
    this.on(this.canvas, 'pointermove', (e) => {
      if (!from) return;
      this.turn((e.clientX - from.x) * 0.0028, (e.clientY - from.y) * 0.0022);
      from = { x: e.clientX, y: e.clientY };
    });
    this.on(this.canvas, 'pointerup', () => { from = null; });
    this.on(this.canvas, 'pointercancel', () => { from = null; });
    this.on(window, 'resize', () => this.resize());

    for (const i of [0, 1]) {
      const hand = this.renderer.xr.getController(i);
      hand.add(this.panels.pointer(i));
      hand.addEventListener('select', () => this.panels.press(hand));
      this.world.scene.add(hand);
    }
    const started = () => this.onVR(true);
    const ended = () => { this.resize(); this.onVR(false); };
    this.renderer.xr.addEventListener('sessionstart', started);
    this.renderer.xr.addEventListener('sessionend', ended);
  }

  /** Look around on a screen. In a headset the visitor's own head does this. */
  turn(yaw: number, pitch: number) {
    this.look.toYaw = THREE.MathUtils.clamp(this.look.toYaw + yaw, -1.9, 1.9);
    this.look.toPitch = THREE.MathUtils.clamp(this.look.toPitch + pitch, -0.7, 0.9);
  }

  private resize() {
    if (this.renderer.xr.isPresenting) return;
    const { clientWidth: w, clientHeight: h } = this.canvas;
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    this.camera.fov = w < h ? 78 : 58;
    this.camera.updateProjectionMatrix();
  }

  private frame() {
    const dt = Math.min(this.clock.getDelta(), 0.1);
    this.onFrame(dt);
    this.world.update(dt);
    if (this.renderer.xr.isPresenting) {
      this.panels.update(dt, [0, 1].map((i) => this.renderer.xr.getController(i)), this.renderer.xr.getCamera().position);
    } else {
      const ease = 1 - Math.exp(-dt * 5);
      this.look.yaw += (this.look.toYaw - this.look.yaw) * ease;
      this.look.pitch += (this.look.toPitch - this.look.pitch) * ease;
      this.camera.position.set(0, EYE, 0);
      this.camera.rotation.set(this.look.pitch, this.look.yaw, 0, 'YXZ');
    }
    this.renderer.render(this.world.scene, this.camera);
  }

  static async headsetReady() {
    try { return !!(await navigator.xr?.isSessionSupported('immersive-vr')); } catch { return false; }
  }

  async enterVR() {
    const session = await navigator.xr!.requestSession('immersive-vr', { requiredFeatures: ['local-floor'], optionalFeatures: ['hand-tracking'] });
    await this.renderer.xr.setSession(session);
  }
  leaveVR() { this.renderer.xr.getSession()?.end().catch(() => {}); }

  dispose() {
    this.leaveVR();
    this.renderer.setAnimationLoop(null);
    this.cleanup.forEach((f) => f());
    this.world.dispose();
    this.panels.dispose();
    this.renderer.dispose();
  }
}
