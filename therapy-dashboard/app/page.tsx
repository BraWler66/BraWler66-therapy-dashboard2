'use client';

import Link from 'next/link';
import { useEffect, useRef, useState } from 'react';
import { Breathing } from '@/components/ui/Words';
import { auth } from '@/lib/api';
import { HELPLINES, NAME, PRODUCT } from '@/lib/brand';
import { SceneTarget, useScene } from '@/lib/scene';

/** What the thread does while each part of the page is on screen. */
const SCENES: SceneTarget[] = [
  { form: 'tangle', x: 0.3, y: 0.02, scale: 1.2, dawn: 0, glow: 1, speed: 1 },
  { form: 'line', x: 0, y: 0.1, scale: 1, dawn: 0, glow: 0.9, speed: 1.2 },
  { form: 'tangle', x: 0.45, y: 0, scale: 0.85, dawn: 0, glow: 0.9, speed: 0.6 },
  { form: 'knot', x: -0.45, y: 0, scale: 1.05, dawn: 0, glow: 0.95, speed: 1.4 },
  { form: 'ring', x: 0.45, y: 0, scale: 1.1, dawn: 0, glow: 1, speed: 0.8 },
  { form: 'ring', x: 0, y: 0, scale: 1.7, dawn: 1, glow: 1, speed: 0.5 },
];

const STEPS = [
  {
    side: 'items-end text-center mx-auto',
    title: 'You speak. It becomes a line.',
    text: 'Type or talk, in your own words and your own order. There is no form to fill in, and nothing to get right.',
  },
  {
    side: 'items-center mr-auto',
    title: 'It hears the feeling inside the sentence.',
    text: 'Every message is read for emotion as you go, across 32 feelings. When it is not sure, it names nothing instead of guessing.',
    example: { said: 'I had a panic attack in the shop yesterday.', heard: 'anxiety' },
  },
  {
    side: 'items-center ml-auto',
    title: 'It works out what ties them together.',
    text: 'When you finish, it reads the whole conversation by itself, finds the likely cause beneath it, and tells you why it thinks so.',
  },
  {
    side: 'items-center mr-auto',
    title: 'Then it brings you somewhere calmer.',
    text: 'In 3D, on this screen or in a VR headset, you sit with Noor in her house by the sea. She takes you to a shore, a lake of stars or a forest stream, and writes your report when you return.',
  },
];

type Breath = 'rest' | 'in' | 'out';

export default function Landing() {
  const [at, setAt] = useState(0);
  const [breath, setBreath] = useState<Breath>('rest');
  const [breaths, setBreaths] = useState(0);
  const [home, setHome] = useState('/login');
  const page = useRef<HTMLElement>(null);

  useEffect(() => {
    const role = auth.role();
    if (role) setHome(role === 'admin' ? '/admin/dashboard' : '/user/dashboard');
    const watcher = new IntersectionObserver(
      (entries) => entries.forEach((e) => e.isIntersecting && setAt(Number((e.target as HTMLElement).dataset.scene))),
      { rootMargin: '-45% 0px -45% 0px' },
    );
    page.current?.querySelectorAll('[data-scene]').forEach((s) => watcher.observe(s));
    return () => watcher.disconnect();
  }, []);

  const scene = SCENES[at];
  useScene(
    at > 0 || breath === 'rest'
      ? scene
      : { ...scene, form: 'ring', scale: breath === 'in' ? 1.75 : 0.8, speed: 0.5 },
  );

  const breatheIn = () => setBreath('in');
  const breatheOut = () => {
    if (breath !== 'in') return;
    setBreath('out');
    setBreaths((n) => n + 1);
  };
  useEffect(() => {
    if (breath !== 'out') return;
    const timer = setTimeout(() => setBreath('rest'), 6000);
    return () => clearTimeout(timer);
  }, [breath, breaths]);

  return (
    <main ref={page}>
      <header className="absolute inset-x-0 top-0 z-10 flex items-center justify-between px-6 py-5 md:px-12">
        <p className="font-display text-xl font-semibold">{PRODUCT}</p>
        <Link href={home} className="button-quiet">{home === '/login' ? 'Come in' : 'Return to your space'}</Link>
      </header>

      <section data-scene={0} className="flex min-h-dvh flex-col justify-end px-6 pb-14 md:px-12 md:pb-16">
        <h1 className="rise text-[clamp(2.4rem,13.4vw,14rem)] leading-[0.86]" style={{ fontWeight: 600 }}>
          <Breathing>Untangle</Breathing>
        </h1>
        <div className="rise mt-8 flex flex-wrap items-end justify-between gap-x-12 gap-y-8" style={{ '--wait': '350ms' } as React.CSSProperties}>
          <p className="max-w-[34rem] text-xl md:text-2xl">
            Meet {NAME}, an AI presence that listens, works out what is underneath, and guides you through it on its own.
          </p>
          <div className="flex flex-wrap items-center gap-3">
            <Link href={home} className="button">Enter your space</Link>
            <a href="/game" className="button-quiet">Step inside in 3D</a>
            <button
              className="button-quiet min-w-[12.5rem] touch-none select-none"
              onPointerDown={(e) => { e.currentTarget.setPointerCapture(e.pointerId); breatheIn(); }}
              onPointerUp={breatheOut} onPointerCancel={breatheOut}
              onKeyDown={(e) => { if (!e.repeat && (e.key === ' ' || e.key === 'Enter')) { e.preventDefault(); breatheIn(); } }}
              onKeyUp={(e) => (e.key === ' ' || e.key === 'Enter') && breatheOut()}
              onContextMenu={(e) => e.preventDefault()}
            >
              <span aria-live="polite">
                {breath === 'in' ? 'Breathe in, then let go'
                  : breath === 'out' ? 'And slowly out'
                  : breaths ? 'Hold for another breath' : 'Hold to breathe'}
              </span>
            </button>
          </div>
        </div>
      </section>

      {STEPS.map((step, i) => (
        <section key={step.title} data-scene={i + 1} className={`flex min-h-dvh px-6 py-24 md:px-12 ${step.side.split(' ')[0]}`}>
          <div className={`max-w-xl ${step.side.split(' ').slice(1).join(' ')}`}>
            <h2 className="text-[clamp(2.3rem,5vw,4.4rem)]">{step.title}</h2>
            <p className="mt-6 text-xl text-soft">{step.text}</p>
            {step.example && (
              <figure className="mt-10 border-l-2 border-ember pl-5">
                <blockquote className="text-2xl">{step.example.said}</blockquote>
                <figcaption className="mt-2 text-ember">Heard as {step.example.heard}</figcaption>
              </figure>
            )}
          </div>
        </section>
      ))}

      <section data-scene={5} className="flex min-h-dvh flex-col items-center justify-center px-6 py-24 text-center">
        <h2 className="text-[clamp(2.6rem,7vw,6.5rem)]">Morning, eventually.</h2>
        <p className="mt-6 max-w-md text-xl">Start with one sentence. {NAME} will take it from there.</p>
        <Link href={home} className="button mt-10">Enter your space</Link>
      </section>

      <footer data-scene={5} className="px-6 pb-10 md:px-12">
        <p className="mx-auto max-w-3xl border-t border-line pt-6 text-center">
          {PRODUCT} is a research prototype, not a doctor or an emergency service. If you are in danger in Pakistan, call{' '}
          {HELPLINES.map((h, i) => (
            <span key={h.number}>{i > 0 && ' or '}<a className="link font-semibold" href={h.href}>{h.number}</a> ({h.label})</span>
          ))}. Elsewhere, call your local emergency number.
        </p>
      </footer>
    </main>
  );
}
