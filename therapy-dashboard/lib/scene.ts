import { useEffect } from 'react';
import { create } from 'zustand';

/** The shapes the thread can take. Each one stands for a state of the session. */
export type Form = 'tangle' | 'ring' | 'line' | 'knot';

export interface SceneTarget {
  form: Form;
  /** Centre of the thread on screen, from -1 (left/bottom) to 1 (right/top) */
  x: number;
  y: number;
  scale: number;
  /** 0 is night, 1 is dawn */
  dawn: number;
  /** 0 to 1. Lower it where text sits on top of the thread */
  glow: number;
  speed: number;
}

const START: SceneTarget = { form: 'tangle', x: 0, y: 0, scale: 1, dawn: 0, glow: 1, speed: 1 };

export const useSceneStore = create<{ target: SceneTarget; set: (t: Partial<SceneTarget>) => void }>(
  (set) => ({
    target: START,
    set: (t) => set((s) => ({ target: { ...s.target, ...t } })),
  }),
);

/** Voice level from 0 to 1. Read on every frame, so it is kept outside React. */
export const signal = { level: 0 };

export function useScene(target: SceneTarget) {
  const set = useSceneStore((s) => s.set);
  const key = JSON.stringify(target);
  useEffect(() => set(JSON.parse(key)), [key, set]);
}
