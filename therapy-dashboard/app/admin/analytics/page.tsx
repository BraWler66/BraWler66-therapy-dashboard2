'use client';

import { api } from '@/lib/api';
import type { ActivityLog } from '@/lib/types';
import { useLive } from '@/lib/useLive';
import { toDate } from '@/lib/utils';

const DOT: Record<string, string> = { login: 'bg-soft', session_created: 'bg-tide', report_generated: 'bg-ember', report_downloaded: 'border-2 border-ember' };
const day = new Intl.DateTimeFormat(undefined, { weekday: 'long', day: 'numeric', month: 'long' });
const time = new Intl.DateTimeFormat(undefined, { hour: 'numeric', minute: '2-digit' });

export default function Activity() {
  const { data, error } = useLive(() => api.activity(100), 20);
  const days = new Map<string, ActivityLog[]>();
  data?.forEach((a) => {
    const key = day.format(toDate(a.timestamp));
    days.set(key, [...(days.get(key) || []), a]);
  });
  return (
    <main className="pt-16">
      <h1 className="text-[clamp(2.6rem,6vw,5rem)]">Activity</h1>
      {error && <p role="alert" className="mt-8 text-ember">{error}</p>}
      {!data ? !error && <p className="working mt-8">Listening</p> : !data.length ? <p className="mt-8 text-soft">Sign-ins, sessions and reports will appear here as they happen.</p>
        : [...days].map(([label, list]) => (
          <section key={label} className="mt-12 grid gap-x-10 gap-y-4 md:grid-cols-[14rem_1fr]">
            <h2 className="text-xl text-soft">{label}</h2>
            <ol className="relative space-y-5 before:absolute before:bottom-2 before:left-[4px] before:top-2 before:w-px before:bg-[var(--line)]">
              {list.map((a) => (
                <li key={a.activity_id} className="relative flex justify-between gap-6 pl-8">
                  <span aria-hidden="true" className={`absolute left-0 top-2 h-2.5 w-2.5 rounded-full bg-[var(--solid)] ${DOT[a.activity_type] || 'bg-soft'}`} />
                  <span><span className="font-semibold">{a.user_name}</span> <span className="text-soft">{a.description.toLowerCase().replace('vr', 'VR')}</span></span>
                  <time dateTime={toDate(a.timestamp).toISOString()} className="shrink-0 text-soft">{time.format(toDate(a.timestamp))}</time>
                </li>
              ))}
            </ol>
          </section>
        ))}
    </main>
  );
}
