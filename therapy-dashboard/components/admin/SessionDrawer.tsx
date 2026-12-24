'use client';

import { useEffect, useState } from 'react';
import { Transcript } from '@/components/Transcript';
import { Drawer } from '@/components/ui/Drawer';
import { api, explain } from '@/lib/api';
import type { SessionDetail } from '@/lib/types';
import { formatDate, readable } from '@/lib/utils';

export interface Opened { session_id: string; user_name: string }

export function SessionDrawer({ opened, onClose }: { opened: Opened | null; onClose: () => void }) {
  const [session, setSession] = useState<SessionDetail | null>(null);
  const [error, setError] = useState('');
  useEffect(() => {
    setSession(null); setError('');
    if (!opened) return;
    let current = true;
    api.session(opened.session_id).then((s) => current && setSession(s)).catch((e) => current && setError(explain(e)));
    return () => { current = false; };
  }, [opened]);

  return (
    <Drawer open={!!opened} title={opened?.user_name || ''} onClose={onClose}>
      {error ? <p role="alert" className="text-ember">{error}</p> : !session ? <p className="working">Opening the session</p> : (
        <div className="space-y-8">
          <p className="text-soft">{session.session_type === 'vr' ? 'VR' : 'Web'} session, {formatDate(session.start_time)}</p>
          {session.safety && (
            <p className="rounded-2xl border border-ember p-4 text-ember">
              High-risk language was detected ({readable(session.safety.category)}) on {formatDate(session.safety.first_flagged_at)}. Please follow up with this person.
            </p>
          )}
          {session.analysis && (
            <section>
              <h3 className="text-2xl">{session.analysis.underlying_cause}</h3>
              <p className="mt-3">{session.analysis.conversation_summary}</p>
              <p className="mt-3 text-soft">{session.analysis.xai_summary}</p>
            </section>
          )}
          <section><h3 className="mb-4 text-xl">Conversation</h3><Transcript messages={session.messages} name={opened?.user_name || 'User'} /></section>
        </div>
      )}
    </Drawer>
  );
}
