'use client';

import { useState } from 'react';
import { Said } from '@/components/ui/Words';
import { api, explain } from '@/lib/api';
import { notify } from '@/lib/store';
import type { SessionDetail } from '@/lib/types';
import { readable, save } from '@/lib/utils';
import { Crisis } from './Crisis';

/** What the system found by itself once the session ended. */
export function Insight({ session, onAgain, onWords }: { session: SessionDetail; onAgain: () => void; onWords: () => void }) {
  const [busy, setBusy] = useState(false);
  const found = session.analysis!;
  const tags = found.aggregated_therapy_tags.filter((t) => t !== 'neutral');

  async function download() {
    setBusy(true);
    try {
      save(await api.reportFile(session.session_id), `session-report-${session.session_id}.pdf`);
    } catch (e) { notify(explain(e), true); }
    setBusy(false);
  }

  return (
    <main className="flex-1 overflow-y-auto px-6 pb-12 md:px-10">
      <div className="max-w-2xl pt-[7vh]">
        {session.safety && <Crisis />}
        <p className="text-lg">{found.fallback ? 'I could not find one clear cause this time.' : 'Underneath it all, I think this is about'}</p>
        <h1 className="mt-2 text-[clamp(2rem,4.4vw,3.8rem)]"><Said>{found.underlying_cause}</Said></h1>
        <p className="rise mt-7 text-xl" style={{ '--wait': '500ms' } as React.CSSProperties}>{found.conversation_summary}</p>
        {!!tags.length && (
          <p className="rise mt-7 flex flex-wrap gap-x-5 font-display text-2xl text-ember" style={{ '--wait': '800ms' } as React.CSSProperties}>
            {tags.map((t) => <span key={t}>{readable(t)}</span>)}
          </p>
        )}
        <details className="rise glass mt-8 rounded-3xl px-6 py-4" style={{ '--wait': '1000ms' } as React.CSSProperties}>
          <summary className="min-h-[2rem] cursor-pointer font-semibold">Why I think so</summary>
          <p className="mt-3">{found.xai_summary}</p>
        </details>
        <div className="rise mt-8 flex flex-wrap gap-3" style={{ '--wait': '1200ms' } as React.CSSProperties}>
          <button className="button" onClick={download} disabled={busy}>{busy ? 'Preparing your report' : 'Download my report'}</button>
          <button className="button-quiet" onClick={onWords}>Read it all</button>
          <button className="button-quiet" onClick={onAgain}>Start a new session</button>
        </div>
      </div>
    </main>
  );
}
