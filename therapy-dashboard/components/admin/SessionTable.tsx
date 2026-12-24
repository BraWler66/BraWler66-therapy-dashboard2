import type { Session } from '@/lib/types';
import { ago } from '@/lib/utils';
import type { Opened } from './SessionDrawer';

const STATUS: Record<string, string> = { active: 'In progress', ended: 'Ended', analyzed: 'Analyzed', completed: 'Completed' };

export function SessionTable({ sessions, onOpen, person = true }: { sessions: Session[]; onOpen: (s: Opened) => void; person?: boolean }) {
  return (
    <ul className="divide-y divide-[var(--line)] border-y border-line">
      {sessions.map((s) => (
        <li key={s.session_id}>
          <button onClick={() => onOpen(s)} className={`grid min-h-[4rem] w-full grid-cols-[1fr_auto] items-center gap-x-6 py-3 text-left transition-[padding] duration-500 hover:pl-3 ${person ? 'md:grid-cols-[2fr_1fr_1fr_1fr]' : ''}`}>
            <span className="truncate font-semibold">{person ? s.user_name : ago(s.start_time)}</span>
            <span className={s.status === 'active' ? 'text-tide' : 'text-soft'}>{STATUS[s.status] || s.status}</span>
            <span className={person ? 'hidden text-soft md:block' : 'text-soft'}>{s.session_type === 'vr' ? 'VR' : 'Web'}, {s.message_count} {s.message_count === 1 ? 'message' : 'messages'}</span>
            <span className={person ? 'hidden text-right text-soft md:block' : 'text-right text-soft'}>{person ? ago(s.start_time) : s.has_report ? 'Report ready' : ''}</span>
          </button>
        </li>
      ))}
    </ul>
  );
}
