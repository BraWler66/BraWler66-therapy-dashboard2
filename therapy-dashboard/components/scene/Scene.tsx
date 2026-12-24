'use client';

import { usePathname } from 'next/navigation';
import { useEffect, useRef } from 'react';
import { Form, signal, useSceneStore } from '@/lib/scene';
import {
  BACKDROP_FRAGMENT, BACKDROP_VERTEX, DUST_FRAGMENT, DUST_VERTEX, THREAD_FRAGMENT, THREAD_VERTEX,
} from './shaders';

const FORMS: Form[] = ['tangle', 'ring', 'line', 'knot'];
const DUST = 420;

function program(gl: WebGL2RenderingContext, vertex: string, fragment: string) {
  const handle = gl.createProgram()!;
  for (const [type, source] of [[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]] as const) {
    const shader = gl.createShader(type)!;
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
      throw new Error(gl.getShaderInfoLog(shader) || 'Shader failed to compile');
    }
    gl.attachShader(handle, shader);
  }
  gl.linkProgram(handle);
  if (!gl.getProgramParameter(handle, gl.LINK_STATUS)) {
    throw new Error(gl.getProgramInfoLog(handle) || 'Program failed to link');
  }
  const cache = new Map<string, WebGLUniformLocation | null>();
  return {
    handle,
    at(name: string) {
      if (!cache.has(name)) cache.set(name, gl.getUniformLocation(handle, name));
      return cache.get(name)!;
    },
  };
}

function start(canvas: HTMLCanvasElement) {
  const gl = canvas.getContext('webgl2', { antialias: true, alpha: false, powerPreference: 'low-power' });
  if (!gl) return () => {};

  const small = window.innerWidth < 768;
  const strands = small ? 44 : 84;
  const points = small ? 520 : 860;
  const still = window.matchMedia('(prefers-reduced-motion: reduce)');

  const backdrop = program(gl, BACKDROP_VERTEX, BACKDROP_FRAGMENT);
  const thread = program(gl, THREAD_VERTEX, THREAD_FRAGMENT);
  const dust = program(gl, DUST_VERTEX, DUST_FRAGMENT);
  const empty = gl.createVertexArray();

  const buffer = (handle: WebGLProgram, name: string, data: Float32Array, size: number) => {
    const vao = gl.createVertexArray();
    gl.bindVertexArray(vao);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
    const at = gl.getAttribLocation(handle, name);
    gl.enableVertexAttribArray(at);
    gl.vertexAttribPointer(at, size, gl.FLOAT, false, 0, 0);
    return vao;
  };
  const line = new Float32Array(strands * points * 2);
  for (let s = 0, i = 0; s < strands; s++) {
    for (let p = 0; p < points; p++) {
      line[i++] = p / (points - 1);
      line[i++] = s / (strands - 1);
    }
  }
  const threadData = buffer(thread.handle, 'aPoint', line, 2);
  const dustData = buffer(dust.handle, 'aSeed', Float32Array.from({ length: DUST * 3 }, Math.random), 3);

  const first = useSceneStore.getState().target;
  const now = {
    forms: FORMS.map((f) => (f === first.form ? 1 : 0)),
    x: first.x, y: first.y, scale: first.scale * 0.6, dawn: first.dawn, glow: 0, speed: 1, level: 0,
    px: 0, py: 0,
  };
  const pointer = { x: 0, y: 0 };
  const onMove = (e: PointerEvent) => {
    pointer.x = (e.clientX / window.innerWidth) * 2 - 1;
    pointer.y = 1 - (e.clientY / window.innerHeight) * 2;
  };
  const resize = () => {
    const ratio = Math.min(window.devicePixelRatio || 1, small ? 1.5 : 1.75);
    canvas.width = Math.round(canvas.clientWidth * ratio);
    canvas.height = Math.round(canvas.clientHeight * ratio);
  };
  window.addEventListener('pointermove', onMove, { passive: true });
  window.addEventListener('resize', resize);
  resize();

  let frame = 0;
  let last = performance.now();
  let time = 40;
  const draw = (stamp: number) => {
    frame = requestAnimationFrame(draw);
    const dt = Math.min((stamp - last) / 1000, 0.1);
    last = stamp;
    const target = useSceneStore.getState().target;
    // Reduced motion keeps the picture and drops the movement
    const calm = still.matches;
    const ease = (rate: number) => (calm ? 1 : 1 - Math.exp(-dt * rate));
    const move = (key: 'x' | 'y' | 'scale' | 'dawn' | 'glow' | 'speed', rate: number) => {
      now[key] += (target[key] - now[key]) * ease(rate);
    };
    now.forms.forEach((w, i) => { now.forms[i] += ((FORMS[i] === target.form ? 1 : 0) - w) * ease(1.5); });
    move('x', 1.8); move('y', 1.8); move('scale', 1.6); move('dawn', 0.9); move('glow', 1.6); move('speed', 1.5);
    now.level += ((calm ? 0 : signal.level) - now.level) * ease(12);
    now.px += ((calm ? 0 : pointer.x) - now.px) * ease(2.2);
    now.py += ((calm ? 0 : pointer.y) - now.py) * ease(2.2);
    if (!calm) time += dt * now.speed;

    const { width, height } = canvas;
    const aspect = width / height;
    // On narrow screens the ring must fit the width, but the busier shapes can run past it
    const narrow = Math.min(1, aspect * 1.05);
    const fit = Math.min(1, narrow * (1 + 0.5 * (now.forms[0] + now.forms[3])));
    const cx = now.x * aspect;
    gl.viewport(0, 0, width, height);
    gl.disable(gl.BLEND);

    gl.useProgram(backdrop.handle);
    gl.bindVertexArray(empty);
    gl.uniform2f(backdrop.at('uSize'), width, height);
    gl.uniform1f(backdrop.at('uTime'), time);
    gl.uniform1f(backdrop.at('uDawn'), now.dawn);
    gl.uniform2f(backdrop.at('uCentre'), cx, now.y);
    gl.drawArrays(gl.TRIANGLES, 0, 3);

    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);

    gl.useProgram(dust.handle);
    gl.bindVertexArray(dustData);
    gl.uniform1f(dust.at('uTime'), time);
    gl.uniform1f(dust.at('uPixel'), width / canvas.clientWidth);
    gl.uniform1f(dust.at('uDawn'), now.dawn);
    gl.uniform2f(dust.at('uPointer'), now.px, now.py);
    gl.drawArrays(gl.POINTS, 0, DUST);

    gl.useProgram(thread.handle);
    gl.bindVertexArray(threadData);
    gl.uniform1f(thread.at('uTime'), time);
    gl.uniform1f(thread.at('uLevel'), now.level);
    gl.uniform1f(thread.at('uScale'), now.scale * 0.62 * fit);
    gl.uniform1f(thread.at('uAspect'), aspect);
    gl.uniform1f(thread.at('uGlow'), now.glow * (small ? 1.7 : 1));
    gl.uniform1f(thread.at('uDawn'), now.dawn);
    gl.uniform1f(thread.at('uWarmth'), now.forms[0]);
    gl.uniform4f(thread.at('uForm'), now.forms[0], now.forms[1], now.forms[2], now.forms[3]);
    gl.uniform2f(thread.at('uCentre'), cx, now.y);
    gl.uniform2f(thread.at('uPointer'), now.px, now.py);
    for (let s = 0; s < strands; s++) gl.drawArrays(gl.LINE_STRIP, s * points, points);
  };
  frame = requestAnimationFrame(draw);

  return () => {
    cancelAnimationFrame(frame);
    window.removeEventListener('pointermove', onMove);
    window.removeEventListener('resize', resize);
  };
}

/** The living thread. It sits behind every page except the shore, which draws its own world. */
export function Scene() {
  const elsewhere = usePathname() === '/shore';
  const ref = useRef<HTMLCanvasElement>(null);
  const dawn = useSceneStore((s) => s.target.dawn > 0.5);

  useEffect(() => {
    if (!ref.current || elsewhere) return;
    try {
      return start(ref.current);
    } catch (error) {
      console.error('The background could not start; the page still works.', error);
    }
  }, [elsewhere]);
  useEffect(() => {
    document.documentElement.dataset.time = dawn ? 'dawn' : 'night';
  }, [dawn]);

  if (elsewhere) return null;
  return <canvas ref={ref} aria-hidden="true" className="fixed inset-0 -z-10 h-full w-full" />;
}
