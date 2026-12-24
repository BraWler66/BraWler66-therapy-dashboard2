'use client';

import { useState } from 'react';
import { Opened, SessionDrawer } from '@/components/admin/SessionDrawer';
import { SessionTable } from '@/components/admin/SessionTable';
import { api } from '@/lib/api';
import { useLive } from '@/lib/useLive';

const FILTERS = [['', 'All'], ['active', 'In progress'], ['ended', 'Ended'], ['analyzed', 'Analyzed'], ['completed', 'Completed']];

export default function Sessions() {
  const { data, error } = useLive(api.allSessions);
  const [status, setStatus] = useState('');
  const [opened, setOpened] = useState<Opened | null>(null);
  const shown = data?.filter((s) => !status || s.status === status);
  return (
    <main className="pt-16">
      <h1 className="text-[clamp(2.6rem,6vw,5rem)]">Sessions</h1>
      <div className="mt-8 flex flex-wrap gap-2" role="group" aria-label="Filter by status">
        {FILTERS.map(([value, label]) => (
          <button key={value} aria-pressed={status === value} onClick={() => setStatus(value)} className={`button-quiet ${status === value ? '!border-ember text-ember' : ''}`}>{label}</button>
        ))}
      </div>
      <div className="mt-8">
        {error && <p role="alert" className="mb-4 text-ember">{error}</p>}
        {!shown ? !error && <p className="working">Opening the archive</p> : !shown.length ? <p className="text-soft">No sessions to show here yet.</p> : <SessionTable sessions={shown} onOpen={setOpened} />}
      </div>
      <SessionDrawer opened={opened} onClose={() => setOpened(null)} />
    </main>
  );
}
