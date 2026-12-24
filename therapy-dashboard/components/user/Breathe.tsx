'use client';

import { useEffect, useState } from 'react';
import { useScene } from '@/lib/scene';

const STEPS = [
  { say: 'Breathe in', seconds: 4, scale: 1.75 },
  { say: 'Hold', seconds: 4, scale: 1.75 },
  { say: 'Breathe out', seconds: 6, scale: 0.7 },
];

/** A guided 4-4-6 breath, with the thread as the pacer. */
export function Breathe({ onDone }: { onDone: () => void }) {
  const [tick, setTick] = useState(0);
  useEffect(() => {
    const timer = setInterval(() => setTick((t) => t + 1), 1000);
    const leave = (e: KeyboardEvent) => e.key === 'Escape' && onDone();
    window.addEventListener('keydown', leave);
    return () => { clearInterval(timer); window.removeEventListener('keydown', leave); };
  }, [onDone]);

  let second = tick % 14;
  const step = STEPS.find((s) => (second < s.seconds ? true : ((second -= s.seconds), false)))!;
  useScene({ form: 'ring', x: 0, y: 0, scale: step.scale, dawn: 0, glow: 0.9, speed: 0.4 });

  return (
    <main className="flex h-dvh flex-col items-center justify-center text-center">
      <p key={step.say} aria-live="polite" className="rise font-display text-[clamp(2.4rem,6vw,5rem)]">{step.say}</p>
      <p aria-hidden="true" className="mt-2 text-2xl text-soft">{step.seconds - second}</p>
      <button autoFocus className="button-quiet absolute bottom-10" onClick={onDone}>That is enough for now</button>
    </main>
  );
}
