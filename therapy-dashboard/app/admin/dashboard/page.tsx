'use client';

import { useState } from 'react';
import { Opened, SessionDrawer } from '@/components/admin/SessionDrawer';
import { Said } from '@/components/ui/Words';
import { api } from '@/lib/api';
import type { Alert, DashboardStats, Health } from '@/lib/types';
import { useLive } from '@/lib/useLive';
import { ago, count, readable } from '@/lib/utils';

const SERVICES: Record<string, [string, string]> = {
  database: ['Memory', 'Nothing can be saved'],
  mistral: ['Conversation model', 'Replies use a simpler fallback'],
  emotion_reader: ['Emotion reader', 'Messages are not tagged'],
  t5_analyzer: ['Cause finder', 'Reports use a basic summary'],
  cnn_scoring: ['Improvement score', 'VR questionnaires are not scored'],
  deepseek_api: ['Reply refinement', 'Replies are not polished'],
  whisper_api: ['Hearing', 'Voice messages are off'],
  elevenlabs_api: ['Speaking voice', 'VR replies are text only'],
};

/** The headline is worked out from live data, most urgent first. */
function headline(stats: DashboardStats, alerts: Alert[], health: Health) {
  const today = `${count(stats.sessions_today, 'session')} today.`;
  if (health.status === 'unhealthy') return 'I have lost my memory. The database is not answering.';
  const people = new Set(alerts.map((a) => a.user_id)).size;
  if (people) return `${count(people, 'person', 'people')} may need you. ${today}`;
  if (stats.active_sessions) return `Nobody needs you. ${count(stats.active_sessions, 'conversation')} still open.`;
  return stats.sessions_today ? `All is steady. ${today}` : 'All is quiet.';
}

export default function Overview() {
  const [opened, setOpened] = useState<Opened | null>(null);
  const { data, error } = useLive(async () => {
    const [stats, alerts, health, activity] = await Promise.all([api.stats(), api.alerts(), api.health(), api.activity(7)]);
    return { stats, alerts, health, activity };
  });
  if (error && !data) return <p role="alert" className="py-24 text-xl text-ember">{error}</p>;
  if (!data) return <p className="working py-24 text-2xl">Looking around</p>;
  const { stats, alerts, health, activity } = data;
  const busiest = Math.max(1, ...stats.most_active_users.map((u) => u.session_count));

  return (
    <main>
      <h1 className="flex min-h-[46vh] max-w-3xl items-center text-[clamp(2.4rem,5.4vw,4.8rem)]">
        <span><Said>{headline(stats, alerts, health)}</Said></span>
      </h1>

      <dl className="grid grid-cols-2 gap-y-8 border-y border-line py-8 md:grid-cols-5">
        {([
          ['People', stats.total_users, `${stats.new_users_this_week} new this week`],
          ['Sessions', stats.total_sessions, `${stats.sessions_today} today`],
          ['Reports', stats.total_reports_generated, `${stats.total_downloads} downloaded`],
          ['Open now', stats.active_sessions, 'not finished yet'],
          ['Typical session', stats.average_session_duration < 1 ? '<1' : Math.round(stats.average_session_duration), 'minutes on average'],
        ] as const).map(([label, value, note]) => (
          <div key={label}>
            <dt className="text-soft">{label}</dt>
            <dd className="font-display text-5xl" style={{ fontVariantNumeric: 'tabular-nums' }}>{value}</dd>
            <dd className="text-sm text-soft">{note}</dd>
          </div>
        ))}
      </dl>

      {!!alerts.length && (
        <section className="mt-14">
          <h2 className="text-3xl text-ember">Please check on them</h2>
          <p className="mt-2 max-w-2xl text-soft">High-risk language was detected in these sessions. Each person was shown the emergency numbers.</p>
          <ul className="mt-5 divide-y divide-[var(--line)] border-y border-line">
            {alerts.map((a) => (
              <li key={a.session_id}>
                <button onClick={() => setOpened(a)} className="flex min-h-[4rem] w-full flex-wrap items-center justify-between gap-x-6 py-3 text-left transition-[padding] duration-500 hover:pl-3">
                  <span className="font-semibold">{a.user_name}</span>
                  <span className="text-ember">{readable(a.safety.category)}</span>
                  <span className="text-soft">{ago(a.safety.first_flagged_at)}</span>
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}

      <div className="mt-14 grid gap-14 lg:grid-cols-2">
        <section>
          <h2 className="text-3xl">How I am</h2>
          <ul className="mt-5 space-y-3">
            {Object.entries(SERVICES).map(([key, [label, impact]]) => {
              const up = health.services[key];
              return (
                <li key={key} className="flex items-baseline gap-3">
                  <span aria-hidden="true" className={`h-2.5 w-2.5 shrink-0 rounded-full ${up ? 'bg-tide' : 'border-2 border-ember'}`} />
                  <span>{label}</span><span className="text-soft">{up ? 'Working' : impact}</span>
                </li>
              );
            })}
          </ul>
        </section>
        <section>
          <h2 className="text-3xl">Who comes most</h2>
          {!stats.most_active_users.length ? <p className="mt-5 text-soft">No one has had a session yet.</p> : (
            <ul className="mt-5 space-y-4">
              {stats.most_active_users.map((u) => (
                <li key={u.user_id}>
                  <p className="flex justify-between gap-4"><span className="truncate">{u.user_name}</span><span className="text-soft">{count(u.session_count, 'session')}</span></p>
                  <div className="mt-1 h-1.5 rounded-full bg-tide transition-[width] duration-1000" style={{ width: `${(u.session_count / busiest) * 100}%` }} />
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>

      <section className="mt-14">
        <h2 className="text-3xl">Lately</h2>
        {!activity.length ? <p className="mt-5 text-soft">Nothing has happened yet. Add your first person under People.</p> : (
          <ul className="mt-5 divide-y divide-[var(--line)] border-y border-line">
            {activity.map((a) => (
              <li key={a.activity_id} className="flex flex-wrap justify-between gap-x-6 py-3">
                <span><span className="font-semibold">{a.user_name}</span> {a.description.toLowerCase().replace('vr', 'VR')}</span>
                <span className="text-soft">{ago(a.timestamp)}</span>
              </li>
            ))}
          </ul>
        )}
      </section>
      <SessionDrawer opened={opened} onClose={() => setOpened(null)} />
    </main>
  );
}
