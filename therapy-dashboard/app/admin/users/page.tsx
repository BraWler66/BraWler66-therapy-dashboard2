'use client';

import { FormEvent, useEffect, useState } from 'react';
import { Opened, SessionDrawer } from '@/components/admin/SessionDrawer';
import { SessionTable } from '@/components/admin/SessionTable';
import { Drawer } from '@/components/ui/Drawer';
import { api, explain } from '@/lib/api';
import { notify } from '@/lib/store';
import type { CreatedUser, User, UserHistory } from '@/lib/types';
import { useLive } from '@/lib/useLive';
import { ago, count, formatDate } from '@/lib/utils';

export default function People() {
  const { data: people, error, refresh } = useLive(api.users);
  const [search, setSearch] = useState('');
  const [adding, setAdding] = useState(false);
  const [person, setPerson] = useState<User | null>(null);
  const [session, setSession] = useState<Opened | null>(null);
  const wanted = search.trim().toLowerCase();
  const shown = people?.filter((p) => [p.name, p.username, p.user_id, p.email].some((v) => v?.toLowerCase().includes(wanted)));

  return (
    <main className="pt-16">
      <div className="flex flex-wrap items-end justify-between gap-6">
        <h1 className="text-[clamp(2.6rem,6vw,5rem)]">People</h1>
        <button className="button" onClick={() => setAdding(true)}>Add a person</button>
      </div>
      <input type="search" className="field mt-8 max-w-md" aria-label="Search people" placeholder="Search by name, username or ID" value={search} onChange={(e) => setSearch(e.target.value)} />
      <div className="mt-8">
        {error && <p role="alert" className="mb-4 text-ember">{error}</p>}
        {!shown ? !error && <p className="working">Gathering everyone</p>
          : !shown.length ? <p className="text-soft">{people!.length ? 'No one matches that search.' : 'No one is here yet. Add a person to give them a sign-in.'}</p> : (
          <ul className="divide-y divide-[var(--line)] border-y border-line">
            {shown.map((p) => (
              <li key={p.user_id}>
                <button onClick={() => setPerson(p)} className={`grid min-h-[4.25rem] w-full grid-cols-[1fr_auto] items-center gap-x-6 py-3 text-left transition-[padding] duration-500 hover:pl-3 md:grid-cols-[2fr_1fr_1fr_1fr] ${p.is_active ? '' : 'text-soft'}`}>
                  <span className="min-w-0"><span className="block truncate font-semibold">{p.name}</span><span className="block truncate text-soft">{p.username || 'VR only'}, ID {p.user_id}</span></span>
                  <span>{p.is_active ? count(p.total_sessions, 'session') : 'Deactivated'}</span>
                  <span className="hidden text-soft md:block">{p.last_login ? `Seen ${ago(p.last_login)}` : 'Not signed in yet'}</span>
                  <span className="hidden text-right text-soft md:block">Joined {ago(p.created_at)}</span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
      <AddPerson open={adding} onClose={() => setAdding(false)} onAdded={refresh} />
      <Person person={person} onClose={() => setPerson(null)} onChanged={refresh} onOpen={(s) => { setPerson(null); setSession(s); }} />
      <SessionDrawer opened={session} onClose={() => setSession(null)} />
    </main>
  );
}

function AddPerson({ open, onClose, onAdded }: { open: boolean; onClose: () => void; onAdded: () => void }) {
  const [created, setCreated] = useState<CreatedUser | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  useEffect(() => { if (!open) { setCreated(null); setError(''); } }, [open]);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = Object.fromEntries([...new FormData(e.currentTarget)].filter(([, v]) => String(v).trim())) as { name: string };
    setBusy(true); setError('');
    try { setCreated(await api.createUser(form)); onAdded(); } catch (problem) { setError(explain(problem)); }
    setBusy(false);
  }
  const copy = () => navigator.clipboard
    .writeText(`Username: ${created!.username}\nPassword: ${created!.password}\nVR user ID: ${created!.user_id}`)
    .then(() => notify('Sign-in details copied.'), () => notify('Copying was blocked by the browser. Please write them down.', true));

  return (
    <Drawer open={open} title={created ? `${created.name} is ready` : 'Add a person'} onClose={onClose}>
      {created ? (
        <div className="space-y-6">
          <p>Give these details to {created.name}. The password is shown only once.</p>
          <dl className="space-y-4 rounded-3xl border border-line p-6">
            {[['Username', created.username], ['Password', created.password], ['VR user ID', created.user_id]].map(([label, value]) => (
              <div key={label}><dt className="text-soft">{label}</dt><dd className="select-all break-all text-xl font-semibold">{value}</dd></div>
            ))}
          </dl>
          <div className="flex gap-3"><button className="button flex-1" onClick={copy}>Copy details</button><button className="button-quiet" onClick={onClose}>Done</button></div>
        </div>
      ) : (
        <form onSubmit={submit} className="space-y-6">
          <label className="block"><span className="text-soft">Full name</span><input className="field" name="name" required minLength={2} maxLength={100} autoComplete="off" /></label>
          <label className="block"><span className="text-soft">Email (optional)</span><input className="field" name="email" type="email" autoComplete="off" /></label>
          <label className="block"><span className="text-soft">Phone (optional)</span><input className="field" name="phone" type="tel" autoComplete="off" /></label>
          <label className="block"><span className="text-soft">Notes (optional)</span><textarea className="field" name="notes" rows={3} /></label>
          {error && <p role="alert" className="text-ember">{error}</p>}
          <button className="button w-full" disabled={busy}>{busy ? 'Making their sign-in' : 'Create sign-in'}</button>
        </form>
      )}
    </Drawer>
  );
}

function Person({ person, onClose, onChanged, onOpen }: { person: User | null; onClose: () => void; onChanged: () => void; onOpen: (s: Opened) => void }) {
  const [history, setHistory] = useState<UserHistory | null>(null);
  const [sure, setSure] = useState(false);
  useEffect(() => {
    setHistory(null); setSure(false);
    if (!person) return;
    let current = true;
    api.history(person.user_id).then((h) => current && setHistory(h)).catch((e) => notify(explain(e), true));
    return () => { current = false; };
  }, [person]);

  async function toggle() {
    if (person!.is_active && !sure) return setSure(true);
    try {
      await api.setActive(person!.user_id, !person!.is_active);
      notify(`${person!.name} was ${person!.is_active ? 'deactivated' : 'reactivated'}.`);
      onChanged(); onClose();
    } catch (e) { notify(explain(e), true); }
  }
  return (
    <Drawer open={!!person} title={person?.name || ''} onClose={onClose}>
      {person && (
        <div className="space-y-8">
          <dl className="grid grid-cols-2 gap-4">
            {[['Username', person.username || 'VR only'], ['VR user ID', person.user_id], ['Email', person.email], ['Phone', person.phone], ['Joined', formatDate(person.created_at)], ['Last seen', person.last_login ? formatDate(person.last_login) : 'Never']]
              .filter(([, v]) => v).map(([label, value]) => <div key={label}><dt className="text-soft">{label}</dt><dd className="break-words">{value}</dd></div>)}
          </dl>
          {person.notes && <p className="whitespace-pre-wrap border-l-2 border-line pl-4">{person.notes}</p>}
          <section>
            <h3 className="mb-3 text-xl">Sessions</h3>
            {!history ? <p className="working">Remembering</p> : !history.sessions.length ? <p className="text-soft">No sessions yet.</p> : <SessionTable sessions={history.sessions} person={false} onOpen={(s) => onOpen({ ...s, user_name: person.name })} />}
          </section>
          <div>
            {sure && <p className="mb-3">{person.name} will not be able to sign in. Their data is kept, and you can undo this.</p>}
            <button className="button-quiet" onClick={toggle}>{!person.is_active ? 'Reactivate' : sure ? 'Yes, deactivate' : 'Deactivate'}</button>
          </div>
        </div>
      )}
    </Drawer>
  );
}
