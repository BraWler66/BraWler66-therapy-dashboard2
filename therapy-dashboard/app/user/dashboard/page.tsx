'use client';

import { useRouter } from 'next/navigation';
import { FormEvent, useCallback, useEffect, useRef, useState } from 'react';
import { ArrowUp, Mic, Square, Volume2, VolumeX } from 'lucide-react';
import { Transcript } from '@/components/Transcript';
import { Breathe } from '@/components/user/Breathe';
import { Crisis } from '@/components/user/Crisis';
import { Insight } from '@/components/user/Insight';
import { Drawer } from '@/components/ui/Drawer';
import { Said } from '@/components/ui/Words';
import { api, auth, explain, visitor } from '@/lib/api';
import { NAME, PRODUCT } from '@/lib/brand';
import { SceneTarget, useScene } from '@/lib/scene';
import { notify } from '@/lib/store';
import type { Message, Session, SessionDetail } from '@/lib/types';
import { ago, count } from '@/lib/utils';
import { hush, readAloud, useRecorder } from '@/lib/voice';

type Phase = 'ready' | 'thinking' | 'finishing' | 'insight';
/** After this many messages there is enough for a useful analysis. */
const ENOUGH = 4;
const STAGES = [
  'Reading every message, and what ties them together',
  'Writing your report',
  'Letting the light in',
];

function greeting(name: string, sessions: Session[]) {
  const hour = new Date().getHours();
  const time = hour < 5 ? 'You are up late' : hour < 12 ? 'Good morning' : hour < 18 ? 'Good afternoon' : 'Good evening';
  const last = sessions.find((s) => s.message_count > 0);
  const first = name.split(' ')[0];
  return last
    ? `${time}, ${first}. We last spoke ${ago(last.start_time)}. What is with you today?`
    : `${time}, ${first}. I am ${NAME}. Tell me what is on your mind, in any order it comes.`;
}

export default function Space() {
  const router = useRouter();
  const [name, setName] = useState('');
  const [number, setNumber] = useState('');
  const [sessions, setSessions] = useState<Session[] | null>(null);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [phase, setPhase] = useState<Phase>('ready');
  const [stage, setStage] = useState(0);
  const [result, setResult] = useState<SessionDetail | null>(null);
  const [draft, setDraft] = useState('');
  const [crisis, setCrisis] = useState(false);
  const [simple, setSimple] = useState(false);
  const [canHear, setCanHear] = useState(false);
  const [aloud, setAloud] = useState(false);
  const [drawer, setDrawer] = useState<'past' | 'words' | null>(null);
  const [breathing, setBreathing] = useState(false);
  /** An unfinished visit to the shore can be read here, but not continued by typing */
  const [visit, setVisit] = useState<Message[] | null>(null);
  const input = useRef<HTMLTextAreaElement>(null);

  const refresh = useCallback(() => api.mySessions().then(setSessions), []);
  useEffect(() => {
    if (auth.role() !== 'user') { router.replace('/login'); return; }
    setName(auth.name());
    setNumber(visitor.here()?.number || '');
    refresh().catch((e) => { setSessions([]); notify(explain(e), true); });
    api.health().then((h) => setCanHear(!!h.services?.whisper_api)).catch(() => {});
    return hush;
  }, [router, refresh]);

  const spoken = messages.filter((m) => m.role === 'user').length;
  const latest = [...messages].reverse().find((m) => m.role === 'assistant');
  const mine = [...messages].reverse().find((m) => m.role === 'user');

  /** One turn, typed or spoken. On failure nothing is lost: the words go back in the box. */
  const turn = useCallback(async (send: (id: string) => Promise<{ said: string; reply: string; crisis: boolean; safe_mode: boolean }>, typed?: string) => {
    hush();
    setPhase('thinking');
    if (typed) setMessages((m) => [...m, { role: 'user', content: typed }]);
    try {
      let id = sessionId;
      if (!id) {
        id = (await api.startSession()).session_id;
        setSessionId(id);
      }
      const r = await send(id);
      setMessages((m) => [...m, ...(typed ? [] : [{ role: 'user' as const, content: r.said }]), { role: 'assistant', content: r.reply }]);
      setSimple(r.safe_mode);
      if (r.crisis) setCrisis(true);
      else if (aloud) readAloud(r.reply);
    } catch (e) {
      if (typed) {
        setMessages((m) => m.slice(0, -1));
        setDraft((d) => d || typed);
      }
      notify(explain(e), true);
    }
    setPhase('ready');
  }, [sessionId, aloud]);

  const { recording, start, stop } = useRecorder((audio) => {
    turn(async (id) => {
      const r = await api.speak(id, audio);
      return { said: r.transcription, reply: r.bot_response, crisis: r.crisis, safe_mode: r.safe_mode };
    });
  });

  function submit(e?: FormEvent) {
    e?.preventDefault();
    const text = draft.trim();
    if (!text || phase !== 'ready' || recording) return;
    setDraft('');
    turn(async (id) => {
      const r = await api.say(id, text);
      return { said: text, reply: r.bot_response, crisis: r.crisis, safe_mode: r.safe_mode };
    }, text);
  }

  async function talk() {
    if (recording) return stop();
    hush();
    if (!canHear) return notify('Voice is not connected on the server yet. You can type instead.');
    try { await start(); } catch { notify('I could not reach your microphone. Allow it in the browser, then try again.', true); }
  }

  async function finish() {
    if (!sessionId) return;
    hush();
    setPhase('finishing'); setStage(0);
    try {
      await api.analyze(sessionId);
      setStage(1);
      await api.report(sessionId);
      setStage(2);
      setResult(await api.session(sessionId));
      setPhase('insight');
      refresh().catch(() => {});
    } catch (e) {
      notify(explain(e), true);
      setPhase('ready');
    }
  }

  async function open(session: Session) {
    setDrawer(null);
    try {
      const detail = await api.session(session.session_id);
      if (detail.session_type === 'vr' && !(detail.status === 'completed' && detail.analysis)) {
        setVisit(detail.messages);
        return;
      }
      hush();
      setSessionId(detail.session_id);
      setMessages(detail.messages);
      setCrisis(!!detail.safety && detail.status !== 'completed');
      setResult(detail);
      setPhase(detail.status === 'completed' && detail.analysis ? 'insight' : 'ready');
    } catch (e) { notify(explain(e), true); }
  }

  function begin() {
    hush();
    setSessionId(null); setMessages([]); setResult(null); setCrisis(false); setSimple(false); setPhase('ready'); setDrawer(null);
    setTimeout(() => input.current?.focus(), 50);
  }

  function leave() { hush(); auth.clear(); router.push('/'); }

  // The longer you talk, the calmer and closer the thread becomes
  const settle = Math.min(spoken / 6, 1);
  const scene: SceneTarget =
    phase === 'insight' ? { form: 'ring', x: 0.55, y: 0.05, scale: 1.35, dawn: 1, glow: 0.9, speed: 0.4 }
    : phase === 'finishing' ? { form: stage < 2 ? 'knot' : 'ring', x: 0, y: 0.15, scale: 1.1 + stage * 0.15, dawn: stage === 2 ? 1 : 0, glow: 1, speed: 1.8 }
    : crisis ? { form: 'ring', x: 0, y: 0, scale: 2.1, dawn: 0, glow: 0.3, speed: 0.3 }
    : recording ? { form: 'line', x: 0, y: 0.3, scale: 1, dawn: 0, glow: 1.1, speed: 1.2 }
    : phase === 'thinking' ? { form: 'knot', x: 0, y: 0.44, scale: 0.66, dawn: 0, glow: 0.95, speed: 1.8 }
    : messages.length ? { form: 'ring', x: 0, y: 0.44, scale: 0.56 + settle * 0.12, dawn: 0, glow: 0.65 + settle * 0.3, speed: 1 - settle * 0.4 }
    : { form: 'tangle', x: 0, y: 0.34, scale: 0.78, dawn: 0, glow: 0.95, speed: 0.8 };
  useScene(scene);

  if (breathing) return <Breathe onDone={() => setBreathing(false)} />;

  return (
    <div className="flex h-dvh flex-col overflow-hidden">
      <header className="flex flex-wrap items-center justify-between gap-2 px-5 py-4 md:px-10">
        <p className="font-display text-xl font-semibold">{PRODUCT}</p>
        <nav aria-label="Your space" className="flex flex-wrap items-center gap-x-5 text-soft">
          <button className="link min-h-[2.75rem]" onClick={() => setBreathing(true)}>Breathe</button>
          <button className="link min-h-[2.75rem]" onClick={() => { refresh().catch((e) => notify(explain(e), true)); setDrawer('past'); }}>Past sessions</button>
          <button className="link min-h-[2.75rem]" onClick={leave}>Leave</button>
        </nav>
      </header>

      {phase === 'insight' && result?.analysis ? (
        <Insight session={result} onAgain={begin} onWords={() => setDrawer('words')} />
      ) : phase === 'finishing' ? (
        <main className="flex flex-1 flex-col items-center justify-end px-6 pb-[12vh] text-center" aria-live="polite">
          <h1 className="max-w-3xl text-[clamp(1.8rem,4vw,3.2rem)]"><Said key={stage}>{STAGES[stage]}</Said></h1>
          <p className="mt-4 text-soft">This can take up to a minute. You do not need to do anything.</p>
        </main>
      ) : (
        <main className="flex min-h-0 flex-1 flex-col">
          <div className="flex min-h-0 flex-1 flex-col overflow-y-auto px-5">
            <div className="mx-auto mt-auto w-full max-w-3xl pb-6 pt-10 text-center">
              {crisis && <Crisis />}
              {mine && <p className="mx-auto mb-5 line-clamp-3 max-w-xl whitespace-pre-wrap break-words text-soft">{mine.content}</p>}
              <div aria-live="polite" className={crisis ? 'text-left text-lg' : 'font-display text-[clamp(1.45rem,3vw,2.3rem)] leading-[1.22]'} style={{ fontStretch: '92%' }}>
                {phase === 'thinking' ? <p className="working">Thinking about what you said</p>
                  : recording ? <p>I am listening.</p>
                  : latest ? <p><Said key={messages.length}>{latest.content}</Said></p>
                  : sessions && name ? <p><Said>{greeting(name, sessions)}</Said></p> : null}
              </div>
              {!messages.length && phase === 'ready' && !recording && sessions && (
                <p className="rise mt-6" style={{ '--wait': '1200ms' } as React.CSSProperties}>
                  <button className="button-quiet" onClick={() => { hush(); window.location.assign('/game'); }}>Or sit with me in my house by the sea</button>
                </p>
              )}
              {phase === 'ready' && !crisis && !recording && spoken >= ENOUGH && (
                <p className="rise mt-7">
                  <button className="button-quiet" onClick={finish}>I have enough to look underneath. Shall I?</button>
                </p>
              )}
            </div>
          </div>

          <form onSubmit={submit} className="mx-auto w-full max-w-3xl px-4 pb-5">
            <div className="glass flex items-end gap-2 rounded-[1.9rem] p-2 pl-6">
              <textarea
                ref={input} rows={1} value={draft} maxLength={5000} aria-label="Your message" placeholder="Say anything"
                className="max-h-40 min-h-[3rem] flex-1 resize-none bg-transparent py-[0.7rem] text-lg placeholder:text-soft focus:outline-none [field-sizing:content]"
                onChange={(e) => setDraft(e.target.value)}
                onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); submit(); } }}
              />
              <button type="button" onClick={talk} disabled={phase !== 'ready'} aria-pressed={recording} aria-label={recording ? 'Stop and send' : 'Speak'} className={`grid h-12 w-12 shrink-0 place-items-center rounded-full transition-colors disabled:opacity-40 ${recording ? 'bg-ember text-[#06110f]' : 'hover:bg-[var(--line)]'}`}>
                {recording ? <Square size={18} /> : <Mic size={21} />}
              </button>
              <button type="submit" disabled={!draft.trim() || phase !== 'ready' || recording} aria-label="Send" className="grid h-12 w-12 shrink-0 place-items-center rounded-full bg-ink text-[var(--button-ink)] transition-opacity disabled:opacity-30">
                <ArrowUp size={21} />
              </button>
            </div>
            <div className="mt-2 flex min-h-[2.75rem] flex-wrap items-center justify-center gap-x-6 text-[0.95rem] text-soft">
              <button type="button" className="link inline-flex min-h-[2.75rem] items-center gap-2" aria-pressed={aloud} onClick={() => { if (aloud) hush(); setAloud(!aloud); }}>
                {aloud ? <Volume2 size={17} /> : <VolumeX size={17} />}{aloud ? 'Speaking aloud' : 'Speak replies aloud'}
              </button>
              {messages.length > 0 && <button type="button" className="link min-h-[2.75rem]" onClick={() => setDrawer('words')}>Read it all</button>}
              {spoken > 0 && phase === 'ready' && <button type="button" className="link min-h-[2.75rem]" onClick={finish}>Finish session</button>}
              {simple && <span>Simple replies only: my main language model is not connected.</span>}
            </div>
          </form>
        </main>
      )}

      <Drawer open={drawer === 'past'} title="Past sessions" onClose={() => setDrawer(null)}>
        <button className="button mb-6 w-full" onClick={begin}>Start a new session</button>
        {!sessions ? <p className="working">Remembering</p> : !sessions.length ? (
          <p className="text-soft">Your sessions will be kept here, so you can come back to them.</p>
        ) : (
          <ul>
            {sessions.map((s) => (
              <li key={s.session_id} className="border-b border-line">
                <button className="flex min-h-[4rem] w-full items-center justify-between gap-4 py-3 text-left transition-[padding] duration-500 hover:pl-3" onClick={() => open(s)}>
                  <span><span className="block font-semibold">{ago(s.start_time)}</span><span className="text-soft">{count(s.message_count, 'message')}{s.session_type === 'vr' && ', on the shore'}</span></span>
                  <span className="text-tide">{s.has_report ? 'Report ready' : s.session_type === 'vr' ? 'Read' : 'Continue'}</span>
                </button>
              </li>
            ))}
          </ul>
        )}
        {number && <p className="mt-8 text-soft">Your number is <span className="font-semibold text-ink">{number}</span>. In the headset, choose “I have a number” and give the same name to keep everything together. Keep it private.</p>}
      </Drawer>
      <Drawer open={drawer === 'words'} title="Everything we said" onClose={() => setDrawer(null)}>
        <Transcript messages={messages} name="You" />
      </Drawer>
      <Drawer open={!!visit} title="On the shore" onClose={() => setVisit(null)}>
        <Transcript messages={visit || []} name="You" />
      </Drawer>
    </div>
  );
}
