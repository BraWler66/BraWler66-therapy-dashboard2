'use client';

import { useRouter } from 'next/navigation';
import { FormEvent, useCallback, useEffect, useRef, useState } from 'react';
import { ArrowUp } from 'lucide-react';
import { Sound } from '@/components/shore/sound';
import { Stage } from '@/components/shore/stage';
import { useVisit } from '@/components/shore/useVisit';
import { Crisis } from '@/components/user/Crisis';
import { Breathing, Said } from '@/components/ui/Words';
import { api, auth, explain } from '@/lib/api';
import { notify } from '@/lib/store';
import { save } from '@/lib/utils';

export default function Shore() {
  const router = useRouter();
  const canvas = useRef<HTMLCanvasElement>(null);
  const stage = useRef<Stage | null>(null);
  const sound = useRef<Sound | null>(null);
  const [arrived, setArrived] = useState(false);
  const [immersed, setImmersed] = useState(false);
  const [headset, setHeadset] = useState(false);
  const [broken, setBroken] = useState(false);
  const [draft, setDraft] = useState('');
  /** True once the sand is bright enough to need dark words */
  const [day, setDay] = useState(false);

  const leave = useCallback(() => {
    stage.current?.leaveVR();
    router.push('/user/dashboard');
  }, [router]);
  const visit = useVisit({ sound, immersed, onLeave: leave });
  const { view, mood, choose, breathing, spoken, phase } = visit;

  useEffect(() => {
    if (auth.role() !== 'user') { router.replace('/login'); return; }
    let world: Stage;
    try { world = new Stage(canvas.current!); } catch { setBroken(true); return; }
    stage.current = world;
    let last = 0;
    world.onVR = setImmersed;
    world.onFrame = () => {
      const { breath, dawn } = world.world;
      sound.current?.follow(breath, breath >= last, dawn);
      last = breath;
      setDay(dawn > 0.8);
    };
    Stage.headsetReady().then(setHeadset);
    return () => {
      stage.current = null;
      world.dispose();
      sound.current?.close();
      sound.current = null;
      document.documentElement.dataset.time = 'night';
    };
  }, [router]);

  // Hand each new moment to the world and to the panels inside the headset
  useEffect(() => { if (stage.current) Object.assign(stage.current.world.mood, mood); });
  useEffect(() => {
    if (!stage.current) return;
    stage.current.panels.group.visible = immersed;
    stage.current.panels.onChoose = choose;
    if (immersed) stage.current.panels.show(view);
  });
  useEffect(() => {
    if (stage.current) stage.current.world.breathStart = breathing ? performance.now() : null;
  }, [breathing]);
  useEffect(() => {
    if (!spoken) return;
    stage.current?.world.release();
    sound.current?.chime();
  }, [spoken]);
  useEffect(() => { document.documentElement.dataset.time = day ? 'dawn' : 'night'; }, [day]);

  useEffect(() => {
    const steer = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLTextAreaElement) return;
      const by = { ArrowLeft: [0.2, 0], ArrowRight: [-0.2, 0], ArrowUp: [0, 0.12], ArrowDown: [0, -0.12] }[e.key];
      if (by) { e.preventDefault(); stage.current?.turn(by[0], by[1]); }
    };
    window.addEventListener('keydown', steer);
    return () => window.removeEventListener('keydown', steer);
  }, []);

  async function arrive(withHeadset: boolean) {
    sound.current ??= new Sound();
    if (withHeadset) {
      try { await stage.current!.enterVR(); } catch {
        notify('The headset did not start. Check that it is connected and awake, then try again.', true);
        return;
      }
    }
    setArrived(true);
  }

  async function submit(e?: FormEvent) {
    e?.preventDefault();
    const text = draft.trim();
    if (!text || !visit.canType) return;
    setDraft('');
    if (!(await visit.say(text))) setDraft((d) => d || text);
  }

  async function download() {
    const id = visit.session.current!;
    try { save(await api.reportFile(id), `session-report-${id}.pdf`); } catch (e) { notify(explain(e), true); }
  }

  if (broken) {
    return (
      <main className="grid h-dvh place-content-center gap-6 px-6 text-center">
        <h1 className="text-4xl">This browser cannot draw the shore</h1>
        <p>Turn on hardware acceleration in its settings, or use a recent Chrome or Edge.</p>
        <p><button className="button" onClick={leave}>Go back</button></p>
      </main>
    );
  }

  const listening = phase === 'thinking' || phase === 'looking' || phase === 'writing';
  return (
    <div className="fixed inset-0 overflow-hidden">
      <canvas ref={canvas} aria-hidden="true" className="absolute inset-0 h-full w-full cursor-grab touch-none active:cursor-grabbing" />

      {!arrived ? (
        <main className="shore-words pointer-events-none absolute inset-x-0 bottom-0 flex flex-col items-start px-6 pb-10 pt-40 md:px-10">
          <h1 className="text-[clamp(3.4rem,11vw,9rem)] leading-[0.9]"><Breathing>The shore</Breathing></h1>
          <p className="mt-5 max-w-xl text-xl">A quiet beach before sunrise. Talk, breathe with the sea, and let the morning come. Sound on, sitting down.</p>
          <div className="pointer-events-auto mt-7 flex flex-wrap gap-3">
            {headset && <button className="button" onClick={() => arrive(true)}>Put on your headset</button>}
            <button className={headset ? 'button-quiet' : 'button'} onClick={() => arrive(false)}>{headset ? 'Stay on this screen' : 'Step onto the sand'}</button>
            <button className="button-quiet" onClick={leave}>Go back</button>
          </div>
          {!headset && <p className="mt-5 text-soft">Open this page in a VR headset&apos;s browser to stand here for real.</p>}
        </main>
      ) : (
        <main className="shore-words pointer-events-none absolute inset-x-0 bottom-0 flex max-h-dvh flex-col items-center px-5 pb-5 pt-14 text-center">
          <div className="pointer-events-auto flex min-h-0 w-full max-w-3xl flex-col items-center overflow-y-auto">
            {visit.crisis && (phase === 'crisis' || phase === 'done') ? <Crisis /> : (
              <div aria-live="polite" className="w-full">
                <p className={`font-display leading-[1.2] ${breathing ? 'text-[clamp(2.4rem,6vw,4.6rem)]' : 'text-[clamp(1.35rem,2.6vw,2.1rem)]'}`} style={{ fontStretch: '92%' }}>
                  {listening ? <span className="working">{view.text}</span> : <Said key={view.text}>{view.text}</Said>}
                </p>
                {view.note && <p className={`mt-3 ${view.listening ? 'text-ember' : ''}`}>{view.note}</p>}
              </div>
            )}
            <div className="mt-5 flex flex-wrap justify-center gap-2 pb-1">
              {view.choices.map((c) => (
                <button key={c.id} className={c.strong ? 'button' : 'button-quiet shore-choice'} onClick={() => choose(c.id)}>{c.label}</button>
              ))}
              {phase === 'done' && <button className="button-quiet shore-choice" onClick={download}>Download my report</button>}
              {headset && !immersed && <button className="button-quiet shore-choice" onClick={() => arrive(true)}>Put on your headset</button>}
            </div>
          </div>
          {visit.canType && (
            <form onSubmit={submit} className="glass pointer-events-auto mt-4 flex w-full max-w-3xl items-end gap-2 rounded-[1.9rem] p-2 pl-6">
              <textarea
                rows={1} autoFocus value={draft} maxLength={5000} aria-label="Your message" placeholder="Say anything"
                className="max-h-32 min-h-[3rem] flex-1 resize-none bg-transparent py-[0.7rem] text-lg placeholder:text-soft focus:outline-none [field-sizing:content]"
                onChange={(e) => setDraft(e.target.value)}
                onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); submit(); } }}
              />
              <button type="submit" disabled={!draft.trim()} aria-label="Send" className="grid h-12 w-12 shrink-0 place-items-center rounded-full bg-ink text-[var(--button-ink)] transition-opacity disabled:opacity-30"><ArrowUp size={21} /></button>
            </form>
          )}
        </main>
      )}
    </div>
  );
}
