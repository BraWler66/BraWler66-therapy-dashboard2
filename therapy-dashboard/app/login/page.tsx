'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { FormEvent, useEffect, useState } from 'react';
import { Said } from '@/components/ui/Words';
import { api, auth, explain, Visitor, visitor } from '@/lib/api';
import { PRODUCT } from '@/lib/brand';
import { notify } from '@/lib/store';
import { useScene } from '@/lib/scene';
import type { AdminCredentials } from '@/lib/types';
import { formatDate } from '@/lib/utils';

type Way = 'name' | 'account' | 'admin';
const HEADINGS: Record<Way, string[]> = {
  name: ['Come in.', 'Take your time.'],
  account: ['Come in.', 'Take your time.'],
  admin: ['Keep watch.'],
};

export default function Login() {
  const router = useRouter();
  const [way, setWay] = useState<Way>('name');
  const [name, setName] = useState('');
  /** Whoever used only a name here before; undefined until this device has been checked */
  const [known, setKnown] = useState<Visitor | null>();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [visible, setVisible] = useState(false);
  const [code, setCode] = useState<string | null>(null);
  const [issued, setIssued] = useState<AdminCredentials | null>(null);
  const [secret, setSecret] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  // The thread closes its eyes while a password is typed
  const looksAway = secret && !visible;
  useScene({
    form: busy ? 'knot' : looksAway ? 'line' : 'ring',
    x: looksAway ? 0 : 0.42, y: looksAway ? -0.93 : 0, scale: 1.15, dawn: 0, glow: 0.95, speed: busy ? 2.4 : 1,
  });

  useEffect(() => {
    setKnown(visitor.get());
    if (new URLSearchParams(window.location.search).has('expired')) {
      notify('You were signed out after a while. Please come in again.');
    }
  }, []);

  const choose = (next: Way) => { setWay(next); setError(''); setCode(null); };

  function welcome(v: Visitor) {
    auth.save(v.token, 'user', v.name);
    router.push('/user/dashboard');
  }

  async function enter(e: FormEvent) {
    e.preventDefault();
    setBusy(true); setError('');
    try {
      const made = await api.enter(name.trim());
      const v = { token: made.access_token, name: made.name, number: made.user_id };
      visitor.save(v);
      welcome(v);
    } catch (problem) {
      setError(explain(problem));
      setBusy(false);
    }
  }

  async function signIn(e: FormEvent) {
    e.preventDefault();
    setBusy(true); setError('');
    const role = way === 'admin' ? 'admin' : 'user';
    try {
      const result = await (role === 'admin' ? api.adminLogin : api.userLogin)(username.trim(), password);
      auth.save(result.access_token, role, result.name || result.username);
      router.push(role === 'admin' ? '/admin/dashboard' : '/user/dashboard');
    } catch (problem) {
      setError(explain(problem));
      setBusy(false);
    }
  }

  async function getAccess(e: FormEvent) {
    e.preventDefault();
    setBusy(true); setError('');
    try {
      const credentials = await api.adminAccess((code || '').trim());
      setIssued(credentials); setCode(null);
      setUsername(credentials.username); setPassword(credentials.password); setVisible(true);
    } catch (problem) {
      setError(explain(problem));
    }
    setBusy(false);
  }

  return (
    <main className="flex min-h-dvh flex-col px-6 py-5 md:px-12">
      <Link href="/" className="self-start font-display text-xl font-semibold">{PRODUCT}</Link>
      <div className="my-auto w-full max-w-xl py-12">
        <h1 className="text-[clamp(2.6rem,6vw,4.6rem)]">
          {(way === 'name' && known ? ['Welcome back,', `${known.name.split(' ')[0]}.`] : HEADINGS[way]).map((part) => (
            <span key={part} className="block"><Said>{part}</Said></span>
          ))}
        </h1>

        {way === 'name' ? (known === undefined ? null : known ? (
          <div className="mt-10 max-w-md space-y-5">
            <button className="button w-full" onClick={() => welcome(known)}>Continue</button>
            <button className="button-quiet w-full" onClick={() => { visitor.forget(); setKnown(null); }}>I am someone else</button>
            <p className="text-soft">
              Your number is <span className="font-semibold text-ink">{known.number}</span>. Choosing “I am someone else” removes your sessions from this browser.
            </p>
          </div>
        ) : (
          <form onSubmit={enter} className="mt-10 max-w-md space-y-6">
            <label className="block">
              <span className="text-soft">What should I call you?</span>
              <input className="field" name="name" autoComplete="given-name" maxLength={60} required autoFocus value={name} onChange={(e) => setName(e.target.value)} />
            </label>
            {error && <p role="alert" className="text-ember">{error}</p>}
            <button className="button w-full" disabled={busy || !name.trim()}>{busy ? 'Opening the door' : 'Come in'}</button>
            <p className="text-soft">Any name is fine. This browser will remember you, so use a private one.</p>
          </form>
        )) : code === null ? (
          <form onSubmit={signIn} className="mt-10 max-w-md space-y-6">
            <label className="block">
              <span className="text-soft">Username</span>
              <input className="field" name="username" autoComplete="username" autoCapitalize="none" spellCheck={false} required value={username} onChange={(e) => setUsername(e.target.value)} />
            </label>
            <div>
              <label htmlFor="password" className="text-soft">Password</label>
              <div className="relative">
                <input
                  id="password" className="field pr-16" name="password" type={visible ? 'text' : 'password'} autoComplete="current-password" required
                  value={password} onChange={(e) => setPassword(e.target.value)}
                  onFocus={() => setSecret(true)} onBlur={() => setSecret(false)}
                />
                <button type="button" aria-pressed={visible} className="link absolute right-0 top-1/2 min-h-[2.75rem] -translate-y-1/2 px-1" onClick={() => setVisible(!visible)}>
                  {visible ? 'Hide' : 'Show'}
                </button>
              </div>
            </div>
            {issued && (
              <p className="rounded-2xl border border-line p-4">
                Write these down now, because they are shown only once. They work until {formatDate(issued.expires_at)}.
              </p>
            )}
            {error && <p role="alert" className="text-ember">{error}</p>}
            <button className="button w-full" disabled={busy}>{busy ? 'Opening the door' : 'Sign in'}</button>
          </form>
        ) : (
          <form onSubmit={getAccess} className="mt-10 max-w-md space-y-6">
            <label className="block">
              <span className="text-soft">Admin access code</span>
              <input className="field" type="password" autoComplete="off" required autoFocus value={code} onChange={(e) => setCode(e.target.value)} onFocus={() => setSecret(true)} onBlur={() => setSecret(false)} />
            </label>
            {error && <p role="alert" className="text-ember">{error}</p>}
            <div className="flex gap-3">
              <button className="button flex-1" disabled={busy}>Create my sign-in</button>
              <button type="button" className="button-quiet" onClick={() => { setCode(null); setError(''); }}>Back</button>
            </div>
          </form>
        )}

        <p className="mt-8 flex flex-wrap gap-x-6 gap-y-2 text-soft">
          {way !== 'name' && <button className="link min-h-[2.75rem]" onClick={() => choose('name')}>I am here for a session</button>}
          {way !== 'account' && <button className="link min-h-[2.75rem]" onClick={() => choose('account')}>I was given a password</button>}
          {way !== 'admin' && <button className="link min-h-[2.75rem]" onClick={() => choose('admin')}>I am an administrator</button>}
          {way === 'admin' && code === null && !issued && (
            <button className="link min-h-[2.75rem]" onClick={() => { setCode(''); setError(''); }}>I need a sign-in</button>
          )}
        </p>
      </div>
    </main>
  );
}
