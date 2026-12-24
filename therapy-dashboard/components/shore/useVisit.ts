'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import { api, explain } from '@/lib/api';
import { HELPLINES, NAME } from '@/lib/brand';
import { Question, Result, shore, Turn } from '@/lib/shore';
import type { Analysis, Message } from '@/lib/types';
import { hush, readAloud, useRecorder } from '@/lib/voice';
import type { Choice, PanelView } from './panels';
import type { Sound } from './sound';
import { BREATH, breathAt, Mood } from './world';

type Phase =
  | 'talk' | 'thinking' | 'crisis' | 'looking' | 'offer' | 'breathe' | 'ask' | 'writing' | 'done';

/** After this many messages there is enough for a useful analysis. */
const ENOUGH = 4;

/** Things to say by pointing, for when there is no microphone or no words. */
const PHRASES = [
  ['I feel anxious and I cannot relax', 'Work or study is too much for me', 'I feel lonely', 'I feel sad most days', 'I cannot sleep at night', 'I am not sure, it is just heavy'],
  ['It started a few days ago', 'It has been like this for weeks', 'It has been months or longer', 'It comes and goes'],
  ['My chest feels tight', 'My thoughts keep racing', 'I feel tired all the time', 'I cannot focus on anything'],
  ['I keep it to myself', 'Someone close to me knows', 'I worry what people think of me', 'I want this to change'],
];

const CLOSING: Record<Result['outcome'], string> = {
  relieved_calm: 'You came in with a knot, and you are leaving lighter. Keep this morning with you.',
  normal: 'You are steadier than when you arrived. Come back to this shore whenever you need it.',
  doctor_referral: 'This helped less than you deserve. Please speak to a doctor or counsellor. You do not have to carry it alone.',
};

const LEAVE: Choice = { id: 'leave', label: 'Leave the shore' };

export function useVisit({ sound, immersed, onLeave }: { sound: React.RefObject<Sound | null>; immersed: boolean; onLeave: () => void }) {
  const [phase, setPhase] = useState<Phase>('talk');
  const [messages, setMessages] = useState<Message[]>([]);
  const [canHear, setCanHear] = useState(false);
  const [trouble, setTrouble] = useState('');
  const [simple, setSimple] = useState(false);
  const [crisis, setCrisis] = useState(false);
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [offer, setOffer] = useState('');
  const [breath, setBreath] = useState({ step: 0, share: 0 });
  const [questions, setQuestions] = useState<Question[]>([]);
  const [answers, setAnswers] = useState<string[]>([]);
  const [result, setResult] = useState<Result | null>(null);
  const session = useRef<string | null>(null);
  const alive = useRef(true);

  useEffect(() => {
    alive.current = true;
    api.health().then((h) => setCanHear(!!h.services?.whisper_api)).catch(() => {});
    return () => { alive.current = false; hush(); };
  }, []);

  const spoken = messages.filter((m) => m.role === 'user').length;
  const latest = [...messages].reverse().find((m) => m.role === 'assistant');

  /** Runs one step. If it fails, says why and goes back to where the visitor was. */
  const attempt = useCallback(async (during: Phase, back: Phase, work: () => Promise<void>) => {
    setTrouble('');
    setPhase(during);
    try { await work(); } catch (e) {
      if (!alive.current) return;
      setTrouble(explain(e));
      setPhase(back);
    }
  }, []);

  const quiet = useCallback(() => { hush(); sound.current?.quiet(); }, [sound]);

  /** Returns false when the message was not delivered, so typed words can be kept. */
  const turn = useCallback(async (send: (id: string) => Promise<Turn>) => {
    let delivered = false;
    quiet();
    await attempt('thinking', 'talk', async () => {
      session.current ??= (await api.startSession('vr')).session_id;
      const r = await send(session.current);
      delivered = true;
      if (!alive.current) return;
      if (r.ended) return onLeave();
      setMessages((m) => [...m, { role: 'user', content: r.said }, { role: 'assistant', content: r.reply }]);
      setSimple(r.safe_mode);
      setPhase(r.crisis ? 'crisis' : 'talk');
      if (r.crisis) return setCrisis(true);
      if (r.audio) await sound.current?.say(r.audio).catch(() => readAloud(r.reply));
      else readAloud(r.reply);
    });
    return delivered;
  }, [attempt, onLeave, quiet, sound]);

  const say = useCallback((text: string) => turn((id) => shore.say(id, text)), [turn]);
  const { recording, start, stop } = useRecorder((audio) => { turn((id) => shore.speak(id, audio)); });

  const speak = useCallback(async () => {
    quiet();
    setTrouble('');
    try { await start(); } catch { setTrouble('I could not reach your microphone. Allow it in the browser, then try again.'); }
  }, [quiet, start]);

  const ask = useCallback(async () => {
    setQuestions(await shore.questions());
    setAnswers([]);
    setPhase('ask');
  }, []);

  /** With no answers the report is written without a score. */
  const write = useCallback((given: string[], back: Phase) => attempt('writing', back, async () => {
    const id = session.current!;
    const scored = given.length ? await shore.score(id, given) : null;
    await shore.report(id);
    setResult(scored);
    setPhase('done');
  }), [attempt]);

  const look = useCallback(() => {
    quiet();
    return attempt('looking', crisis ? 'crisis' : 'talk', async () => {
      const id = session.current!;
      const found = await shore.analyze(id);
      const next = await shore.offer(id);
      setAnalysis(found);
      // After a crisis the exercise and the questions are skipped
      if (next.crisis || crisis) { setCrisis(true); return write([], 'crisis'); }
      setOffer(next.simulation_available ? '' : `${next.simulation_type} would suit you best, but it is not ready yet. Breathing by the sea is.`);
      setPhase('offer');
    });
  }, [attempt, crisis, quiet, write]);

  const endBreathing = useCallback(() => attempt('writing', 'breathe', async () => {
    await shore.finishBreathing(session.current!);
    await ask();
  }), [ask, attempt]);

  // The guided breath: words change here, while the sea and the light follow in the world
  const [length, setLength] = useState(120);
  useEffect(() => {
    if (phase !== 'breathe') return;
    const from = performance.now();
    const timer = setInterval(() => {
      const t = (performance.now() - from) / 1000;
      const { step } = breathAt(t);
      const share = Math.min(1, Math.floor((t / length) * 20) / 20);
      setBreath((b) => (b.step === step && b.share === share ? b : { step, share }));
      // End with a full breath out, never in the middle of one
      if (t >= Math.ceil(length / 14) * 14) { clearInterval(timer); endBreathing(); }
    }, 100);
    return () => clearInterval(timer);
  }, [phase, length, endBreathing]);

  const choose = useCallback((id: string) => {
    const [kind, value] = [id.split(':')[0], id.slice(id.indexOf(':') + 1)];
    if (kind === 'leave') { quiet(); onLeave(); }
    else if (kind === 'speak') speak();
    else if (kind === 'send') stop();
    else if (kind === 'phrase') say(value);
    else if (kind === 'finish') look();
    else if (kind === 'safe') setPhase('talk');
    else if (kind === 'yes') {
      attempt('offer', 'offer', async () => {
        const r = await shore.answer(session.current!, true);
        setLength((r.duration_minutes || 2) * 60);
        setBreath({ step: 0, share: 0 });
        setPhase('breathe');
      });
    } else if (kind === 'no') attempt('writing', 'offer', async () => { await shore.answer(session.current!, false); await write([], 'offer'); });
    else if (kind === 'enough') endBreathing();
    else if (kind === 'answer') {
      const next = [...answers, value];
      if (next.length < questions.length) setAnswers(next);
      else { setAnswers(next); write(next, 'ask').then(() => {}); }
    } else if (kind === 'back') setAnswers((a) => a.slice(0, -1));
  }, [answers, attempt, endBreathing, look, onLeave, questions.length, quiet, say, speak, stop, write]);

  // A failed save returns to the last question, ready to answer again
  const at = Math.min(answers.length, Math.max(questions.length - 1, 0));

  let view: PanelView;
  if (recording) {
    view = { text: 'I am listening.', note: 'Take all the time you need.', listening: true, choices: [{ id: 'send', label: 'That is all', strong: true }] };
  } else if (phase === 'crisis') {
    view = {
      text: 'Please talk to a person now.', urgent: true,
      note: `You deserve real help, and I am only an AI.${immersed ? ' Take off your headset and call' : ' Call'} ${HELPLINES.map((h) => `${h.number} (${h.label})`).join(' or ')}. Outside Pakistan, call your local emergency number.`,
      choices: [{ ...LEAVE, strong: true }, { id: 'safe', label: 'I am safe, let us keep talking' }],
    };
  } else if (phase === 'thinking') {
    view = { text: 'Thinking about what you said', choices: [] };
  } else if (phase === 'looking') {
    view = { text: 'Untangling everything you told me', note: 'This can take up to a minute. Watch the horizon.', choices: [] };
  } else if (phase === 'writing') {
    view = { text: 'One moment', note: 'I am keeping this safe for you.', choices: [] };
  } else if (phase === 'offer') {
    view = {
      text: analysis?.fallback === false ? `Underneath it all, I think this is about ${analysis.underlying_cause.replace(/\.$/, '').replace(/^[A-Z](?=[a-z])/, (c) => c.toLowerCase())}.` : 'Thank you for telling me all of this.',
      note: `${offer ? `${offer} ` : ''}Shall we breathe together while the sun comes up? The sea will keep the time.`,
      choices: [{ id: 'yes', label: 'Yes, breathe with me', strong: true }, { id: 'no', label: 'No, finish here' }, LEAVE],
    };
  } else if (phase === 'breathe') {
    view = { text: BREATH[breath.step].say, choices: [{ id: 'enough', label: 'That is enough for now' }] };
  } else if (phase === 'ask' && questions.length) {
    view = {
      text: questions[at].question, note: `${at + 1} of ${questions.length}`,
      choices: [...questions[at].choices.map((c) => ({ id: `answer:${c}`, label: c })), at ? { id: 'back', label: 'Back' } : LEAVE],
    };
  } else if (phase === 'done') {
    view = crisis
      ? { text: 'Please talk to someone today.', urgent: true, note: `${HELPLINES.map((h) => `${h.label}: ${h.number}`).join('. ')}. Your report is saved in Past sessions.`, choices: [{ ...LEAVE, strong: true }] }
      : {
        text: result ? CLOSING[result.outcome] : 'Thank you for sitting here with me.',
        note: `${result ? `Your calm score today is ${Math.round(result.final_score)} out of 100. ` : ''}Your report is saved in Past sessions.`,
        choices: [{ ...LEAVE, strong: true }],
      };
  } else {
    const used = new Set(messages.map((m) => m.content));
    // On a screen people can type, so phrases are only for the headset
    const phrases = immersed && (!canHear || !spoken) ? (PHRASES[spoken] || []).filter((p) => !used.has(p)) : [];
    view = {
      text: latest?.content || `I am ${NAME}. The sea is calm tonight. What are you carrying?`,
      note: simple && spoken === 1 ? 'Simple replies only: my main language model is not connected.' : undefined,
      choices: [
        ...(canHear ? [{ id: 'speak', label: 'Speak', strong: spoken < ENOUGH }] : []),
        ...phrases.map((p) => ({ id: `phrase:${p}`, label: p })),
        ...(spoken ? [{ id: 'finish', label: 'I have said enough', strong: spoken >= ENOUGH || (immersed && !canHear && !phrases.length) }] : []),
        LEAVE,
      ],
    };
  }
  if (trouble) view = { ...view, note: trouble, listening: true };

  // The longer you talk the lighter it gets, and breathing brings the sun up
  const light = Math.min(spoken / 6, 1) * 0.2;
  const mood: Mood =
    recording ? { form: 'line', dawn: light, scale: 1, glow: 1.1 }
    : phase === 'crisis' || (phase === 'done' && crisis) ? { form: 'ring', dawn: 0.3, scale: 1, glow: 0.35 }
    : phase === 'thinking' || phase === 'looking' ? { form: 'knot', dawn: phase === 'looking' ? 0.34 : light, scale: 1, glow: 1.15 }
    : phase === 'offer' ? { form: 'ring', dawn: 0.40, scale: 1, glow: 1 }
    : phase === 'breathe' ? { form: 'ring', dawn: 0.42 + 0.40 * breath.share, scale: 1.15, glow: 1.1 }
    : phase === 'ask' ? { form: 'ring', dawn: 0.86, scale: 0.9, glow: 0.9 }
    : phase === 'writing' ? { form: 'knot', dawn: 0.86, scale: 0.9, glow: 1 }
    : phase === 'done' ? { form: 'ring', dawn: 1, scale: 1.25, glow: 1.2 }
    : { form: spoken < 3 ? 'tangle' : 'ring', dawn: light, scale: 1, glow: 1 };

  return {
    view, mood, phase, messages, choose, say, crisis, canHear, recording,
    canType: phase === 'talk' && !recording, spoken, session, breathing: phase === 'breathe',
  };
}
